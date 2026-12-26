// Change-only LVGL setters: every call compares with the last value written to that widget and
// does nothing if it is the same. Setting a style or text in LVGL always invalidates (redraws) the
// area even when the value is unchanged - with a 1 s refresh that made the RGB panels sluggish.
#pragma once
#include <map>
#include <string>
#include <utility>
#include <cmath>
#include <algorithm>
#include <set>
#include <vector>
#include "lvgl_private.h"   // obj->styles / display->screens for the theme remap
#include "sauna_programs.h"

namespace sui {

inline void text(lv_obj_t *o, const char *s) {
  static std::map<lv_obj_t *, std::string> cache;
  auto &v = cache[o];
  if (v == s) return;
  v = s;
  lv_label_set_text(o, s);
}

inline std::map<std::pair<lv_obj_t *, int>, int32_t> &set_cache() { static std::map<std::pair<lv_obj_t *, int>, int32_t> c; return c; }
inline bool changed(lv_obj_t *o, int slot, int32_t value) {
  auto &cache = set_cache();
  auto key = std::make_pair(o, slot);
  auto it = cache.find(key);
  if (it != cache.end() && it->second == value) return false;
  cache[key] = value;
  return true;
}

// ---- light / dark theme. The YAML is written with the LIGHT palette; in dark mode every palette colour is mapped
// to its dark twin: tc() for colours set at run time, remap_all() for everything already on the widgets/styles.
inline std::vector<uint32_t> &pal_l() { static std::vector<uint32_t> v; return v; }
inline std::vector<uint32_t> &pal_d() { static std::vector<uint32_t> v; return v; }
inline bool &dark() { static bool d = false; return d; }
inline uint32_t tc(uint32_t c) {
  if (!dark()) return c;
  const auto &L = pal_l();
  for (size_t i = 0; i < L.size(); i++) if (L[i] == c) return pal_d()[i];
  return c;
}
inline void remap_style(lv_style_t *st, const std::vector<uint32_t> &from, const std::vector<uint32_t> &to) {
  static const lv_style_prop_t P[] = {LV_STYLE_BG_COLOR, LV_STYLE_BG_GRAD_COLOR, LV_STYLE_BORDER_COLOR, LV_STYLE_OUTLINE_COLOR,
                                      LV_STYLE_SHADOW_COLOR, LV_STYLE_IMAGE_RECOLOR, LV_STYLE_LINE_COLOR, LV_STYLE_ARC_COLOR,
                                      LV_STYLE_TEXT_COLOR};
  for (auto p : P) {
    lv_style_value_t v;
    if (lv_style_get_prop(st, p, &v) != LV_STYLE_RES_FOUND) continue;
    const uint32_t c = lv_color_to_u32(v.color) & 0xFFFFFF;
    for (size_t i = 0; i < from.size(); i++)
      if (from[i] == c) { v.color = lv_color_hex(to[i]); lv_style_set_prop(st, p, v); break; }
  }
}
inline void remap_tree(lv_obj_t *o, std::set<const lv_style_t *> &seen, const std::vector<uint32_t> &from,
                       const std::vector<uint32_t> &to) {
  for (uint32_t i = 0; i < o->style_cnt; i++) {
    const lv_obj_style_t &os = o->styles[i];
    if (os.is_trans || !seen.insert(os.style).second) continue;    // a shared style only once
    remap_style((lv_style_t *) os.style, from, to);
  }
  const uint32_t n = lv_obj_get_child_count(o);
  for (uint32_t i = 0; i < n; i++) remap_tree(lv_obj_get_child(o, i), seen, from, to);
}
inline void set_dark(bool d) {
  if (d == dark()) return;
  const auto &from = d ? pal_l() : pal_d(), &to = d ? pal_d() : pal_l();
  std::set<const lv_style_t *> seen;
  lv_display_t *disp = lv_display_get_default();
  for (uint32_t i = 0; i < disp->screen_cnt; i++) remap_tree(disp->screens[i], seen, from, to);
  remap_tree(lv_layer_top(), seen, from, to); remap_tree(lv_layer_sys(), seen, from, to); remap_tree(lv_layer_bottom(), seen, from, to);
  dark() = d;
  set_cache().clear();                   // the remap changed colours behind the change-only cache: write everything again
  lv_obj_report_style_change(NULL);      // every object re-reads its styles
  lv_obj_invalidate(lv_screen_active());
}

inline void bg(lv_obj_t *o, uint32_t c) { c = tc(c); if (changed(o, 0, c)) lv_obj_set_style_bg_color(o, lv_color_hex(c), LV_PART_MAIN); }
inline void bg_ind(lv_obj_t *o, uint32_t c) { c = tc(c); if (changed(o, 1, c)) lv_obj_set_style_bg_color(o, lv_color_hex(c), LV_PART_INDICATOR); }
inline void fg(lv_obj_t *o, uint32_t c) { c = tc(c); if (changed(o, 2, c)) lv_obj_set_style_text_color(o, lv_color_hex(c), LV_PART_MAIN); }
inline void x(lv_obj_t *o, int32_t v) { if (changed(o, 3, v)) lv_obj_set_x(o, v); }
inline void w(lv_obj_t *o, int32_t v) { if (changed(o, 4, v)) lv_obj_set_width(o, v); }
inline void hidden(lv_obj_t *o, bool h) {
  if (!changed(o, 5, h)) return;
  if (h) lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN); else lv_obj_remove_flag(o, LV_OBJ_FLAG_HIDDEN);
}
inline void checked(lv_obj_t *o, bool c) {
  if (!changed(o, 6, c)) return;
  if (c) lv_obj_add_state(o, LV_STATE_CHECKED); else lv_obj_remove_state(o, LV_STATE_CHECKED);
}

inline void border(lv_obj_t *o, uint32_t c, int32_t width) {
  c = tc(c);
  if (changed(o, 7, c)) lv_obj_set_style_border_color(o, lv_color_hex(c), LV_PART_MAIN);
  if (changed(o, 8, width)) lv_obj_set_style_border_width(o, width, LV_PART_MAIN);
}

// programs + heat-up estimate: shared with the controller (sauna_programs.h)
using sauna::heat_min;
using sauna::heat_left_min;

// ---- dashed line between two points of any slope (LVGL dashes only horizontal and vertical lines): a row of short
// lines, 9 px on / 9 px off. `ln` stays hidden; it gives the parent, the position, the width and the (themed) colour.
static const int DASH_N = 24;                      // the plot diagonal is about 420 px = 24 dashes
inline lv_obj_t **dash_objs() { static lv_obj_t *d[DASH_N] = {}; return d; }
inline void dashes_hide() { for (int i = 0; i < DASH_N; i++) if (dash_objs()[i]) hidden(dash_objs()[i], true); }
inline void dashes(lv_obj_t *ln, lv_point_precise_t a, lv_point_precise_t b) {
  static lv_point_precise_t p[DASH_N][2];          // LVGL keeps the pointer, not a copy
  lv_obj_t **d = dash_objs();
  const float dx = b.x - a.x, dy = b.y - a.y, len = sqrtf(dx * dx + dy * dy);
  for (int i = 0; i < DASH_N; i++) {
    if (!d[i]) {
      d[i] = lv_line_create(lv_obj_get_parent(ln));
      lv_obj_set_pos(d[i], lv_obj_get_style_x(ln, LV_PART_MAIN), lv_obj_get_style_y(ln, LV_PART_MAIN));
      lv_obj_set_style_line_width(d[i], lv_obj_get_style_line_width(ln, LV_PART_MAIN), LV_PART_MAIN);
      lv_obj_set_style_line_rounded(d[i], true, LV_PART_MAIN);
      lv_obj_move_to_index(d[i], lv_obj_get_index(ln));       // below the measured curve
    }
    const float s = i * 18.0f, e = std::min(len, s + 9.0f);
    if (s >= len) { hidden(d[i], true); continue; }
    p[i][0].x = a.x + dx * s / len; p[i][0].y = a.y + dy * s / len;
    p[i][1].x = a.x + dx * e / len; p[i][1].y = a.y + dy * e / len;
    lv_line_set_points(d[i], p[i], 2);
    lv_obj_set_style_line_color(d[i], lv_obj_get_style_line_color(ln, LV_PART_MAIN), LV_PART_MAIN);
    hidden(d[i], false);
  }
}

// "12.5" -> "12,5" (Czech decimal comma)
inline void comma(char *s) { for (; *s; s++) if (*s == '.') *s = ','; }

}  // namespace sui
