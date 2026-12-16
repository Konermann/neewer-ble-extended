# CB100C Bluetooth benchmark

We ran 100 cycles on one CB100C at 5% white and 4000 K. Compare rows within the same off mode. Times are **mean ± sample SD in milliseconds** over 20 trials per row.

| Integration | Off mode | First write | Gap | On | Off | Power after on | Power after off |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Neewer BLE Lights Extended](https://github.com/Konermann/neewer-ble-extended/tree/fa5a7e1769f038e106af6c4db1d531650c0313b8) | Standby | 0.38 ± 0.21 | 31.14 ± 0.26 | 31.82 ± 0.56 | 0.60 ± 0.54 | 20/20 | 20/20 |
| [yurijmikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant/tree/d64c668680dfadcedfd064f1024d73d6138adadd) | Standby | 0.30 ± 0.15 | 50.93 ± 0.41 | 51.56 ± 0.64 | 0.35 ± 0.15 | 20/20 | 0/20 |
| [Neewer BLE Lights Extended](https://github.com/Konermann/neewer-ble-extended/tree/fa5a7e1769f038e106af6c4db1d531650c0313b8) | Brightness 0 | 0.46 ± 0.28 | — | 0.53 ± 0.33 | 0.44 ± 0.23 | 20/20 | 20/20 |
| [darinlarimore](https://github.com/darinlarimore/neewer-ble-homeassistant/tree/341b253797949dd81db878243264d54616cf2f0a) | Brightness 0 | 0.37 ± 0.15 | — | 0.42 ± 0.18 | 0.35 ± 0.15 | 20/20 | 20/20 |
| [phtg](https://github.com/phtg/neewer-ble-homeassistant/tree/67da3a4fc44dd3c36a593b359a424fa2c10458fb) | Brightness 0 | 0.32 ± 0.11 | — | 0.33 ± 0.11 | 0.33 ± 0.16 | 20/20 | 20/20 |

**What the numbers mean**

- **First write** measures time from calling the driver until the first Bluetooth write returns. **Gap** measures the wait before the second write. **On** and **Off** cover the whole driver call on an open connection. Bluetooth writes can return before the lamp reacts. We did not measure visible output or dashboard latency.
- The **Power** columns count replies matching the expected state. Every on request started from a verified baseline. In standby mode we expected off → on → off. In brightness-zero mode the lamp stays powered throughout. A power reply cannot confirm brightness, color or darkness.
- The CB100C reported power on after all 20 standby requests from yurijmikhalevich. Those off times include every attempt. One possible reason is the Infinity standby byte, [`0x00`](https://github.com/yurijmikhalevich/neewer-ble-homeassistant/blob/d64c668680dfadcedfd064f1024d73d6138adadd/custom_components/neewer_ble/neewer_device.py#L429-L443) versus [`0x02`](https://github.com/Konermann/neewer-ble-extended/blob/fa5a7e1769f038e106af6c4db1d531650c0313b8/custom_components/neewer_ble_extended/protocol.py#L146-L156). We did not isolate that byte in a separate experiment.

## Why the times differ

Turning on from standby takes a wake command (`0x8D`) followed by white light settings (`0x90`). Neewer BLE Lights Extended now uses the first signal reading to set the delay between writes. In this run the gap averaged 31.14 ms, accounting for nearly all of the 31.82 ms call. Standby is still the default.

With [Use brightness 0 instead of the power-off command](guide.md#options) enabled, the driver skips the wake command when it knows the lamp is awake on this connection. The driver keeps the wake command after a disconnect, failed write or confirmed standby until it knows the lamp is awake again. This optimization and the timing fix are in development revision `fa5a7e1`, after 0.5.0b1.

## Test conditions

- 16 December 2026 on macOS 26.6.2 with direct Bluetooth, signal from -86 to -77 dBm, Python 3.14.7, Home Assistant Core 2026.12.2, Bleak 3.0.2 and bleak-retry-connector 4.7.1. The table links to the exact driver revisions. Darin and Yurij used 0.3.0 and phtg used 0.4.0-beta.3.
- Each of 20 rounds ran all five cases. Each case occupied each position four times. Within rounds, every pair of cases appeared four times in each order as immediate neighbors. Each trial used a fresh instance and connection. We supplied the same hardware address, enabled phtg’s `keep_connected` option and skipped our startup sync.
- Before timing, the script set brightness to zero, established the target power state with a reference command, called the driver's off method and checked the baseline. Both standby drivers started in verified standby on every trial.
- We checked power with the same addressed Infinity query on the open connection for all drivers. Checks started 450 ms after on and 250 ms after off, outside the timers. The script retries an unreadable reply once. The baseline check also tells our driver whether the lamp is awake. These checks are separate from each driver's own ability to read power.

## Earlier connection and power tests

A separate [80-trial run](cb100c.jsonl) measured connection time excluding discovery and each driver's own power query after off. We used the same Mac and CB100C with an earlier revision of Neewer BLE Lights Extended (`f820ea0`). Timings are mean ± sample SD in ms, 20 per driver. Darin and phtg waited for replies without receiving a usable state.

| Integration | Connect | Power check | Valid replies |
| :--- | ---: | ---: | ---: |
| [Neewer BLE Lights Extended](https://github.com/Konermann/neewer-ble-extended/tree/f820ea03e7a098ff1af089ee5934564ee5510246) | 896 ± 694 | 174 ± 22 | 20/20 |
| [darinlarimore](https://github.com/darinlarimore/neewer-ble-homeassistant/tree/341b253797949dd81db878243264d54616cf2f0a) | 858 ± 610 | 2111 ± 19 | 0/20 |
| [phtg](https://github.com/phtg/neewer-ble-homeassistant/tree/67da3a4fc44dd3c36a593b359a424fa2c10458fb) | 1079 ± 931 | 2120 ± 23 | 0/20 |
| [yurijmikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant/tree/d64c668680dfadcedfd064f1024d73d6138adadd) | 858 ± 577 | — | Unsupported |

**Connection reuse.** Each driver kept the same connection for on, repeat and off in all 20 trials. Repeating the same request after 700 ms caused one more write in every case.

Darin’s [0.2.1 driver](https://github.com/darinlarimore/neewer-ble-homeassistant/blob/1f5e2d2994d1e1e32991479e9eda3ced53e9e292/custom_components/neewer_ble/neewer_device.py#L318-L350) normally closed the link after each command. [0.3.0](https://github.com/darinlarimore/neewer-ble-homeassistant/blob/341b253797949dd81db878243264d54616cf2f0a/README.md#options) keeps it open for 10 minutes by default. Our default has no idle timeout. Both drivers combine changes waiting in the queue.

## Reproduce

[100 matched trials](power_modes.jsonl) · [Matched test](power_modes.py) · [Earlier test and shared helpers](cb100c.py) · [README](../README.md#cb100c-hardware-test)

Recalculate the matched results and the earlier run offline.

```sh
python3 docs/summarize.py docs/power_modes.jsonl
python3 docs/summarize.py docs/cb100c.jsonl
```

Run the scripts from this checkout. For a live comparison, supply paths to the four revisions linked in the relevant table, in the order below. Use one available CB100C, close other controllers and set `NEEWER_BLE_ADDRESS` privately to the lamp’s Bluetooth MAC on macOS. By default the script only checks identity and power.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -B docs/power_modes.py /path/to/konermann /path/to/darinlarimore /path/to/phtg /path/to/yurijmikhalevich
```

**Adding `--cycle` operates the light 100 times at 5% and 4000 K.** Save your settings first. The script attempts to restore and verify initial power. The power reply contains no previous brightness, color or effect settings. Redirect standard output to a new file, then pass it to `docs/summarize.py`. For the earlier 80-cycle test, substitute `docs/cb100c.py` and use the earlier revision as the first driver path.
