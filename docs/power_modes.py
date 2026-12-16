"""Compare two standby and three zero-brightness paths on the same CB100C."""

import argparse
import asyncio
import json
import logging
import os
import sys
import time
from pathlib import Path

from cb100c import LABELS, check_power, create, discover, drivers, find, timed


def order(n):
    """Williams design for five treatments, repeated twice."""
    keys = "AYBDP"
    base = [0, 1, 4, 2, 3]
    if n % 10 >= 5:
        base.reverse()
    return [keys[(n + i) % 5] for i in base]


async def verify(monitor, expected):
    for attempt in range(2):
        actual = await monitor.async_get_power_status()
        if (
            actual is not None
            and monitor.adaptive_performance["power_protocol"] == "infinity"
        ):
            return "match" if actual is expected else "mismatch"
        if not attempt:
            await asyncio.sleep(0.2)
    return "unavailable"


async def control(lamp, client, row, field):
    """Record both first completed write and return from the device method."""
    original = client.write_gatt_char
    writes = []

    async def watch(uuid, data, *args, **kwargs):
        enter = time.perf_counter_ns()
        value = await original(uuid, data, *args, **kwargs)
        writes.append((data[1], enter, time.perf_counter_ns()))
        return value

    call = (
        lamp.turn_on(brightness=5, color_temp_kelvin=4000)
        if field == "on"
        else lamp.turn_off()
    )
    client.write_gatt_char = watch
    try:
        start = time.perf_counter_ns()
        ok = await call
        end = time.perf_counter_ns()
    finally:
        client.write_gatt_char = original

    if not ok or not writes or not client.is_connected:
        raise RuntimeError("Failed warm write")
    row[field + "_ms"] = round((end - start) / 1e6, 4)
    row[field + "_opcodes"] = [w[0] for w in writes]
    if field == "on":
        row["before_first_ms"] = round((writes[0][1] - start) / 1e6, 4)
        row["first_ms"] = round((writes[0][2] - start) / 1e6, 4)
        row["after_last_ms"] = round((end - writes[-1][2]) / 1e6, 4)
        if len(writes) == 2:
            row["gap_ms"] = round((writes[1][1] - writes[0][2]) / 1e6, 4)


async def trial(classes, identity, mac, key, row):
    ble, row["rssi_dbm"] = await find(identity)
    local = key in ("A", "B")
    zero = key in ("B", "D", "P")
    lamp = create(classes, "A" if local else key, ble, mac)
    if local:
        lamp.update_ble_device(ble, row["rssi_dbm"])
        lamp.set_defaults(5, 4000, soft_off=zero)
    monitor = lamp if local else create(classes, "A", ble, mac)
    try:
        kw = {"sync_state": False} if local else {}
        ok, row["connect_ms"] = await timed(lamp.connect(**kw))
        if not ok:
            raise RuntimeError("Cannot connect")
        transport = lamp._connection if local else lamp
        client = transport._client
        if not local:
            # Observer only. The driver owns and uses the real connection.
            monitor._connection._client = client
        from driver_A.const import NEEWER_WRITE_CHARACTERISTIC_UUID as uuid

        proto = monitor._protocol
        for packet in [
            proto.build_cct_command(0, 4000),
            proto.build_power_command(zero),
        ]:
            await client.write_gatt_char(uuid, bytes(packet), response=False)
            await asyncio.sleep(0.15)
        if not await lamp.turn_off():
            raise RuntimeError("Could not establish baseline")
        await asyncio.sleep(0.25)
        row["baseline"] = await verify(monitor, zero)
        if row["baseline"] != "match":
            raise RuntimeError("Unverified baseline")
        await asyncio.sleep(0.2)
        for field in ("on", "off"):
            if not lamp.is_connected or client is not transport._client:
                raise RuntimeError("Lost warm link")
            await control(lamp, client, row, field)
            if client is not transport._client:
                raise RuntimeError("Unexpected reconnect")
            await asyncio.sleep(0.45 if field == "on" else 0.25)
            row[field + "_power"] = await verify(monitor, field == "on" or zero)
            if field == "on":
                await asyncio.sleep(0.6)
    finally:
        if not local:
            monitor._connection._client = None
        await lamp.disconnect()


async def run(args):
    classes = drivers(args.checkouts)
    if sys.platform == "darwin" and "NEEWER_BLE_ADDRESS" not in os.environ:
        raise SystemExit("Set NEEWER_BLE_ADDRESS to the actual Bluetooth MAC on macOS")
    identity = await discover()
    mac = os.environ.get("NEEWER_BLE_ADDRESS", identity)
    initial = await check_power(classes, identity, mac)
    print("Initial power verified", file=sys.stderr, flush=True)
    if not args.cycle:
        return
    try:
        await asyncio.sleep(0.7)
        for n in range(20):
            for key in order(n):
                row = {
                    "round": n + 1,
                    "driver": LABELS["A" if key == "B" else key],
                    "mode": "standby" if key in ("A", "Y") else "zero",
                }
                try:
                    async with asyncio.timeout(50):
                        await trial(classes, identity, mac, key, row)
                except BaseException as e:
                    row["error"] = type(e).__name__
                    raise
                finally:
                    print(json.dumps(row), flush=True)
                await asyncio.sleep(0.65)
    finally:
        for attempt in range(3):
            try:
                if await check_power(classes, identity, mac, initial) is initial:
                    print("Power restored and verified", file=sys.stderr, flush=True)
                    break
            except Exception:
                if attempt == 2:
                    raise
            await asyncio.sleep(1)
        else:
            raise RuntimeError("Check power restoration")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "checkouts",
        nargs=4,
        type=Path,
        help="Konermann, darinlarimore, phtg, yurijmikhalevich (ordered paths)",
    )
    parser.add_argument(
        "--cycle",
        action="store_true",
        help="Run 100 real cycles at 5 percent and 4000 K",
    )
    logging.disable(logging.CRITICAL)
    asyncio.run(run(parser.parse_args()))
