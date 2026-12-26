# FDM print audit of every STL of the 7" build, in its print orientation.
#
#   python model/audit_print.py            -> report on stdout for every STL in print/
#
# Per part:
#   mesh      watertight, consistent winding, positive volume, one body, no degenerate faces
#   bed       flat contact area on the bed, footprint, height
#   overhang  downward faces steeper than 45° that do not sit on the bed: grouped into patches;
#             near-horizontal patches are bridges (ok up to BRIDGE_MAX span), the rest needs support
#   islands   a layer region that has nothing under it in the layer below (starts in mid-air)
#   walls     regions thinner than MIN_WALL (2 perimeters of a 0.4 nozzle) in any layer
#   bed edge  (cover) is the front outline chamfered, or will it get elephant's foot
# Orientation: trays / holders / washer / cassette as modelled (plate side down); cover: front face on the bed.
import math
import pathlib
import sys

import numpy as np
import trimesh
from shapely.geometry import Polygon, MultiPolygon, LineString
from shapely.ops import unary_union, linemerge, polygonize

HERE = pathlib.Path(__file__).parent
OUT = HERE.parents[1] / "case"
DEV = HERE.parent / "out"
LAYER = 0.2
MIN_WALL = 0.8                    # 2 perimeters at 0.4 mm
BRIDGE_MAX = 10.0                 # mm span a normal printer bridges cleanly
OVERHANG = math.cos(math.radians(45)) + 0.01     # exactly 45° prints fine


def oriented(name, m):
    m = m.copy()
    if name.startswith("cover"):
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))   # front face down
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m


def layer_polys(m, zs):
    """Shapely geometry of the material per slicing height (manifold3d slicer: robust contours)."""
    from manifold3d import Manifold, Mesh
    mf = Manifold(Mesh(vert_properties=np.asarray(m.vertices, dtype=np.float32), tri_verts=np.asarray(m.faces, dtype=np.uint32)))
    out = []
    for z in zs:
        rings = mf.slice(float(z)).to_polygons()
        rs = sorted([Polygon(r) for r in rings if len(r) >= 3], key=lambda p: -p.area)
        g = Polygon()
        for p in rs:                                       # outer -> hole -> island in hole ...: biggest first
            g = g.union(p.buffer(0)) if p.exterior.is_ccw else g.difference(p.buffer(0))
        out.append(g)
    return out


def patches(m, mask):
    """Connected groups of the faces in mask (face adjacency)."""
    idx = np.nonzero(mask)[0]
    if len(idx) == 0:
        return []
    sel = set(idx.tolist())
    adj = [(a, b) for a, b in m.face_adjacency if a in sel and b in sel]
    g = trimesh.graph.connected_components(adj, nodes=idx, min_len=1) if adj else [[i] for i in idx]
    return [np.array(list(c)) for c in g]


def min_span(pts):
    """Smallest width of a 2D point set (minimum rotated rectangle)."""
    if len(pts) < 3:
        return 0.0
    r = MultiPolygon([]).union(LineString(pts).convex_hull).minimum_rotated_rectangle
    if r.geom_type != "Polygon":
        return 0.0
    c = np.array(r.exterior.coords)
    return min(np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[1]))


def audit(path):
    name = path.stem
    m = oriented(name, trimesh.load(path))
    rep = {"name": name, "issues": [], "notes": []}
    I, N = rep["issues"].append, rep["notes"].append
    # ---- mesh soundness
    bodies = m.split(only_watertight=False)
    deg = int((m.area_faces < 1e-9).sum())
    if not m.is_watertight: I("mesh not watertight")
    if not m.is_winding_consistent: I("inconsistent face winding")
    if not m.is_volume or m.volume <= 0: I("not a valid volume")
    if len(bodies) != 1: I(f"{len(bodies)} separate bodies")
    if deg: N(f"{deg} zero-area faces (slicer ignores them)")
    ext = m.extents
    N(f"size {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm, volume {m.volume / 1000:.1f} cm³")
    # ---- bed contact
    zc = m.triangles_center[:, 2]
    nz = m.face_normals[:, 2]
    bed = (nz < -0.999) & (zc < 0.05)
    bed_area = m.area_faces[bed].sum()
    N(f"bed contact {bed_area:.0f} mm²")
    if bed_area < 50 and ext[2] > 5: I(f"small bed contact ({bed_area:.0f} mm²) - may detach")
    # ---- overhangs
    down = (nz < -OVERHANG) & (zc > 0.25)
    worst = []
    for p in patches(m, down):
        area = m.area_faces[p].sum()
        if area < 0.5:
            continue
        flat = (nz[p] < -0.98).all()
        pts = m.triangles[p][:, :, :2].reshape(-1, 2)
        span = min_span(pts)
        z = zc[p].mean()
        cx, cy = pts.mean(axis=0)
        if flat and span <= BRIDGE_MAX:
            continue                                            # bridge: fine
        ext3 = np.ptp(m.triangles[p].reshape(-1, 3), axis=0)
        if max(ext3[0], ext3[1] if not flat else 0) <= 6.5 and ext3[2] <= 3.5 and not flat:
            continue                                            # ceiling of a small round hole (<= M5): prints fine
        steep = math.degrees(math.acos(min(1.0, -nz[p].mean())))
        kind = "flat ceiling" if flat else f"overhang {90 - steep:.0f}° from horizontal"
        worst.append((area, f"{kind}: {area:.1f} mm², span {span:.1f} mm at z {z:.1f} (x {cx:.0f}, y {cy:.0f})"))
    for a, txt in sorted(worst, reverse=True)[:8]:
        (I if a > 4 else N)("needs support? " + txt)
    # ---- layers: islands + thin walls
    zs = np.arange(LAYER / 2, m.bounds[1][2], LAYER)
    polys = layer_polys(m, zs)
    thin_max, thin_z, isl = 0.0, None, []
    prev = None
    for z, g in zip(zs, polys):
        if g.is_empty:
            prev = g
            continue
        opened = g.buffer(-MIN_WALL / 2, join_style="mitre").buffer(MIN_WALL / 2, join_style="mitre")
        thin = g.difference(opened.buffer(0.05))
        thin = [t for t in (thin.geoms if hasattr(thin, "geoms") else [thin]) if t.area > 0.15]
        a = sum(t.area for t in thin)
        if a > thin_max:
            thin_max, thin_z = a, (z, thin)
        if prev is not None and not prev.is_empty and z > LAYER:
            for comp in (g.geoms if hasattr(g, "geoms") else [g]):
                if comp.area > 0.3 and comp.intersection(prev.buffer(0.3)).area < 0.5 * comp.area:   # < half supported
                    isl.append((z, comp.area, comp.centroid))
        prev = g
    if isl:
        z, a, c = isl[0]
        I(f"{len(isl)} feature(s) starting mostly in mid-air, first at z {z:.1f}: {a:.1f} mm² at (x {c.x:.0f}, y {c.y:.0f})")
    if thin_max > 1.0:
        z, th = thin_z
        c = unary_union(th).centroid
        (I if thin_max > 6 else N)(f"walls < {MIN_WALL} mm: up to {thin_max:.1f} mm² in one layer (z {z:.1f}, near x {c.x:.0f} y {c.y:.0f})")
    # ---- bed edge (elephant's foot) for parts with a visible bed face
    if name.startswith("cover"):
        g0 = polys[0]
        g1 = polys[min(len(polys) - 1, int(1.0 / LAYER))]
        shrink = (g0.area - g1.area)
        outer0 = unary_union([Polygon(p.exterior) for p in (g0.geoms if hasattr(g0, "geoms") else [g0])])
        outer1 = unary_union([Polygon(p.exterior) for p in (g1.geoms if hasattr(g1, "geoms") else [g1])])
        d = outer1.area - outer0.area
        per = outer0.length
        rep["bed_edge"] = d / per if per else 0                  # mean outward growth of the outline over the 1st mm
        if abs(d) / per < 0.1:
            I("front edge on the bed is a sharp 90° edge: elephant's foot will show a lip around the visible front -> "
              "add a 0.6 mm x 45° chamfer on the front outline and the display window")
        else:
            N(f"front outline chamfered (outline grows {d / per:.2f} mm over the first 1 mm)")
    return rep


if __name__ == "__main__":
    files = [OUT / "cover-7.stl"] + sorted(f for f in OUT.glob("*.stl") if f.name != "cover-7.stl")
    if len(sys.argv) > 1:
        files = [f for f in files if any(a in f.stem for a in sys.argv[1:])]
    bad = 0
    for f in files:
        r = audit(f)
        print(f"\n== {r['name']}  [{'OK' if not r['issues'] else 'CHECK'}]")
        for t in r["issues"]:
            print("  ! " + t)
        for t in r["notes"]:
            print("    " + t)
        bad += bool(r["issues"])
    print(f"\n{len(files) - bad}/{len(files)} parts without findings")
