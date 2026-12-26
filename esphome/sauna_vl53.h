#pragma once
// VL53L0X: the stock ESPHome driver waits forever when a measurement result never arrives (I2C glitch); every later
// update then only publishes NAN. Reach the driver's state from outside so an interval can detect a stuck read and
// clear it. Same fix as fbr1-replacement (fbr1_ui_helpers.h). The class is final: explicit-instantiation access idiom.
#include "esphome/components/vl53l0x/vl53l0x_sensor.h"
template <typename Tag, typename Tag::type M> struct VLRob {
  friend typename Tag::type vl_get(Tag) { return M; }
};
struct VLInitiated { typedef bool esphome::vl53l0x::VL53L0XSensor::*type; friend type vl_get(VLInitiated); };
struct VLWaiting { typedef bool esphome::vl53l0x::VL53L0XSensor::*type; friend type vl_get(VLWaiting); };
template struct VLRob<VLInitiated, &esphome::vl53l0x::VL53L0XSensor::initiated_read_>;
template struct VLRob<VLWaiting, &esphome::vl53l0x::VL53L0XSensor::waiting_for_interrupt_>;
struct VL53Unstick {
  static bool busy(esphome::vl53l0x::VL53L0XSensor *s) { return s->*vl_get(VLInitiated()) || s->*vl_get(VLWaiting()); }
  static void reset(esphome::vl53l0x::VL53L0XSensor *s) {
    s->write_byte(0x0B, 0x01);  // clear the sensor's interrupt
    s->*vl_get(VLInitiated()) = false;
    s->*vl_get(VLWaiting()) = false;
  }
};
