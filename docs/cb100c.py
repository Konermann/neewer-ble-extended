"""Balanced CB100C hardware test. Read benchmark.md before operating the lamp."""

import argparse
import asyncio
import importlib
import json
import logging
import os
import sys
import time
from pathlib import Path
from types import ModuleType

from bleak import BleakScanner

# Balanced first-order crossover. Repeat five times for 20 runs per driver.
ORDER = ("ADPY", "DYAP", "YPDA", "PAYD")
LABELS = {"A": "Konermann", "D": "darinlarimore", "P": "phtg", "Y": "yurijmikhalevich"}


def drivers(roots):
    classes = {}
    for key, root in zip("ADPY", roots, strict=True):
        folder = "neewer_ble_extended" if key == "A" else "neewer_ble"
        module = "device" if key == "A" else "neewer_device"
        # Separate module names for checkouts using the same domain.
        namespace = f"driver_{key}"
        package = ModuleType(namespace)
        package.__path__ = [str(root.resolve() / "custom_components" / folder)]
        sys.modules[namespace] = package
        classes[key] = importlib.import_module(
            f"{namespace}.{module}"
        ).NeewerLightDevice
    return classes


def matches(d, adv):
    name = (adv.local_name or d.name or "").upper()
    return "CB100C" in name or "NW-20220051" in name


async def discover():
    seen = await BleakScanner.discover(timeout=6, return_adv=True)
    lamps = [d for d, a in seen.values() if matches(d, a)]
    if len(lamps) != 1:
        raise RuntimeError("Need one CB100C")
    return lamps[0].address


async def find(identity):
    signals = []

    def accept(d, adv):
        if d.address != identity or not matches(d, adv):
            return False
        signals.append(adv.rssi)
        return True

    ble = await BleakScanner.find_device_by_filter(accept, timeout=15)
    if ble is None:
        raise RuntimeError("Lamp unavailable")
    return ble, signals[0]


def create(classes, key, ble, mac):
    keep = {"keep_connected": True} if key == "P" else {}
    lamp = classes[key](ble, default_brightness=5, default_color_temp=4000, **keep)
    if lamp.model_name != "CB100C" or not lamp.uses_infinity_protocol:
        raise ValueError("Unexpected device")
    lamp._hw_mac_address = mac
    return lamp


async def check_power(classes, identity, mac, restore=None):
    ble, _ = await find(identity)
    lamp = create(classes, "A", ble, mac)
    try:
        if not await lamp.connect(sync_state=False):
            raise RuntimeError("Cannot connect for state check")
        if restore is not None:
            ok = await lamp.turn_on(5, 4000) if restore else await lamp.turn_off()
            if not ok:
                raise RuntimeError("Restore failed")
            await asyncio.sleep(0.4)
        state = await lamp.async_get_power_status()
        if state is None or lamp.adaptive_performance["power_protocol"] != "infinity":
            raise RuntimeError("Cannot verify addressed power")
        return state
    finally:
        await lamp.close()


async def timed(call):
    start = time.perf_counter_ns()
    result = await call
    return result, round((time.perf_counter_ns() - start) / 1e6, 4)


async def trial(classes, identity, mac, key, row):
    ble, row["rssi_dbm"] = await find(identity)
    lamp = create(classes, key, ble, mac)
    monitor = create(classes, "A", ble, mac)
    if key == "A":
        lamp.update_ble_device(ble, row["rssi_dbm"])
    try:
        kw = {"sync_state": False} if key == "A" else {}
        ok, row["connect_ms"] = await timed(lamp.connect(**kw))
        if not ok:
            raise RuntimeError("No link")
        transport = lamp._connection if key == "A" else lamp
        client = transport._client
        # Prepare each driver's off state outside timed operations.
        proto = monitor._protocol
        zero = proto.build_cct_command(0, 4000)
        awake = key in ("D", "P")
        uuid = importlib.import_module(
            "driver_A.const"
        ).NEEWER_WRITE_CHARACTERISTIC_UUID
        for packet in [zero, proto.build_power_command(awake)]:
            await client.write_gatt_char(uuid, bytes(packet), response=False)
            await asyncio.sleep(0.12)
        await asyncio.sleep(0.2)
        original = client.write_gatt_char
        writes = []

        async def watch(uuid, data, *args, **kwargs):
            writes.append(data[1])
            return await original(uuid, data, *args, **kwargs)

        client.write_gatt_char = watch
        try:
            for field in ("on", "repeat", "off"):
                if not lamp.is_connected or client is not transport._client:
                    raise RuntimeError("Lost warm link")
                writes.clear()
                call = (
                    lamp.turn_off()
                    if field == "off"
                    else lamp.turn_on(brightness=5, color_temp_kelvin=4000)
                )
                ok, row[field + "_ms"] = await timed(call)
                row[field + "_writes"] = len(writes)
                if not ok or transport._client is not client or not client.is_connected:
                    raise RuntimeError("Control failed")
                if field == "off":
                    row["off_mode"] = "standby" if 0x8D in writes else "zero"
                await asyncio.sleep(0.7 if field != "off" else 0.25)
        finally:
            client.write_gatt_char = original
        row["reused_link"] = True
        read = getattr(lamp, "async_get_power_status", None)
        if read:
            reply, row["query_ms"] = await timed(read())
            row["query"] = "reply" if isinstance(reply, bool) else "no_reply"
        else:
            row["query"] = "unsupported"
    finally:
        await lamp.disconnect()


async def run(args):
    classes = drivers(args.checkouts)
    identity = await discover()
    mac = os.environ.get("NEEWER_BLE_ADDRESS", identity)
    if sys.platform == "darwin" and "NEEWER_BLE_ADDRESS" not in os.environ:
        raise SystemExit("Set NEEWER_BLE_ADDRESS to the actual Bluetooth MAC on macOS")
    initial = await check_power(classes, identity, mac)
    print("Verified CB100C identity and initial power", file=sys.stderr, flush=True)
    if not args.cycle:
        return
    try:
        await asyncio.sleep(0.9)
        for n in range(20):
            for key in ORDER[n % 4]:
                row = {"round": n + 1, "driver": LABELS[key]}
                try:
                    async with asyncio.timeout(50):
                        await trial(classes, identity, mac, key, row)
                except BaseException as e:
                    row["error"] = type(e).__name__
                    raise
                finally:
                    print(json.dumps(row), flush=True)
                await asyncio.sleep(0.85)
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
        help="Paths to the Konermann, darinlarimore, phtg and yurijmikhalevich repositories, in order",
    )
    parser.add_argument(
        "--cycle",
        action="store_true",
        help="Run 80 physical light cycles at 5 percent, 4000 K",
    )
    logging.disable(logging.CRITICAL)
    asyncio.run(run(parser.parse_args()))
