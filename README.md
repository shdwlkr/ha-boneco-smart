# BONECO SMART for Home Assistant

Control a BONECO SMART humidifier/air washer directly over your home Wi-Fi using Tuya LAN protocol 3.5. Keep its existing BONECO SMART app pairing. No Tuya account, MQTT broker, cloud service, or emulator is used during normal operation.

**Confirmed working:**
- **H700 SMART** — original target device, maintained and tested by [sftsk](https://github.com/sftsk/ha-boneco-smart).
- **W400 SMART** — confirmed working in this fork (see [upstream issue #2](https://github.com/sftsk/ha-boneco-smart/issues/2) and this fork's own testing against a physical unit). It reports the same Tuya data points as the H700 SMART except `air_quality_value`, which the W400 SMART does not have a sensor for; the `Air quality level` entity simply stays unavailable on that model.

Other BONECO SMART models likely share the same Tuya data-point schema and may work too, but have not been tested.

This is an unofficial community integration, unaffiliated with BONECO. Tested with Home Assistant **2026.10.4**; the package requires Home Assistant 2026.10 or newer.

## Install

Through HACS or Home Assistant's built-in Marketplace:

1. Add `https://github.com/shdwlkr/ha-boneco-smart` as a custom integration repository.
2. Find **BONECO SMART (H700 / W400)** and download it.
3. Restart Home Assistant.
4. Open **Settings → Devices & services → Add integration**, search for **BONECO SMART**, and enter your device's IP address, device ID, and local key.

For later releases, install the offered update and restart Home Assistant. Your saved device configuration is retained.

## Manual install

Download a source archive from [Releases](https://github.com/shdwlkr/ha-boneco-smart/releases), extract it, and copy `custom_components/boneco_smart` into your Home Assistant configuration directory. The resulting path should be `/config/custom_components/boneco_smart/manifest.json`. Restart Home Assistant and add the integration through Settings as above.

## Device credentials

Setup requires the device's LAN address, Tuya device ID, and **16-byte local key**. The integration checks the connection before saving the entry. Credentials are entered locally in Home Assistant and are never sent to this repository.

The device ID shown by the BONECO app is not the local key. Obtaining the key is a separate setup step; this integration does not extract credentials or provide a cloud login. If preserving your current app pairing matters, do not reset the device or pair it with another app just to obtain a key. Re-pairing may replace its current key and app pairing. See the discussion in [issue #1](https://github.com/sftsk/ha-boneco-smart/issues/1) for one way this has been done while keeping the BONECO SMART app pairing intact.

Home Assistant stores the key in its configuration storage. Protect backups and do not post the key or account sessions in GitHub issues. No real device credentials are included in this repository.

## Controls and readings

| Entity | Function |
| --- | --- |
| Humidifier | Power; target humidity 30–70% in steps of 5%; Custom, Auto, Baby, and Sleep presets |
| Operating mode | Custom, Auto, Baby, or Sleep preset (same as the humidifier's mode, as a standalone dropdown) |
| Function | Humidifier, Purifier, or Hybrid — only on models that report air quality (not the W400 SMART) |
| Fan level | Native device level 0–6; changing this also selects the Custom preset |
| Display light | Auto or Manual |
| Display brightness | 0–100%; changing it switches the display light to Manual |
| Child lock | Locks the physical controls |
| Ionic Silver Stick | Enables/disables the ISS antibacterial function |
| Reset Ionic Silver Stick | Button: clears the ISS counter after replacing the stick |
| Reset cleaning reminder | Button: clears the cleaning reminder after a clean |
| Humidity | Current relative humidity |
| Temperature | Current temperature in °C |
| Air quality level | BONECO's proprietary 0–8 reading; it is not a standard AQI or PM2.5 measurement. Only on models that report it (not the W400 SMART). |
| Ionic Silver Stick life | Remaining ISS life, in hours (diagnostic) |
| Water freshness | Remaining water-freshness time, in hours (diagnostic) |
| Low water | Turns on when the device reports that it is out of water |
| Needs cleaning | Turns on when the device reports its cleaning reminder |
| Replace Ionic Silver Stick | Turns on when the device reports the ISS should be replaced |

Entities are only created for data points the device actually reports, so a humidifier-only model such as the W400 SMART simply won't show the air-quality sensor or the Function selector.

Status refreshes every 30 seconds and immediately after a command. Automatic presets may manage the fan themselves. A command reads back the reported state; the integration does not assume that a requested value was applied.

## Connection problems

- Give the device a DHCP reservation in your router so its address stays stable.
- Home Assistant must reach the device on TCP port 6668. VLAN or guest-network isolation can prevent this.
- If setup or commands time out, close the BONECO app and retry. Some Tuya firmware limits simultaneous LAN clients.
- Do not reset or re-pair the device to troubleshoot this integration. If its address or key changes, remove this integration entry and add it again with the updated values.
- The BONECO app can continue to use its existing pairing. This integration does not change the device's own cloud connection or firewall rules.

## Verification and development

Tested on Home Assistant **2026.10.4**, Python **3.14.10**, and TinyTuya **1.20.0**. Automated tests cover setup, service-to-data-point mappings, maintenance alerts, command validation, socket cleanup, offline recovery, and duplicate configuration. GitHub Actions runs the tests, HACS validation, and hassfest on pushes and pull requests.

The client has successfully read and controlled a physical H700 SMART and a physical W400 SMART over their LAN connection.

For development, in a separate Python 3.14 virtual environment:

```sh
python -m pip install pytest-homeassistant-custom-component tinytuya==1.20.0
python -m pytest -q
```

`device-schema.json` contains the verified device schema (shared by the H700 SMART and W400 SMART), and `tests/status.json` contains a sanitized status fixture. The integration uses [TinyTuya](https://github.com/jasonacox/tinytuya) for the encrypted LAN protocol and the [Home Assistant humidifier API](https://contributors.home-assistant.io/core/entities/humidifier/).

To publish an update, change the version in `custom_components/boneco_smart/manifest.json`, run the tests, push the commit, then create a matching GitHub release such as `v0.2.0`.

## Remove

Remove the integration from **Settings → Devices & services**, then remove its download and restart Home Assistant. For a manual installation, delete `/config/custom_components/boneco_smart` after removing the integration entry.

## Credits

Originally created by [sftsk](https://github.com/sftsk) for the H700 SMART. This fork adds and maintains confirmed support for the W400 SMART.

## License

[MIT](LICENSE). The included generic integration icon is original project artwork, not the BONECO logo.
