"""LAN validation, real HA setup/services, and disconnect recovery."""
from unittest.mock import patch

import pytest
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.boneco_smart.client import BonecoClient, BonecoError


@pytest.mark.parametrize("values", [
    {}, {"1": 1}, {"105": 53}, {"105": True}, {"105": float("nan")},
    {"105": 75}, {"106": 1.5}, {"106": -1}, {"104": "Unknown"}, {"11": True},
])
def test_invalid_commands_never_touch_device(device, credentials, values):
    client = BonecoClient(**credentials)
    with pytest.raises(ValueError):
        client.write(values)
    assert device.commands == []
    assert device.closed == 0


def test_invalid_status_and_socket_cleanup(device, credentials):
    client = BonecoClient(**credentials)
    device.response = {"Error": "Wrong key", "Err": "914"}
    with pytest.raises(BonecoError):
        client.read()
    assert device.closed == 2  # one retry, each attempt releases its socket
    device.fail = True
    with pytest.raises(BonecoError):
        client.read()
    with pytest.raises(BonecoError):
        client.write({"1": False})
    assert device.closed == 5


def test_read_retries_once(device, credentials):
    client = BonecoClient(**credentials)
    status, calls = device.status, []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise OSError("Slow to answer")
        return status()

    device.status = flaky
    assert client.read()["1"] is True
    assert len(calls) == 2


async def setup_entry(hass, credentials):
    entry = MockConfigEntry(domain="boneco_smart", title="BONECO SMART",
                            unique_id=credentials["device_id"], data=credentials)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_setup_controls_and_recovery(hass, device, credentials):
    entry = await setup_entry(hass, credentials)
    humidifier = "humidifier.boneco_smart"
    function = "select.boneco_smart_function"
    fan = "number.boneco_smart_fan_level"
    state = hass.states.get(humidifier)
    assert state.state == "on"
    assert state.attributes["humidity"] == 50
    assert state.attributes["current_humidity"] == 59
    assert state.attributes["mode"] == "Baby"
    assert state.attributes["target_humidity_step"] == 5
    assert hass.states.get(function).state == "Hybrid"
    assert hass.states.get(fan).state == "0"
    assert hass.states.get("sensor.boneco_smart_temperature").state == "21.7"
    assert hass.states.get("sensor.boneco_smart_humidity").state == "59.0"
    quality = hass.states.get("sensor.boneco_smart_air_quality_level")
    assert quality.state == "0.0"
    assert "device_class" not in quality.attributes
    assert device.commands == []

    async def call(domain, service, entity_id, **data):
        await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True)
        await hass.async_block_till_done()

    await call("humidifier", "set_humidity", humidifier, humidity=55)
    await call("humidifier", "set_mode", humidifier, mode="Sleep")
    await call("select", "select_option", function, option="Purifier")
    await call("number", "set_value", fan, value=3)
    await call("humidifier", "turn_off", humidifier)
    await call("humidifier", "turn_on", humidifier)
    assert device.commands == [
        {"105": 55}, {"104": "Sleep"}, {"3": "Purifier"},
        {"104": "Custom", "106": 3}, {"1": False}, {"1": True},
    ]
    assert hass.states.get(humidifier).attributes["mode"] == "Custom"
    assert hass.states.get(fan).state == "3"
    with pytest.raises(ServiceValidationError):
        await call("humidifier", "set_humidity", humidifier, humidity=53)
    assert len(device.commands) == 6

    device.fail = True
    with pytest.raises(HomeAssistantError):
        await call("humidifier", "turn_off", humidifier)
    assert hass.states.get(humidifier).state == STATE_UNAVAILABLE
    device.fail = False
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(humidifier).state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_extra_controls(hass, device, credentials):
    entry = await setup_entry(hass, credentials)

    # Readings reflect the fixture.
    assert hass.states.get("switch.boneco_smart_child_lock").state == "off"
    assert hass.states.get("switch.boneco_smart_ionic_silver_stick").state == "on"
    assert hass.states.get("number.boneco_smart_display_brightness").state == "50"
    assert hass.states.get("select.boneco_smart_display_light").state == "Auto"
    assert hass.states.get("select.boneco_smart_operating_mode").state == "Baby"
    assert hass.states.get("sensor.boneco_smart_ionic_silver_stick_life").state == "7055.0"
    assert hass.states.get("sensor.boneco_smart_water_freshness").state == "222.0"
    assert hass.states.get("binary_sensor.boneco_smart_replace_ionic_silver_stick").state == "off"
    assert device.commands == []

    async def call(domain, service, entity_id, **data):
        await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True)
        await hass.async_block_till_done()

    await call("switch", "turn_on", "switch.boneco_smart_child_lock")
    await call("switch", "turn_off", "switch.boneco_smart_ionic_silver_stick")
    await call("select", "select_option", "select.boneco_smart_display_light", option="Manual")
    await call("select", "select_option", "select.boneco_smart_operating_mode", option="Sleep")
    await call("number", "set_value", "number.boneco_smart_display_brightness", value=20)
    await call("button", "press", "button.boneco_smart_reset_ionic_silver_stick")
    await call("button", "press", "button.boneco_smart_reset_cleaning_reminder")
    assert device.commands == [
        {"7": True}, {"114": False}, {"107": "Manual"}, {"104": "Sleep"},
        {"107": "Manual", "103": 20}, {"113": True}, {"116": True},
    ]
    assert hass.states.get("switch.boneco_smart_child_lock").state == "on"
    assert hass.states.get("select.boneco_smart_operating_mode").state == "Sleep"

    # Rejects out-of-range brightness before touching the device.
    with pytest.raises(ServiceValidationError):
        await call("number", "set_value", "number.boneco_smart_display_brightness", value=150)
    assert len(device.commands) == 7

    # The replace-stick reminder is bit 1 of the reminder bitmap (dp 108).
    device.response['dps']['108'] = 2
    await entry.runtime_data.async_refresh()
    assert hass.states.get("binary_sensor.boneco_smart_replace_ionic_silver_stick").state == "on"
    assert hass.states.get("binary_sensor.boneco_smart_needs_cleaning").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_humidifier_only_model_hides_purifier_entities(hass, device, credentials):
    # A humidifier-only unit (e.g. W400 SMART) does not report air quality (dp 118).
    del device.response['dps']['118']
    entry = await setup_entry(hass, credentials)

    # The air-quality sensor and the Function selector are not created.
    assert hass.states.get('sensor.boneco_smart_air_quality_level') is None
    assert hass.states.get('select.boneco_smart_function') is None

    # Everything else is still there.
    assert hass.states.get('humidifier.boneco_smart').state == 'on'
    assert hass.states.get('select.boneco_smart_operating_mode').state == 'Baby'
    assert hass.states.get('select.boneco_smart_display_light').state == 'Auto'
    assert hass.states.get('sensor.boneco_smart_humidity').state == '59.0'
    assert hass.states.get('switch.boneco_smart_child_lock').state == 'off'
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_maintenance_alerts(hass, device, credentials):
    entry = await setup_entry(hass, credentials)
    low_water = 'binary_sensor.boneco_smart_low_water'
    needs_cleaning = 'binary_sensor.boneco_smart_needs_cleaning'
    dps = device.response['dps']

    def states():
        return hass.states.get(low_water).state, hass.states.get(needs_cleaning).state

    assert states() == ('off', 'off')

    for fault, reminder, expected in (
        (16, 8, ('on', 'off')),   # No water and cleaning mode
        (64, 4, ('off', 'on')),  # Change water and cleaning reminder
        (80, 12, ('on', 'on')),  # Both alerts alongside other flags
        (0, 0, ('off', 'off')),
    ):
        dps.update({'22': fault, '108': reminder})
        await entry.runtime_data.async_refresh()
        assert states() == expected

    del dps['22']
    dps['108'] = True
    await entry.runtime_data.async_refresh()
    assert states() == (STATE_UNKNOWN, STATE_UNKNOWN)
    assert hass.states.get('sensor.boneco_smart_temperature').state == '21.7'
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_config_flow(hass, device, credentials):
    flow = await hass.config_entries.flow.async_init("boneco_smart", context={"source": "user"})
    assert flow["type"] == FlowResultType.FORM
    bad = {**credentials, "local_key": "short"}
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], bad)
    assert flow["errors"] == {"base": "invalid_input"}
    device.fail = True
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], credentials)
    assert flow["errors"] == {"base": "cannot_connect"}
    device.fail = False
    with patch("custom_components.boneco_smart.async_setup_entry", return_value=True):
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], credentials)
        await hass.async_block_till_done()
    assert flow["type"] == FlowResultType.CREATE_ENTRY
    assert flow["data"] == credentials
    flow = await hass.config_entries.flow.async_init("boneco_smart", context={"source": "user"}, data=credentials)
    assert flow["type"] == FlowResultType.ABORT
    assert flow["reason"] == "already_configured"


async def test_reconfigure_updates_local_key_without_losing_entry(hass, device, credentials):
    entry = await setup_entry(hass, credentials)
    new_credentials = {**credentials, "local_key": "fedcba9876543210"}

    flow = await entry.start_reconfigure_flow(hass)
    assert flow["type"] == FlowResultType.FORM
    assert flow["step_id"] == "reconfigure"

    bad = {**new_credentials, "local_key": "short"}
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], bad)
    assert flow["errors"] == {"base": "invalid_input"}

    device.fail = True
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], new_credentials)
    assert flow["errors"] == {"base": "cannot_connect"}

    device.fail = False
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], new_credentials)
    await hass.async_block_till_done()
    assert flow["type"] == FlowResultType.ABORT
    assert flow["reason"] == "reconfigure_successful"
    assert entry.data == new_credentials
    assert hass.states.get("humidifier.boneco_smart") is not None


async def test_failed_first_poll_retries(hass, device, credentials):
    device.fail = True
    entry = MockConfigEntry(domain="boneco_smart", data=credentials)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state.name == "SETUP_RETRY"


async def test_brief_dropouts_keep_last_state(hass, device, credentials):
    entry = await setup_entry(hass, credentials)
    humidifier = "humidifier.boneco_smart"
    device.fail = True
    for _ in range(2):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(humidifier).state == "on"
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(humidifier).state == STATE_UNAVAILABLE
    device.fail = False
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(humidifier).state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)
