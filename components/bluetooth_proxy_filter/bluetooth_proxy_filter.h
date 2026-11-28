#pragma once

#include <cinttypes>
#include <cstddef>
#include <cstdint>

#include "esphome/components/bluetooth_proxy/bluetooth_proxy.h"
#include "esphome/core/component.h"
#include "esphome/core/log.h"

namespace esphome::bluetooth_proxy_filter {

static const char *const TAG = "bluetooth_proxy_filter";

/// Drops advertisements from listed addresses before the proxy forwards them,
/// so Home Assistant never picks this proxy to connect to those devices.
class BluetoothProxyFilter : public Component {
 public:
  static constexpr size_t MAX_EXCLUDED = 8;

  void add_excluded(uint64_t address) {
    if (this->count_ < MAX_EXCLUDED)
      this->excluded_[this->count_++] = address;
  }

  void attach(bluetooth_proxy::BluetoothProxy *proxy) {
    proxy->set_advertisement_filter({this, [](void *self, const ble_device_base::RawAdvertisement &adv) {
                                       return static_cast<BluetoothProxyFilter *>(self)->should_forward(adv.address);
                                     }});
  }

  bool should_forward(uint64_t address) const {
    for (size_t i = 0; i < this->count_; i++) {
      if (this->excluded_[i] == address)
        return false;
    }
    return true;
  }

  void dump_config() override {
    ESP_LOGCONFIG(TAG, "Bluetooth proxy filter: %u excluded address(es)", static_cast<unsigned>(this->count_));
    for (size_t i = 0; i < this->count_; i++)
      ESP_LOGCONFIG(TAG, "  Excluded: %012" PRIX64, this->excluded_[i]);
  }

 protected:
  uint64_t excluded_[MAX_EXCLUDED]{};
  size_t count_{0};
};

}  // namespace esphome::bluetooth_proxy_filter
