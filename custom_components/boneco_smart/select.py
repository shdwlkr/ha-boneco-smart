"""Operating function and the display-light mode."""
from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from .client import FUNCTIONS, LIGHT_MODES
from .entity import BonecoEntity

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BonecoFunction(entry.runtime_data), BonecoLightMode(entry.runtime_data)])

class BonecoFunction(BonecoEntity, SelectEntity):
    _attr_name = 'Function'
    _attr_icon = 'mdi:air-purifier'
    _attr_options = list(FUNCTIONS)

    def __init__(self, coordinator):
        super().__init__(coordinator, 'function')

    @property
    def current_option(self):
        return self.coordinator.data['3']

    async def async_select_option(self, option):
        await self.coordinator.async_write({'3': option})

class BonecoLightMode(BonecoEntity, SelectEntity):
    _attr_name = 'Display light'
    _attr_icon = 'mdi:brightness-auto'
    _attr_options = list(LIGHT_MODES)
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator):
        super().__init__(coordinator, 'light_mode')

    @property
    def current_option(self):
        return self.coordinator.data.get('107')

    async def async_select_option(self, option):
        await self.coordinator.async_write({'107': option})
