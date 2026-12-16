"""One real CB100C connection and optional power read. See benchmark.md."""

import argparse
import asyncio
import importlib
import inspect
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

from bleak import BleakScanner


def elapsed(start):
    return round((time.perf_counter() - start) * 1000, 1)


async def measure(root, result):
    (manifest,) = (root / "custom_components").glob("*/manifest.json")
    metadata = json.loads(manifest.read_text())
    result["version"] = metadata["version"]
    sys.path.insert(0, str(root))
    module = importlib.import_module(f"custom_components.{metadata['domain']}.light")
    if Path(module.__file__).resolve().parent != manifest.parent:
        raise RuntimeError("Unexpected module path")
    cls = module.NeewerLightDevice
    seen = await BleakScanner.discover(timeout=4, return_adv=True)
    lamps = [
        (dev, adv)
        for dev, adv in seen.values()
        if any(
            key in (adv.local_name or dev.name or "").upper()
            for key in ("CB100C", "NW-20220051")
        )
    ]
    if len(lamps) != 1:
        result["connection"] = "not_seen" if not lamps else "ambiguous"
        return
    ble, adv = lamps[0]
    result["rssi_dbm"] = adv.rssi
    options = (
        {"keep_connected": True}
        if "keep_connected" in inspect.signature(cls).parameters
        else {}
    )
    lamp = cls(ble, **options)
    if lamp.model_name != "CB100C":
        result["connection"] = "unrecognized"
        return
    # CoreBluetooth identifies devices by UUID. Infinity needs the actual MAC.
    if sys.platform == "darwin" and getattr(lamp, "uses_infinity_protocol", False):
        lamp._hw_mac_address = os.environ["NEEWER_BLE_ADDRESS"]
    connect = (
        {"sync_state": False}
        if "sync_state" in inspect.signature(lamp.connect).parameters
        else {}
    )
    try:
        start = time.perf_counter()
        async with asyncio.timeout(30):
            ok = await lamp.connect(**connect)
        result["connect_ms"] = elapsed(start)
        result["connection"] = "ok" if ok else "failed"
        if not ok:
            return
        read = getattr(lamp, "async_get_power_status", None)
        if read is None:
            result["power_read"] = "unsupported"
            return
        start = time.perf_counter()
        async with asyncio.timeout(12):
            reply = await read()
        result["read_ms"] = elapsed(start)
        result["power_read"] = "reply" if isinstance(reply, bool) else "no_reply"
        if hasattr(lamp, "_power_attempts"):
            result["queries"] = [q["protocol"] for q in lamp._power_attempts]
    finally:
        await lamp.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    row = {}
    row["revision"] = subprocess.check_output(
        ["git", "-C", str(args.checkout), "rev-parse", "HEAD"], text=True
    ).strip()
    try:
        asyncio.run(measure(args.checkout.resolve(), row))
    except Exception as exc:  # noqa: BLE001 - omit identifiers in BLE errors
        row["error"] = type(exc).__name__
    print(json.dumps(row), flush=True)
    sys.exit(0 if row.get("connection") == "ok" and "error" not in row else 1)
