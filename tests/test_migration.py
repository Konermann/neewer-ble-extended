"""Exercise the actual bridge and destination packages in Core with simulated BLE."""

import os
import sys
import unittest
from importlib.util import find_spec
from unittest.mock import patch

if find_spec("homeassistant") is None:
    raise unittest.SkipTest("Install requirements-test.txt for migration tests")

from homeassistant import bootstrap, core, loader
from homeassistant import config_entries as ce
from homeassistant.components.light import device_action
from homeassistant.helpers import (
    area_registry as ar,
)
from homeassistant.helpers import (
    device_registry as dr,
)
from homeassistant.helpers import (
    entity_registry as er,
)
from test_homeassistant import ADDRESS, HomeAssistantBase

from custom_components.neewer_ble_extended import config_flow, migration
from custom_components.neewer_ble_extended.bridge import BRIDGE, LEGACY, MIGRATION
from custom_components.neewer_ble_extended.const import DOMAIN

LIGHT = "light.wohnzimmer_neewer"


def inventory(hass, entry):
    return {
        r.entity_id: (
            r.id,
            r.unique_id,
            r.device_id,
            r.name,
            r.area_id,
            r.disabled_by,
            r.hidden_by,
            r.labels,
            r.icon,
        )
        for r in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }


@unittest.skipUnless(
    os.getenv("NEEWER_LEGACY_ROOT"), "Set NEEWER_LEGACY_ROOT to the 0.4.1 checkout"
)
class MigrationTest(HomeAssistantBase):
    async def asyncSetUp(self):
        sys.path.append(os.environ["NEEWER_LEGACY_ROOT"])
        self.addCleanup(sys.path.remove, os.environ["NEEWER_LEGACY_ROOT"])
        from custom_components import neewer_ble as legacy

        await super().asyncSetUp()
        h = self.hass
        h.config.components.add(LEGACY)
        self.ble.name = self.info.name = "NW-20220051&FFFFFFFF"
        for name, value in [
            ("async_ble_device_from_address", self.ble),
            ("async_last_service_info", self.info),
            ("async_register_callback", lambda: None),
            ("async_track_unavailable", lambda: None),
        ]:
            self.enterContext(patch.object(legacy, name, return_value=value))
        self.seen = self.enterContext(
            patch.object(
                config_flow, "async_ble_device_from_address", return_value=self.ble
            )
        )
        self.old = ce.ConfigEntry(
            data={**self.entry.data, "presets": {"2": {"brightness": 40}}},
            title="Studio Key",
            domain=LEGACY,
            version=3,
            minor_version=1,
            unique_id=ADDRESS,
            options={"pause_bluetooth": True, "preset_slot": "2"},
            source="user",
            discovery_keys={},
            subentries_data=None,
            pref_disable_polling=True,
        )
        await h.config_entries.async_add(self.old)
        self.assertEqual(self.old.state, ce.ConfigEntryState.LOADED)
        await h.async_block_till_done()
        reg, devices = er.async_get(h), dr.async_get(h)
        rows = list(er.async_entries_for_config_entry(reg, self.old.entry_id))
        light = next(row for row in rows if row.domain == "light")
        self.device_id = light.device_id
        self.action = {
            "device_id": light.device_id,
            "entity_id": light.id,
            "domain": "light",
            "type": "turn_on",
            "brightness_pct": 60,
        }
        area = ar.async_get(h).async_create("Wohnzimmer").id
        devices.async_update_device(
            light.device_id, area_id=area, name_by_user="Studio CB"
        )
        reg.async_update_entity(
            light.entity_id,
            new_entity_id=LIGHT,
            name="Mein Licht",
            icon="mdi:lamp",
            area_id=area,
        )
        button = next(row for row in rows if row.entity_id.endswith("save_preset"))
        reg.async_update_entity(
            button.entity_id, disabled_by=er.RegistryEntryDisabler.USER
        )
        select = next(row for row in rows if row.entity_id.endswith("preset_slot"))
        reg.async_update_entity(select.entity_id, hidden_by=er.RegistryEntryHider.USER)
        await h.async_block_till_done()
        self.snapshot = inventory(h, self.old)

    async def transfer(self):
        flow = self.hass.config_entries.flow
        result = await flow.async_init(DOMAIN, context={"source": "user"})
        self.assertEqual(result.get("step_id"), "migrate", result)
        self.assertEqual(inventory(self.hass, self.old), self.snapshot)
        result = await flow.async_configure(
            result["flow_id"], user_input={"lamp": self.old.entry_id}
        )
        await self.hass.async_block_till_done()
        return result

    def verify(self, entry):
        self.assertEqual(entry.state, ce.ConfigEntryState.LOADED)
        self.assertEqual(inventory(self.hass, entry), self.snapshot)
        self.assertEqual(
            er.async_get(self.hass).async_get(LIGHT).platform, entry.domain
        )
        device = dr.async_get(self.hass).async_get(self.device_id)
        self.assertEqual(device.config_entry_id, entry.entry_id)
        self.assertEqual(device.identifiers, {(entry.domain, ADDRESS)})
        self.assertEqual(device.name_by_user, "Studio CB")
        self.assertTrue(entry.pref_disable_polling)
        self.assertEqual(self.hass.states.async_entity_ids("light"), [LIGHT])
        self.assertEqual(entry.data["presets"]["2"]["brightness"], 40)
        self.assertEqual(entry.options, self.old.options)

    async def test_move_restart_and_action(self):
        result = await self.transfer()
        entry = result["result"]
        self.verify(entry)
        self.assertTrue(self.old.disabled_by)
        self.assertFalse(inventory(self.hass, self.old))
        self.assertEqual(entry.data[MIGRATION]["phase"], "complete")
        self.assertNotEqual(entry.entry_id, self.old.entry_id)
        self.connect.assert_not_awaited()
        path = self.hass.config.config_dir
        await self.hass.config_entries.async_unload(entry.entry_id)
        await self.hass.async_stop(force=True)
        self.hass = h = core.HomeAssistant(path)
        loader.async_setup(h)
        h.config.skip_pip = True
        h.config_entries = ce.ConfigEntries(h, {})
        await loader.async_get_custom_components(h)
        self.assertTrue(await bootstrap.async_load_base_functionality(h))
        h.config.components.update({"bluetooth_adapters", "bluetooth", DOMAIN, LEGACY})
        self.assertTrue(h.config_entries.async_get_entry(self.old.entry_id).disabled_by)
        entry = h.config_entries.async_get_entry(entry.entry_id)
        self.assertTrue(await h.config_entries.async_setup(entry.entry_id))
        await h.async_block_till_done()
        self.verify(entry)
        await h.config_entries.async_remove(self.old.entry_id)
        self.assertTrue(await h.config_entries.async_reload(entry.entry_id))
        await h.async_block_till_done()
        self.verify(entry)
        lamp = entry.runtime_data
        with patch.object(lamp, "async_sync_state_after_connect", return_value=True):
            await lamp.configure_connection(False, 0)
        for target, level in [
            ({"entity_id": LIGHT}, 20),
            ({"device_id": self.device_id}, 40),
        ]:
            await h.services.async_call(
                "light",
                "turn_on",
                {"brightness": round(255 * level / 100)},
                target=target,
                blocking=True,
            )
            self.assertEqual(lamp.brightness, level)
        action = await device_action.async_validate_action_config(h, dict(self.action))
        await device_action.async_call_action_from_config(h, action, {}, core.Context())
        self.assertEqual(lamp.brightness, 60)
        await h.config_entries.async_unload(entry.entry_id)

    async def test_user_undo(self):
        entry = (await self.transfer())["result"]
        self.verify(entry)
        flow = self.hass.config_entries.flow
        form = await flow.async_init(DOMAIN, context={"source": "user"})
        confirm = await flow.async_configure(
            form["flow_id"], user_input={"lamp": entry.entry_id}
        )
        self.assertEqual(confirm["step_id"], "undo")
        result = await flow.async_configure(form["flow_id"], user_input={})
        self.assertEqual(result["reason"], "restored")
        await self.hass.async_block_till_done()
        self.assertIsNone(self.hass.config_entries.async_get_entry(entry.entry_id))
        self.verify(self.old)

    async def test_offline_keeps_original(self):
        self.seen.return_value = None
        self.assertEqual((await self.transfer())["reason"], "migration_offline")
        self.verify(self.old)

    async def test_unmarked_owner_and_duplicate_discovery(self):
        data = dict(self.old.data)
        data.pop(BRIDGE)
        self.hass.config_entries.async_update_entry(self.old, data=data)
        self.assertFalse(migration.candidates(self.hass))
        flow = config_flow.NeewerBLEConfigFlow()
        flow.hass = self.hass
        result = await flow.async_step_bluetooth(self.info)
        self.assertEqual(result["reason"], "other_owner")
        result = await flow.async_step_manual({"address": ADDRESS.lower()})
        self.assertEqual(result["reason"], "other_owner")
        self.verify(self.old)

    async def test_partial_transfer_rolls_back(self):
        reg = er.async_get(self.hass)
        transfer = reg.async_update_entity_platform
        calls = 0

        def fail_once(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 4:
                raise RuntimeError("interrupted transfer")
            return transfer(*args, **kwargs)

        with (
            patch.object(reg, "async_update_entity_platform", side_effect=fail_once),
            self.assertLogs(migration.__name__, "ERROR"),
        ):
            result = await self.transfer()
        entry = result["result"]
        self.assertEqual(entry.data[MIGRATION]["phase"], "returned")
        self.assertFalse(inventory(self.hass, entry))
        self.verify(self.old)

    async def test_conflicting_target_key_is_untouched(self):
        registry = er.async_get(self.hass)
        existing = registry.async_get_or_create(
            "light",
            DOMAIN,
            registry.async_get(LIGHT).unique_id,
            suggested_object_id="keep_me",
        )
        self.assertEqual((await self.transfer())["reason"], "migration_conflict")
        self.assertEqual(registry.async_get(existing.entity_id).id, existing.id)
        self.verify(self.old)

    async def test_resume_after_only_one_row_was_moved(self):
        config = self.hass.config_entries
        plan = migration.prepare(self.hass, self.old)
        self.assertTrue(await config.async_unload(self.old.entry_id))
        target = ce.ConfigEntry(
            data={**self.old.data, MIGRATION: plan},
            title=self.old.title,
            domain=DOMAIN,
            version=3,
            minor_version=1,
            unique_id=ADDRESS,
            options=dict(self.old.options),
            source="user",
            discovery_keys={},
            subentries_data=None,
            disabled_by=ce.ConfigEntryDisabler.USER,
        )
        await config.async_add(target)
        er.async_get(self.hass).async_update_entity_platform(
            LIGHT, DOMAIN, new_config_entry_id=target.entry_id
        )
        self.assertTrue(await config.async_set_disabled_by(target.entry_id, None))
        await self.hass.async_block_till_done()
        self.verify(target)
        self.assertFalse(migration.candidates(self.hass))
        self.assertTrue(self.old.disabled_by)

    async def test_failure_after_device_move_restores_old_owner(self):
        self.resolve.return_value = None
        with self.assertLogs(migration.__name__, "ERROR"):
            result = await self.transfer()
        target = result["result"]
        self.assertEqual(target.data[MIGRATION]["phase"], "returned")
        self.assertFalse(inventory(self.hass, target))
        self.verify(self.old)

    async def test_prevent_duplicate_when_another_flow_is_open(self):
        flow = self.hass.config_entries.flow
        waiting = await flow.async_init(DOMAIN, context={"source": "user"})
        entry = (await self.transfer())["result"]
        result = await flow.async_configure(
            waiting["flow_id"], user_input={"lamp": self.old.entry_id}
        )
        self.assertEqual(result["reason"], "migration_conflict")
        self.verify(entry)

    async def test_unloaded_legacy_entry_is_excluded(self):
        await self.hass.config_entries.async_set_disabled_by(
            self.old.entry_id, ce.ConfigEntryDisabler.USER
        )
        self.assertFalse(migration.candidates(self.hass))

    async def test_retry_after_failed_destination_entry_removal(self):
        self.resolve.return_value = None
        with self.assertLogs(migration.__name__, "ERROR"):
            failed = (await self.transfer())["result"]
        await self.hass.config_entries.async_remove(failed.entry_id)
        self.resolve.return_value = self.ble
        await self.hass.async_block_till_done()
        self.verify(self.old)
        self.verify((await self.transfer())["result"])
