# Neewer BLE Lights Extended for Home Assistant

Control Neewer lights locally over Bluetooth or an ESPHome Bluetooth proxy.
Tested on **CB100C** and **MS150B**. [Other models](docs/guide.md#supported-devices)

- **Dim while you drag** with the [Neewer Live Brightness card](docs/guide.md#live-brightness-while-dragging). Keep the active color or effect.
- **Save three presets per light** and recall brightness, color, tint and effects from an automation.
- **Control the light during status checks.** Commands interrupt slow reads. Pause Bluetooth to use the Neewer app.

## Install

**0.5.0b1** requires Home Assistant **2026.12.2+**.
[Open Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Konermann&repository=neewer-ble-extended&category=integration), enable **Pre-release** and install **0.5.0b1**. Restart Home Assistant. No HACS needed.

For a new light, confirm discovery under **Settings → Devices & services**.
Use only one integration per lamp.

## Migration

1. Back up Home Assistant. Update [the previous Extended installation](https://github.com/Konermann/neewer-ble-homeassistant/releases/tag/0.4.1) to **0.4.1**, restart and check that the lamp is available. Keep **Legacy** installed.
2. Install the beta above. Under **Devices & services → Add integration**, select **Neewer BLE Lights Extended**. Choose **Move** for your light and submit. Repeat for each lamp.
3. Restart and check the original entity ID, presets and an automation. The old entry stays disabled. Keep it during testing.

Device and entity IDs carry over. Check [references to the old domain or config entry ID](docs/guide.md#migration-checks). Only marked Extended installations qualify.

**Undo** through **Add integration → Neewer BLE Lights Extended → Return to Legacy**. Confirm before removing any packages. Deleting the beta entry directly can remove your entities.

## CB100C benchmark

With a power query pending, Extended 0.4.0 and phtg submitted a brightness command in **under 1 ms**. All four did so on an idle connection. The test measures software delay with simulated Bluetooth.

![CB100C write delay, color and white point for four integrations. All four sent two writes for nine queued brightness changes.](docs/cb100c.svg)

[Results and method](docs/benchmark.md) · [Guide](docs/guide.md) · [Troubleshooting](docs/guide.md#troubleshooting) · [Credits](docs/guide.md#credits)

Based on [Neewer BLE Lights](https://github.com/darinlarimore/neewer-ble-homeassistant) · Unofficial community integration · [MIT license](LICENSE)
