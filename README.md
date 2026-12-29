# ESPHome Sonoff SwitchMan M5 Templates

This repository contains reusable ESPHome packages for Sonoff's SwitchMan M5 wall switches.
It provides separate templates for the **1‑gang**, **2‑gang** and **3‑gang** models that expose common
substitutions so each device can be configured with a small "mini" file.

## Features
- Coupled/decoupled modes with automatic WS2812 LED indicator synchronisation
- Home Assistant configurable LED colors and brightness for on, connecting, and hold states
- Optional tracked-state LED package for mirroring another Home Assistant entity on a channel LED
- SHT4X temperature and humidity sensor support
- Optional Bluetooth proxy package (off unless a mini lists it)
- Placeholder secrets and linting defaults for safer configuration management
- Local `make lint` checks for YAML linting and ESPHome config validation
- GitHub Actions runs the same lint path on pushes and pull requests

## Behaviour

### Button and relay interaction

- Each channel exposes a virtual channel state (`channel_a_state` / `channel_b_state`) that can be decoupled from its physical relay.
- In **Coupled** mode a short button press always toggles the relay locally, including while Wi-Fi or Home Assistant is
  unavailable. The resulting virtual channel state is published to Home Assistant when it reconnects.
- In **Decoupled** mode a short button press only changes the virtual state and fires its Home Assistant action while Home
  Assistant has an active state-subscription connection. Presses are ignored while Home Assistant is unavailable, so an
  offline press cannot make the ESPHome state drift from the remotely controlled light.
- Hold actions require Home Assistant and are ignored while it is unavailable.
- Wi-Fi and API reboot timeouts are disabled so a prolonged network or Home Assistant outage does not interrupt local relay
  control or briefly power-cycle always-powered smart bulbs.

### LED behaviour

- Indicator LEDs mirror the configured channel logic (Coupled vs Decoupled).
- The LED state colors are configurable from Home Assistant for `on`, `connecting`, and `hold`.
- The optional tracked-state package adds an extra config light per tracked entity so its brightness and color can be tuned independently.
- When a tracked entity and the local channel are both on, the LED smoothly crossfades between the channel profile and the tracked-state profile.
- The `Channel ... LED Color Profile` entities are config lights. Their toggle enables or disables that visual profile; it does not report whether the physical LED is currently lit.
- The connecting animation is shown whenever Wi-Fi is unavailable or no Home Assistant state-subscription connection is
  active.
- On 2-gang devices, channel A and channel B have separate on/hold color profiles and separate connecting profiles. Channel
  B's connecting profile is exposed but defaults to disabled, so only channel A shows the connecting animation until you
  enable Channel B's connecting profile.
- The default color settings are grouped as per-profile YAML dictionaries in `substitutions`, so each profile can be overridden as one logical block.
- LED profile defaults are automatically seeded into Home Assistant on first boot and again on OTA reflashes. After that, Home Assistant changes persist across normal reboots.

### 3-gang

`switchman_m5_3_gang.yaml` has the same functions as the 2-gang package, with a third channel:

| Channel | Button | Button pin | Relay pin | LED in the chain |
| --- | --- | --- | --- | --- |
| A | left | GPIO4 | GPIO23 | 0 |
| B | middle | GPIO0 | GPIO19 | 1 |
| C | right | GPIO15 | GPIO22 | 2 |

GPIO0 also starts the bootloader: do not hold the middle button while the power comes on.

The LED positions are settings (`indicator_num_leds`, `indicator_a_index`, `indicator_b_index`, `indicator_c_index`). The
custom control board with five LEDs needs `"5"` and `"0"`, `"2"`, `"4"`. Only channel A shows the connecting animation by
default. The tracked-state package works on all three channels (`display_channel_id` `"a"`, `"b"` or `"c"`).

## Usage
Create a per-device YAML that defines the required substitutions and pulls in the
appropriate template via `packages`. Example for the 1‑gang version:

```yaml
substitutions:
  device_friendly_name: "Entrance light switch 1"
  device_name: "entrance-light-switch-1"
  wifi_ssid: !secret wifi_ssid
  wifi_password: !secret wifi_password
  ota_password: !secret ota_password

packages:
  remote_package:
    url: https://github.com/bitosome/esphome-sonoff
    ref: main
    files:
      - switchman_m5_1_gang.yaml
      - path: switchman_m5_sht4x.yaml
        vars:
          sht4x_temperature_offset: "-1.2"
          sht4x_humidity_offset: "0.0"
    refresh: 0s
```

Before building locally, copy `secrets.yaml.example` to `secrets.yaml` and adjust the values.
Include `switchman_m5_sht4x.yaml` in a mini's `packages.remote_package.files` list to build in the SHT4x sensor and add ` + SHT4x` to the device model string. Omit that file to exclude the sensor.
The SHT4x package exposes package vars such as `sht4x_temperature_offset`, `sht4x_humidity_offset`, and `sht4x_update_interval` so production configs can tune enclosure bias without editing the shared package.

### Bluetooth proxy

The Bluetooth proxy is off by default. To enable it on one switch, set the option in that mini's `substitutions`,
then rebuild and flash the device:

```yaml
substitutions:
  bluetooth_proxy_enabled: "true"
```

When enabled, the base package pulls in `switchman_m5_bluetooth_proxy.yaml` (`esp32_ble_tracker` with passive scan and
`bluetooth_proxy` with active connections), appends ` + BT proxy` to the device model string and changes Wi-Fi
`power_save_mode` from `none` to `light`, which Wi-Fi and Bluetooth coexistence on the single ESP32 radio requires.
When it is `"false"` or absent, nothing Bluetooth-related is compiled in. The option relies on substitutions in package
includes and needs ESPHome 2026.11 or newer (older versions such as 2026.3 fail to load the base package).

To keep a BLE device on one particular proxy, list its address in `bluetooth_proxy_exclude` on the other proxy
switches that can hear it. The `bluetooth_proxy_filter` component in `components/` drops that device's advertisements
before they are forwarded, and Home Assistant only connects through a proxy that heard the device, so it never connects
through those switches. The trade-off: when the device's own proxy is offline, there is no fallback.

```yaml
substitutions:
  bluetooth_proxy_enabled: "true"
  bluetooth_proxy_exclude: ["B0:44:9C:17:73:8D"]
```

The component is fetched from `github://bitosome/esphome-sonoff@main` (`bluetooth_proxy_components_source`); point that
at a local `components/` folder to build unpushed changes.

### SHT4x Calibration Mapping

Current Aqara THP reference to switch SHT4x calibration mapping:

| Aqara THP | Reference room | Switch target |
| --- | --- | --- |
| Aqara THP 15 | Utility room | `utility-room-light-switch` |
| Aqara THP 11 | Hallway | none configured |
| Aqara THP 2 | Mira's room | `mira-s-room-light-switch` |
| Aqara THP 5 | Kitchen | none configured |
| Aqara THP 7 | Living room | `living-room-light-switch-1`, `living-room-light-switch-2` |
| Aqara THP 12 | WC 1 | `wc-1-mirror-light-switch` |
| Aqara THP 3 | Office | `office-light-switch-1` |
| Aqara THP 13 | WC 2 | `wc-2-mirror-light-switch` |
| Aqara THP 1 | Workshop | `workshop-light-switch` |
| Aqara THP 10 | Entrance | `entrance-light-switch` |
| Aqara THP 14 | Sauna | none configured |
| Aqara THP 4 | Storeroom | `storeroom-light-switch` |
| Aqara THP 6 | Bedroom | `wc-2-light-switch-1` |
| Aqara THP 8 | Shower room | `wc-2-light-switch-2` |

To mirror the state of another Home Assistant entity on a channel LED, include `switchman_m5_tracked_state.yaml` as an additional package entry with `path` and `vars`:

```yaml
packages:
  remote_package:
    url: https://github.com/bitosome/esphome-sonoff
    ref: main
    files:
      - switchman_m5_1_gang.yaml
      - path: switchman_m5_tracked_state.yaml
        vars:
          tracked_entity_id: "switch.wc_2_mirror_light_switch_channel_a_state"
          display_channel_id: "a"
    refresh: 0s
```

Add the tracked-state package once per channel LED you want to augment. This allows multiple tracked-state overlays in one device config, for example one package entry for Channel A LED and another for Channel B LED.
The package maps the user-facing channel label internally from `display_channel_id`, so the mini config only needs to specify the local display channel.

To configure multiple tracked entities, repeat the `switchman_m5_tracked_state.yaml` package entry once for each tracked entity you want to display.

Example with multiple tracked entities on one 2-gang switch:

```yaml
packages:
  remote_package:
    url: https://github.com/bitosome/esphome-sonoff
    ref: main
    files:
      - switchman_m5_2_gang.yaml

      - path: switchman_m5_tracked_state.yaml
        vars:
          tracked_entity_id: "switch.wc_2_mirror_light_switch_channel_a_state"
          display_channel_id: "a"

      - path: switchman_m5_tracked_state.yaml
        vars:
          tracked_entity_id: "switch.wc_2_light_switch_1_channel_a_state"
          display_channel_id: "b"
    refresh: 0s
```

In that example:

- Channel A LED displays the state of `switch.wc_2_mirror_light_switch_channel_a_state`.
- Channel B LED displays the state of `switch.wc_2_light_switch_1_channel_a_state`.

Current behavior is one tracked entity per display channel LED. If you include multiple tracked-state entries that all target the same `display_channel_id`, the renderer does not blend them together.

The generated Home Assistant config light is named per display channel, for example `Channel A Tracked State LED Color Profile`.

Tracked-state variables:

- `tracked_entity_id`: The Home Assistant entity whose on/off state should be displayed.
- `display_channel_id`: Which local channel LED should display that tracked state. This cannot be derived safely from `tracked_entity_id`, because the tracked entity name does not tell the package whether you want it rendered on the Channel A, B or C LED.

The package derives its internal ESPHome IDs from the tracked entity object id automatically, but the user-facing Home Assistant config light name stays channel-based.

## Development
Run local lint and config validation before committing:

```bash
cp secrets.yaml.example secrets.yaml
make lint
```

The available targets are:

- `make lint-yaml` to run `yamllint` across all repository YAML files, including `minis/`
- `make lint-esphome` to run `esphome config` against the local standalone templates
- `make lint` to run both checks

## Home Assistant

If you want the logical channel state to appear as a light in Home Assistant while keeping the ESPHome firmware model as a switch, use a Home Assistant template light that wraps the ESPHome switch entity.

An example is provided in [home_assistant_template_lights.example.yaml](/Users/arku02/Repositories/esphome-sonoff/home_assistant_template_lights.example.yaml). Replace `switch.my_switch_channel_a_state` / `switch.my_switch_channel_b_state` with your actual entity IDs.

The `channel_*_on_service`, `channel_*_off_service`, and `channel_*_hold_service` actions require the ESPHome device to be allowed to perform Home Assistant actions in the Home Assistant integration settings. If that permission is disabled, the channel state will still change but the configured Home Assistant action will fail.


### Robot cleaning presets from a hold action

Use a zero-argument Home Assistant script as the hold target. That script chooses the saved cleaning preset and forwards it through the same controller as the robot dashboard:

```yaml
channel_b_hold_service: "script.turn_on"
channel_b_hold_entity: "script.robot_clean_full_home"
```

For a particular room, choose its corresponding wrapper script, for example `script.robot_clean_office`. The firmware package needs no robot-specific logic; the wrapper stores all preset/settings data. Do not point the switch directly at a Roborock routine button or `vacuum.start`, because that bypasses the queue controller. Do not use `input_boolean.switch`, which is not a Home Assistant action.

The [robot card's switch integration guide](https://github.com/bitosome/robot-vacuum-cleaner-card/blob/main/docs/switch-presets.md) includes saved-preset and manual-plan wrappers. Install and validate the HA scripts before compiling/uploading a switch configuration that references them. Existing firmware using a legacy input button can keep working through an HA compatibility automation routed to the same controller; no firmware update is needed just to migrate that path.

### Preventing Home Assistant group feedback

When a configured on/off action targets a group containing the same virtual channel, set `channel_a_forward_remote_actions: "false"` (or `channel_b_forward_remote_actions` for channel B). Physical button presses still run the configured action. Incoming Home Assistant state commands update the channel, relay and indicator without forwarding another action into the group. Control that group from Home Assistant rather than using the channel as an action proxy. The default remains `true` for existing action-proxy configurations.

Release v8.0.2 enables this protection in the WC 2 mirror mini. Install rebuilt firmware as well as the mini configuration; updating YAML alone does not change a running device. Button release also cancels a pending hold timer, so a later press cannot inherit it.

Run the offline feedback regression with `python -m unittest discover -s test -v`. It reproduces delayed group-echo oscillation and checks both channel templates without operating a physical switch.
