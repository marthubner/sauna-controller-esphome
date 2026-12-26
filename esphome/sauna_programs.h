// Sauna programs, the heat-up estimate and the plan packing: ONE definition for the controller and the display
// (both list this file under esphome: includes). Change a program here and both devices follow after a rebuild.
#pragma once
#include <algorithm>
#include <cmath>

namespace sauna {

constexpr int PROG_N = 4;
constexpr const char *PROG_NAME[PROG_N] = {"Finská", "Klasická", "Jemná", "Bio"};
constexpr int PROG_T[PROG_N] = {90, 80, 65, 55};      // target temperature at the sensor, °C
constexpr int PROG_L[PROG_N] = {120, 180, 180, 120};  // session length, min

inline int prog(int p) { return std::max(0, std::min(PROG_N - 1, p)); }

// heat-up rate of the cabin: an estimate of ~1.1 K per minute (6 kW SAWO). Not yet checked against a full heat-up -
// so far the sauna was only run to ~40 °C (2026-12)
constexpr float HEAT_K_PER_MIN = 1.1f;

// minutes still needed to reach the target from t while heating (0 when there)
inline int heat_left_min(float target, float t) {
  return (int) ceilf(std::max(0.0f, (target - t) / HEAT_K_PER_MIN));
}

// planned start: minutes before the ready time. Nobody knows how warm the cabin will be later, so from at most
// 40 °C (NaN = unknown -> 22 °C), plus 5 min margin, at least 10 min.
inline int heat_min(float target, float t) {
  const float from = std::isnan(t) ? 22.0f : std::min(t, 40.0f);
  return std::max(10, (int) ceilf((target - from) / HEAT_K_PER_MIN) + 5);
}

// a plan (weekly day or one-off) packed into one link value - floats are exact below 2^24:
// bit 16 on, bits 12-13 program, bits 0-11 ready time as minute of the day
inline int plan_pack(bool on, int p, int minute) { return (on ? 65536 : 0) | (prog(p) << 12) | (minute & 4095); }
inline bool plan_on(int v) { return v & 65536; }
inline int plan_prog(int v) { return (v >> 12) & 3; }
inline int plan_min(int v) { return v & 4095; }

}  // namespace sauna
