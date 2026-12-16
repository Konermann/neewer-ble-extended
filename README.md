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

**Neewer BLE Lights Extended was the only integration to report power.** All 20 reads succeeded in **174 ± 22 ms**.

| Integration | Connect | On | Off |
| :--- | ---: | ---: | ---: |
| [Neewer BLE Lights Extended](https://github.com/Konermann/neewer-ble-extended/tree/f820ea03e7a098ff1af089ee5934564ee5510246) | 896 ± 694 | 51.97 ± 0.45 | 0.63 ± 0.22 |
| [darinlarimore](https://github.com/darinlarimore/neewer-ble-homeassistant/tree/341b253797949dd81db878243264d54616cf2f0a) | 858 ± 610 | 0.55 ± 0.29 | 0.35 ± 0.16 |
| [phtg](https://github.com/phtg/neewer-ble-homeassistant/tree/67da3a4fc44dd3c36a593b359a424fa2c10458fb) | 1079 ± 931 | 0.34 ± 0.15 | 0.40 ± 0.32 |
| [yurijmikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant/tree/d64c668680dfadcedfd064f1024d73d6138adadd) | 858 ± 577 | 51.70 ± 0.29 | 0.51 ± 0.44 |

Timings show **mean ± sample SD in milliseconds** over 20 trials per driver. On and off measure command submission on an open connection. Our integration and Yurij’s use standby. Darin and phtg dim to zero.

[Method and power checks](docs/benchmark.md) · [Raw data](docs/cb100c.jsonl) · [Setup and troubleshooting](docs/guide.md)

## Acknowledgments

Thanks to [Darin Larimore](https://github.com/darinlarimore/neewer-ble-homeassistant) for the original integration, [phtg](https://github.com/phtg/neewer-ble-homeassistant) and [Yurij Mikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant) for device support, and the [NeewerLite](https://github.com/keefo/NeewerLite), [NeewerLite-Python](https://github.com/taburineagle/NeewerLite-Python) and [Neewer hardware](https://github.com/verygeeky/neewer-hardware) contributors for protocol research.

Unofficial community integration · [MIT license](LICENSE)
