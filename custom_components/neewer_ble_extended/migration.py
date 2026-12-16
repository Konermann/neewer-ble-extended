"""Move one explicitly selected 0.4.1 lamp without recreating registry rows."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.const import CONF_ADDRESS
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import entity_sources

from .bridge import BRIDGE, LEGACY, MIGRATION, matches
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def _require(condition):
    if not condition:
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="migration_conflict"
        )


def _eligible(entry):
    return (
        entry.domain == LEGACY
        and entry.version == 3
        and entry.source != "ignore"
        and entry.data.get(BRIDGE) == 1
        and entry.unique_id
        and entry.unique_id.upper() == entry.data.get(CONF_ADDRESS, "").upper()
    )


def candidates(hass):
    """Offer loaded Extended lamps only. Never infer ownership from a MAC."""
    return {
        entry.entry_id: entry
        for entry in hass.config_entries.async_entries(LEGACY)
        if _eligible(entry)
        and entry.state is ConfigEntryState.LOADED
        and not entry.disabled_by
        and not matches(hass, DOMAIN, entry.unique_id)
    }


def _rows(hass, owner):
    return list(er.async_entries_for_config_entry(er.async_get(hass), owner.entry_id))


def _snapshot(hass, source, destination):
    """Collect the complete inventory, including hidden and disabled entities."""
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), source.entry_id)
    _require(len(devices) == 1)
    device = devices[0]
    rows = _rows(hass, source)
    _require(
        any(
            row.domain == "light"
            and row.unique_id == source.unique_id.lower().replace(":", "_")
            for row in rows
        )
    )
    plan = {
        "phase": "pending" if destination == DOMAIN else "returning",
        "source": source.entry_id
        if destination == DOMAIN
        else source.data[MIGRATION]["source"],
        "device": device.id,
        "rows": {row.id: row.entity_id for row in rows},
    }
    _validate(
        hass, plan, source.unique_id.upper(), None if destination == DOMAIN else source
    )
    return plan


def _validate(hass, plan, address, target):
    """Check all ownership and key collisions before changing even one row."""
    config = hass.config_entries
    old = config.async_get_entry(plan["source"])
    _require(old and _eligible(old) and matches(hass, LEGACY, address) == [old])
    _require(matches(hass, DOMAIN, address) == ([target] if target else []))
    owners = {old.entry_id: LEGACY}
    if target:
        owners[target.entry_id] = DOMAIN
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    device = devices.async_get(plan["device"])
    _require(device and device.config_entry_id in owners and not device.disabled_by)
    _require(
        not device.config_subentry_id
        and not dr.async_entries_for_parent_device(devices, device.id)
    )
    _require((owners[device.config_entry_id], address) in device.identifiers)
    _require((dr.CONNECTION_BLUETOOTH, address) in device.connections)
    possible = devices.async_get_devices(
        identifiers={(LEGACY, address), (DOMAIN, address)}
    )
    _require({item.id for item in possible} == {device.id})
    rows = []
    for owner_id, domain in owners.items():
        _require(
            all(
                d.id == device.id
                for d in dr.async_entries_for_config_entry(devices, owner_id)
            )
        )
        for row in er.async_entries_for_config_entry(registry, owner_id):
            _require(
                row.platform == domain
                and row.device_id == device.id
                and not row.config_subentry_id
            )
            for platform in (LEGACY, DOMAIN):
                collision = registry.async_get_entity_id(
                    row.domain, platform, row.unique_id
                )
                _require(collision is None or collision == row.entity_id)
            rows.append(row)
    _require({row.id: row.entity_id for row in rows} == plan["rows"])
    _require(
        all(
            row.id in plan["rows"]
            for row in er.async_entries_for_device(
                registry, device.id, include_disabled_entities=True
            )
        )
    )
    return old, device, rows


def prepare(hass, source):
    """The config flow stores this journal on the new entry before setup."""
    _require(candidates(hass).get(source.entry_id) is source)
    return _snapshot(hass, source, DOMAIN)


def _phase(hass, entry, plan):
    hass.config_entries.async_update_entry(entry, data={**entry.data, MIGRATION: plan})


def _transfer(hass, target, plan, destination):
    """No awaits. HA removes old-owner rows if the device is moved first."""
    address = target.unique_id.upper()
    old, device, rows = _validate(hass, plan, address, target)
    owner = target if destination == DOMAIN else old
    registry = er.async_get(hass)
    _require(all(row.entity_id not in entity_sources(hass) for row in rows))
    for row in rows:
        if row.config_entry_id != owner.entry_id:
            registry.async_update_entity_platform(
                row.entity_id, destination, new_config_entry_id=owner.entry_id
            )
    if device.config_entry_id != owner.entry_id:
        identifiers = device.identifiers - {(DOMAIN, address), (LEGACY, address)}
        dr.async_get(hass).async_update_device(
            device.id,
            new_config_entry_id=owner.entry_id,
            new_identifiers=identifiers | {(destination, address)},
        )
    _verify(hass, owner, plan)


def _verify(hass, owner, plan):
    device = dr.async_get(hass).async_get(plan["device"])
    _require(device and device.config_entry_id == owner.entry_id)
    _require((owner.domain, owner.unique_id.upper()) in device.identifiers)
    rows = _rows(hass, owner)
    _require({row.id: row.entity_id for row in rows} == plan["rows"])
    _require(
        all(row.device_id == device.id and row.platform == owner.domain for row in rows)
    )


async def _restore(hass, target, plan):
    """Finish an interrupted or requested return before allowing legacy setup."""
    config = hass.config_entries
    old = config.async_get_entry(plan["source"])
    _require(old and _eligible(old))
    _phase(hass, target, {**plan, "phase": "returning"})
    _transfer(hass, target, plan, LEGACY)
    _phase(hass, target, {"source": old.entry_id, "phase": "returned"})
    if old.disabled_by:
        await config.async_set_disabled_by(old.entry_id, None)
    elif old.state != ConfigEntryState.LOADED:
        await config.async_reload(old.entry_id)
    _verify(hass, old, plan)


async def undo(hass, target):
    """Explicitly return an imported lamp, including edits made during testing."""
    config = hass.config_entries
    _require(target.domain == DOMAIN and target.state == ConfigEntryState.LOADED)
    _require(target.data.get(MIGRATION, {}).get("phase") == "complete")
    plan = _snapshot(hass, target, LEGACY)
    old = config.async_get_entry(plan["source"])
    _require(old.disabled_by and not _rows(hass, old))
    _require(await config.async_unload(target.entry_id))
    data = dict(target.data)
    data.pop(MIGRATION)
    config.async_update_entry(
        old,
        data={**data, BRIDGE: 1},
        title=target.title,
        options=dict(target.options),
        pref_disable_new_entities=target.pref_disable_new_entities,
        pref_disable_polling=target.pref_disable_polling,
    )
    await _restore(hass, target, plan)
    _require(not _rows(hass, target) and old.state == ConfigEntryState.LOADED)
    await config.async_remove(target.entry_id)


async def setup(hass, target, start, platforms):
    """Reconcile a confirmed transfer before adding entities in the new integration."""
    config = hass.config_entries
    plan = target.data[MIGRATION]
    old = config.async_get_entry(plan["source"])
    if plan["phase"] == "returned":
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="returned")
    if plan["phase"] == "returning":
        await _restore(hass, target, plan)
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="returned")
    if plan["phase"] == "complete":
        _require(matches(hass, LEGACY, target.unique_id) == ([old] if old else []))
        if old:
            _require(_eligible(old) and old.disabled_by and not _rows(hass, old))
        return await start(hass, target)
    _require(plan["phase"] == "pending")
    old, _, _ = _validate(hass, plan, target.unique_id.upper(), target)
    if old.state in (
        ConfigEntryState.SETUP_IN_PROGRESS,
        ConfigEntryState.UNLOAD_IN_PROGRESS,
    ):
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="migration_busy"
        )
    if old.state == ConfigEntryState.LOADED:
        _require(await config.async_unload(old.entry_id))
    _require(old.state.recoverable)
    forwarded = False
    try:
        config.async_update_entry(
            target,
            pref_disable_new_entities=old.pref_disable_new_entities,
            pref_disable_polling=old.pref_disable_polling,
        )
        _transfer(hass, target, plan, DOMAIN)
        forwarded = True
        _require(await start(hass, target))
        _verify(hass, target, plan)
        _require(
            all(
                row.disabled or row.entity_id in entity_sources(hass)
                for row in _rows(hass, target)
            )
        )
        if not old.disabled_by:
            await config.async_set_disabled_by(old.entry_id, ConfigEntryDisabler.USER)
        _require(old.disabled_by and not _rows(hass, old))
        _phase(hass, target, {"source": old.entry_id, "phase": "complete"})
    except (Exception, asyncio.CancelledError) as err:
        _LOGGER.exception("Neewer migration failed, restoring the legacy registry")
        if forwarded and hasattr(target, "runtime_data"):
            _require(await config.async_unload_platforms(target, platforms))
            await target.runtime_data.close()
        await _restore(hass, target, plan)
        if isinstance(err, asyncio.CancelledError):
            raise
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="returned"
        ) from err
    return True
