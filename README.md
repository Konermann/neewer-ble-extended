# Neewer BLE Lights Extended for Home Assistant

<p align="center">
  <img src="https://raw.githubusercontent.com/Konermann/neewer-ble-extended/main/custom_components/neewer_ble_extended/brand/logo.png" alt="Neewer BLE Lights Extended" width="720">
</p>

<!-- ha-marketplace:exclude-start -->
[![Install Neewer BLE Lights Extended in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Konermann&repository=neewer-ble-extended&category=integration)
<!-- ha-marketplace:exclude-end -->

**We think Neewer BLE Lights Extended is the best choice for CB100C studio lighting in Home Assistant.** Dim while you drag with the [Live Brightness card](docs/guide.md#live-brightness-while-dragging), save three presets per light and read power status over Neewer Infinity.

Control lights locally over Bluetooth or an ESPHome Bluetooth proxy. Tested on **CB100C** and **MS150B**. [More models](docs/guide.md#supported-devices)

<a id="migration"></a>

## Install

1. [Open Home Assistant Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Konermann&repository=neewer-ble-extended&category=integration) on **Home Assistant 2026.12.2+**. Or use **Settings → Marketplace → Add from link** with `Konermann/neewer-ble-extended`.
2. Enable **Pre-release**, install **0.5.0b1** and restart Home Assistant. No HACS required.
3. Add your light under **Settings → Devices & services**. If offered, choose **Move** to keep your entity IDs.

## CB100C hardware test

Neewer BLE Lights Extended was the only one of four integrations to report the lamp’s power state in a [separate benchmark](docs/benchmark.md#earlier-connection-and-power-tests). It returned **20/20 valid replies** in **174 ± 22 ms** per check (mean ± sample SD).

Turning on from **standby** takes two writes. With **brightness 0**, the lamp stays powered and one write restores brightness.

| Off mode | Integration | On (ms) | Off (ms) |
| :--- | :--- | ---: | ---: |
| Standby | Neewer BLE Lights Extended | 31.82 ± 0.56 | 0.60 ± 0.54 |
| Standby | yurijmikhalevich | 51.56 ± 0.64 | 0.35 ± 0.15 |
| Brightness 0 | Neewer BLE Lights Extended | 0.53 ± 0.33 | 0.44 ± 0.23 |
| Brightness 0 | darinlarimore | 0.42 ± 0.18 | 0.35 ± 0.15 |
| Brightness 0 | phtg | 0.33 ± 0.11 | 0.33 ± 0.16 |

20 trials per row on one CB100C. Timings show mean ± sample SD for commands on an open Bluetooth connection. Visible light output was not timed.

The lamp confirmed standby **20/20** times with Neewer BLE Lights Extended and **0/20** with yurijmikhalevich. The speed improvements are in the [development build](https://github.com/Konermann/neewer-ble-extended/tree/fa5a7e1769f038e106af6c4db1d531650c0313b8) after 0.5.0b1.

[Method and power checks](docs/benchmark.md) · [Raw data](docs/power_modes.jsonl) · [Setup and troubleshooting](docs/guide.md)

## Acknowledgments

Thanks to [Darin Larimore](https://github.com/darinlarimore/neewer-ble-homeassistant) for the original integration, [phtg](https://github.com/phtg/neewer-ble-homeassistant) and [Yurij Mikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant) for device support, and the [NeewerLite](https://github.com/keefo/NeewerLite), [NeewerLite-Python](https://github.com/taburineagle/NeewerLite-Python) and [Neewer hardware](https://github.com/verygeeky/neewer-hardware) contributors for protocol research.

Unofficial community integration · [MIT license](LICENSE)
