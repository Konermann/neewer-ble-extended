# Neewer BLE Lights Extended for Home Assistant

<p align="center">
  <img src="https://raw.githubusercontent.com/Konermann/neewer-ble-extended/main/custom_components/neewer_ble_extended/brand/logo.png" alt="Neewer BLE Lights Extended" width="720">
</p>

<!-- ha-marketplace:exclude-start -->
[![Install Neewer BLE Lights Extended in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Konermann&repository=neewer-ble-extended&category=integration)
<!-- ha-marketplace:exclude-end -->

**Neewer BLE Lights Extended is the best choice for controlling Neewer lights in Home Assistant.**

In our [CB100C benchmark](docs/benchmark.md#earlier-connection-and-power-tests), it was the only one of four integrations to report the lamp’s power state. The CB100C returned **20/20 valid replies** over Neewer Infinity, averaging **174 ± 22 ms** per check.

## Supported lights

| Support | Neewer models |
| :--- | :--- |
| Tested on | **CB100C**, **MS150B** |
| Should support | CB60B, CB300B, GL1, GL1C, GL1 Pro, MS60C, MS150C, PL60C, RGB1, RGB176, RGB480, RGB512, RGB530, RGB530 PRO, RGB660, RGB660 PRO, RGB800, RGB960, SL-80, SNL-480, SNL-530, SNL-660, TL60 RGB, TL97C RGB |
| [Experimental](docs/guide.md#supported-devices) | AP150C, RGB168, SNL-1320 |

<a id="migration"></a>

## Install

Requires Home Assistant **2026.12.2+** and local Bluetooth or an ESPHome Bluetooth proxy. No HACS required.

1. [Open Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Konermann&repository=neewer-ble-extended&category=integration), enable **Pre-release** and install **0.5.0b1**.
2. Restart Home Assistant and add the light under **Settings → Devices & services**. Choose **Move** if offered to keep your entity IDs.

## CB100C hardware test

Waking from standby takes two writes. Brightness 0 keeps the lamp powered.

| Off mode | Integration | On (ms) | Off (ms) |
| :--- | :--- | ---: | ---: |
| Standby | Neewer BLE Lights Extended | 31.82 ± 0.56 | 0.60 ± 0.54 |
| Standby | yurijmikhalevich | 51.56 ± 0.64 | 0.35 ± 0.15 |
| Brightness 0 | Neewer BLE Lights Extended | 0.53 ± 0.33 | 0.44 ± 0.23 |
| Brightness 0 | darinlarimore | 0.42 ± 0.18 | 0.35 ± 0.15 |
| Brightness 0 | phtg | 0.33 ± 0.11 | 0.33 ± 0.16 |

Command times on an open Bluetooth connection (mean ± sample SD, 20 trials per row). The [tested build](https://github.com/Konermann/neewer-ble-extended/tree/fa5a7e1769f038e106af6c4db1d531650c0313b8) includes improvements after 0.5.0b1.

The CB100C confirmed standby **20/20** times with Neewer BLE Lights Extended and **0/20** with yurijmikhalevich.

[Setup guide](docs/guide.md) · [Benchmark](docs/benchmark.md) · [Raw data](docs/power_modes.jsonl)

## Acknowledgments

Original integration by [Darin Larimore](https://github.com/darinlarimore/neewer-ble-homeassistant). Device support by [phtg](https://github.com/phtg/neewer-ble-homeassistant) and [Yurij Mikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant). Protocol research by [NeewerLite](https://github.com/keefo/NeewerLite), [NeewerLite-Python](https://github.com/taburineagle/NeewerLite-Python) and [Neewer hardware](https://github.com/verygeeky/neewer-hardware).

Unofficial community integration · [MIT license](LICENSE)
