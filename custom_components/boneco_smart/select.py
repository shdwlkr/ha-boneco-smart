"""Operating-mode preset, display-light mode, and (on purifier models) the function."""
from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from .client import FUNCTIONS, LIGHT_MODES, PRESETS
from .entity import BonecoEntity

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    entities = [BonecoOperatingMode(coordinator), BonecoLightMode(coordinator)]
    # Humidifier/Purifier/Hybrid only means something on air-purifier models,
    # which are also the ones that report an air-quality reading (dp 118).
    # Humidifier-only units (e.g. W400 SMART) don't, so the selector is hidden.
    if '118' in coordinator.data:
        entities.append(BonecoFunction(coordinator))
    async_add_entities(entities)

class BonecoOperatingMode(BonecoEntity, SelectEntity):
    _attr_name = 'Operating mode'
    _attr_icon = 'mdi:tune-variant'
    _attr_options = list(PRESETS)

    def __init__(self, coordinator):
        super().__init__(coordinator, 'operating_mode')

    @property
    def current_option(self):
        return self.coordinator.data.get('104')

    async def async_select_option(self, option):
        await self.coordinator.async_write({'104': option})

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
