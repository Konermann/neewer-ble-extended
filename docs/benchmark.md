# CB100C hardware benchmark

Only **Extended** returned a power state on this lamp. All four Infinity reads succeeded in **176–206 ms**. **Yurij Mikhalevich’s integration** had the lowest median connection time at **402 ms**. Its device API has no power read.

![CB100C connection times in milliseconds. Four measurements per integration. Medians were 402 for yurijmikhalevich, 680 for darinlarimore, 823 for Extended and 1094 for phtg.](cb100c.svg)

[Raw observations (JSONL)](cb100c.jsonl) · [Hardware test script](cb100c.py) · [Summary](../README.md#cb100c-hardware-test)

| Source at test time | Connection times in ms, in run order | Median power call | Result |
| :--- | :--- | ---: | :--- |
| [Extended 0.5.0b1](https://github.com/Konermann/neewer-ble-extended/tree/daa3bc08e673ab9665cef3ea6773c79770682e47) | 998.3, 451.2, 2062.5, 648.4 | 191 ms | 4/4 valid replies |
| [darinlarimore 0.3.0](https://github.com/darinlarimore/neewer-ble-homeassistant/tree/341b253797949dd81db878243264d54616cf2f0a) | 292.5, 794.9, 564.4, 1165.0 | 2127 ms | 0/4 valid replies |
| [phtg 0.4.0-beta.3](https://github.com/phtg/neewer-ble-homeassistant/tree/67da3a4fc44dd3c36a593b359a424fa2c10458fb) | 996.0, 1296.2, 1086.6, 1101.8 | 2204 ms | 0/4 valid replies |
| [yurijmikhalevich 0.3.0](https://github.com/yurijmikhalevich/neewer-ble-homeassistant/tree/d64c668680dfadcedfd064f1024d73d6138adadd) | 351.4, 413.1, 390.6, 1612.3 | — | No method |

A power call includes the wait for a reply. For darinlarimore and phtg the wait ended without a usable power state. Those durations measure unsuccessful calls. No commands changed the lamp output, so this test cannot rank dimming speed or visible response.

## Method

On 16 December 2026 we used one CB100C, one Mac running macOS 26.6.2 and direct Bluetooth (−87 to −74 dBm). We called each checkout’s actual device class outside the Home Assistant UI. The test used Python 3.14.7, Home Assistant Core 2026.12.2, Bleak 3.0.2 and bleak-retry-connector 4.7.1.

Each trial used a fresh process, scanned for four seconds, timed `connect()` with state sync off, then timed `async_get_power_status()` where available and disconnected. We supplied the lamp’s hardware address for Infinity because macOS exposes a UUID. The timers exclude discovery, imports and disconnect. A valid read means the integration returned a Boolean power state. We did not independently verify it with a sensor.

We rotated the order for four rounds. Two scans missed the lamp before connecting, one each for phtg and Extended. We kept both `not_seen` records and retried them at the end. The medians use all 16 completed connections. Radio conditions varied and the operating system may cache services. Four trials on one device cannot predict other adapters, proxies or lamps.

## Reproduce

Use the linked revisions in separate checkouts. Disconnect other controllers and keep just one CB100C in range. On macOS, set `NEEWER_BLE_ADDRESS` privately to the lamp’s Bluetooth MAC for the Infinity read. The output omits device identifiers and the power state.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -I -B docs/cb100c.py /path/to/checkout
```

Run the last command once per sample in a new process. Wait at least two seconds between samples. In table order A–D, the rounds were A B C D, B D A C, D C B A and C A D B. Reconnect your controller when finished.
