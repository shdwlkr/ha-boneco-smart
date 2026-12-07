"""Child lock and the Ionic Silver Stick (ISS) function toggle."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from .entity import BonecoEntity

# key, friendly name, data point, icon, entity category
SWITCHES = (
    ('child_lock', 'Child lock', '7', 'mdi:lock', None),
    ('use_iss', 'Ionic Silver Stick', '114', 'mdi:silverware-clean', EntityCategory.CONFIG),
)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BonecoSwitch(entry.runtime_data, *args) for args in SWITCHES])

class BonecoSwitch(BonecoEntity, SwitchEntity):
    def __init__(self, coordinator, key, name, dp, icon, category):
        super().__init__(coordinator, key)
        self._attr_name = name
        self._dp = dp
        self._attr_icon = icon
        self._attr_entity_category = category

    @property
    def is_on(self):
        value = self.coordinator.data.get(self._dp)
        return value if type(value) is bool else None

    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_write({self._dp: True})

    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_write({self._dp: False})
