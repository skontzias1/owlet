"""Test the firmware, base station and raw status entities."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import PropertyMock, patch

import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import async_init_integration, load_fixture

PREFIX = "owlet_sock_serial_number"
RAW_CODES = [
    f"sensor.{PREFIX}_alert_paused_status",
    f"sensor.{PREFIX}_alerts_mask",
    f"sensor.{PREFIX}_sock_connection_status",
    f"sensor.{PREFIX}_base_battery_status",
    f"binary_sensor.{PREFIX}_dream_priority_alarm",
]


async def _setup(hass: HomeAssistant, properties: dict[str, Any]):
    entry = await async_init_integration(hass, skip_setup=True)
    with patch(
        "custom_components.owlet.OwletAPI.get_properties", return_value=properties
    ), patch("custom_components.owlet.OwletAPI.authenticate", return_value=None), patch(
        "custom_components.owlet.OwletAPI.get_devices",
        return_value=json.loads(load_fixture("get_devices.json")),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _fixture(name: str = "update_properties_asleep.json") -> dict[str, Any]:
    return json.loads(load_fixture(name))


async def test_firmware_and_base_station_state(hass: HomeAssistant) -> None:
    """Firmware versions and the base station state are on by default."""
    await _setup(hass, _fixture())

    assert (
        hass.states.get(f"sensor.{PREFIX}_base_station_firmware").state
        == "3.8.0.0-6ede9d9"
    )
    assert hass.states.get(f"sensor.{PREFIX}_sock_firmware").state == "3.5.0.0-efc769f"
    assert (
        hass.states.get(f"binary_sensor.{PREFIX}_base_station_monitoring").state == "on"
    )


async def test_base_station_state_is_unavailable_on_the_charger(
    hass: HomeAssistant,
) -> None:
    """Like the switch, the base station state isn't reported while charging."""
    await _setup(hass, _fixture("update_properties_charging.json"))

    assert (
        hass.states.get(f"binary_sensor.{PREFIX}_base_station_monitoring").state
        == "unavailable"
    )


async def test_raw_status_codes_start_disabled(hass: HomeAssistant) -> None:
    """Owlet's undocumented status codes are registered but disabled."""
    await _setup(hass, _fixture())

    registry = er.async_get(hass)
    for entity_id in RAW_CODES:
        assert hass.states.get(entity_id) is None
        assert registry.async_get(entity_id).disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_raw_status_codes_follow_the_payload(hass: HomeAssistant) -> None:
    """Once enabled, the raw codes show exactly what Owlet sent."""
    properties = _fixture()
    raw = properties["response"]
    raw["PREVIEW_DRM_PRIORITY_ALARM"]["value"] = 1
    raw["BASE_MON_STATUS"] = {"value": 9}
    vitals = json.loads(raw["REAL_TIME_VITALS"]["value"])
    vitals.update({"aps": 1, "alrt": 41, "sc": 0})
    raw["REAL_TIME_VITALS"]["value"] = json.dumps(vitals)

    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        new_callable=PropertyMock,
        return_value=True,
    ):
        await _setup(hass, properties)

    assert hass.states.get(f"binary_sensor.{PREFIX}_dream_priority_alarm").state == "on"
    assert hass.states.get(f"sensor.{PREFIX}_base_monitoring_status").state == "9"
    assert hass.states.get(f"sensor.{PREFIX}_alert_paused_status").state == "1"
    assert hass.states.get(f"sensor.{PREFIX}_alerts_mask").state == "41"
    assert hass.states.get(f"sensor.{PREFIX}_sock_connection_status").state == "0"
    assert hass.states.get(f"sensor.{PREFIX}_base_battery_status").state == "4"


@pytest.mark.parametrize("value", ["missing", None, "not json", '{"app": null}'])
async def test_unreadable_base_version_only_drops_that_sensor(
    hass: HomeAssistant, value: str | None
) -> None:
    """A missing or unreadable base version costs only the firmware sensor."""
    properties = _fixture()
    if value == "missing":
        del properties["response"]["oem_base_version"]
    else:
        properties["response"]["oem_base_version"]["value"] = value

    entry = await _setup(hass, properties)

    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(f"sensor.{PREFIX}_base_station_firmware") is None
    assert hass.states.get(f"sensor.{PREFIX}_heart_rate").state == "97.0"
