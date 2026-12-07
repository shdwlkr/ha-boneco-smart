"""One-shot maintenance resets (after replacing the stick or after cleaning)."""
from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from .entity import BonecoEntity

# key, friendly name, data point, icon
BUTTONS = (
    ('reset_iss', 'Reset Ionic Silver Stick', '113', 'mdi:restart'),
    ('reset_cleaning', 'Reset cleaning reminder', '116', 'mdi:restart'),
)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BonecoResetButton(entry.runtime_data, *args) for args in BUTTONS])

class BonecoResetButton(BonecoEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, key, name, dp, icon):
        super().__init__(coordinator, key)
        self._attr_name = name
        self._dp = dp
        self._attr_icon = icon

    async def async_press(self):
        await self.coordinator.async_write({self._dp: True})
