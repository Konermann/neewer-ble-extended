# CB100C Bluetooth benchmark

20 trials per integration on one CB100C. Timings are **mean ± sample standard deviation in milliseconds**. Connect excludes discovery. Each control call starts on an open connection and ends when the driver returns. Visible brightness and Home Assistant dashboard latency require separate measurements.

| Driver | Connect | On | Repeat on | Off | Power check | Replies |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Neewer BLE Lights Extended](https://github.com/Konermann/neewer-ble-extended/tree/f820ea03e7a098ff1af089ee5934564ee5510246) | 896 ± 694 | 51.97 ± 0.45 | 0.62 ± 0.23 | 0.63 ± 0.22 | 174 ± 22 | 20/20 |
| [darinlarimore](https://github.com/darinlarimore/neewer-ble-homeassistant/tree/341b253797949dd81db878243264d54616cf2f0a) | 858 ± 610 | 0.55 ± 0.29 | 0.57 ± 0.53 | 0.35 ± 0.16 | 2111 ± 19 | 0/20 |
| [phtg](https://github.com/phtg/neewer-ble-homeassistant/tree/67da3a4fc44dd3c36a593b359a424fa2c10458fb) | 1079 ± 931 | 0.34 ± 0.15 | 0.37 ± 0.26 | 0.40 ± 0.32 | 2120 ± 23 | 0/20 |
| [yurijmikhalevich](https://github.com/yurijmikhalevich/neewer-ble-homeassistant/tree/d64c668680dfadcedfd064f1024d73d6138adadd) | 858 ± 577 | 51.70 ± 0.29 | 0.35 ± 0.15 | 0.51 ± 0.44 | — | Unsupported |

**Power checks.** Neewer BLE Lights Extended returned a valid state on all 20 checks. For Darin and phtg the power check column shows time spent waiting without a usable reply. Yurij has no power read.

**Switching.** Neewer BLE Lights Extended and Yurij wake the lamp and send the brightness in two writes about 50 ms apart. They send one standby command for off. Darin and phtg leave the lamp powered and use a single brightness write for each change. These different operations explain the gap in warm on times.

**Connection reuse.** Each driver kept the same connection for on, repeat and off in all 20 trials. Repeating the same request after 700 ms caused one more write in every case.

Darin’s [0.2.1 driver](https://github.com/darinlarimore/neewer-ble-homeassistant/blob/1f5e2d2994d1e1e32991479e9eda3ced53e9e292/custom_components/neewer_ble/neewer_device.py#L318-L350) normally closed the link after each command. [0.3.0](https://github.com/darinlarimore/neewer-ble-homeassistant/blob/341b253797949dd81db878243264d54616cf2f0a/README.md#options) keeps it open for 10 minutes by default. Our default has no idle timeout. Both drivers combine changes waiting in the queue.

## Conditions

- 16 December 2026, direct Bluetooth on one Mac running macOS 26.6.2. Signal ranged from -86 to -74 dBm. Python 3.14.7, Home Assistant Core 2026.12.2, Bleak 3.0.2 and bleak-retry-connector 4.7.1.
- The table links to the tested revisions. Neewer BLE Lights Extended used development revision `f820ea0`, Darin 0.3.0, phtg 0.4.0-beta.3 and Yurij 0.3.0.
- Each round ran all four drivers. Each ran first, second, third and fourth five times. Each trial used a fresh device instance and a new connection. The OS may cache Bluetooth services. The same hardware address was available to all drivers.
- Startup sync was off for the connection timer. We set phtg’s `keep_connected` option so all four could run on an open link. The other three used their default connection policies.
- Outside the timers we set brightness to zero and prepared the driver's normal off state. We requested 5% white at 4000 K, repeated it after 700 ms, then requested off 700 ms later. A separate power query followed 250 ms after off where supported. This query does not contribute to either switching time.

## Reproduce

[Raw trials](cb100c.jsonl) · [Test script](cb100c.py) · [README](../README.md#cb100c-hardware-test)

Recalculate the table without connecting to a light.

```sh
python3 docs/summarize.py
```

For a live run use the four pinned checkouts in table order, one available CB100C and the dependencies in `requirements-test.txt`. On macOS set `NEEWER_BLE_ADDRESS` privately to the lamp's Bluetooth MAC. Close other controllers. The default command only checks identity and power.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -I -B docs/cb100c.py . /path/to/darinlarimore /path/to/phtg /path/to/yurijmikhalevich
```

**Adding `--cycle` operates the light 80 times at 5% and 4000 K.** The script attempts to restore and verify the original power state. Previous brightness, color and effects cannot be read from the power reply. Save your settings first. Redirect standard output to a new file, then pass that file to `docs/summarize.py`.
