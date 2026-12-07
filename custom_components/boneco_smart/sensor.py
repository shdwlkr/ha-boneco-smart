"""Measured humidity, temperature, the proprietary air-quality level, and maintenance counters."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTemperature, UnitOfTime
from .entity import BonecoEntity

SENSORS = (
    (SensorEntityDescription(key='humidity', name='Humidity', device_class=SensorDeviceClass.HUMIDITY,
                            native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT), '111', 1),
    (SensorEntityDescription(key='temperature', name='Temperature', device_class=SensorDeviceClass.TEMPERATURE,
                            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
                            state_class=SensorStateClass.MEASUREMENT), '12', 10),
    (SensorEntityDescription(key='air_quality_level', name='Air quality level', icon='mdi:air-filter',
                            state_class=SensorStateClass.MEASUREMENT), '118', 1),
    (SensorEntityDescription(key='iss_life', name='Ionic Silver Stick life', icon='mdi:timer-sand',
                            native_unit_of_measurement=UnitOfTime.HOURS, state_class=SensorStateClass.MEASUREMENT,
                            entity_category=EntityCategory.DIAGNOSTIC), '112', 1),
    (SensorEntityDescription(key='water_life', name='Water freshness', icon='mdi:water-check',
                            native_unit_of_measurement=UnitOfTime.HOURS, state_class=SensorStateClass.MEASUREMENT,
                            entity_category=EntityCategory.DIAGNOSTIC), '115', 1),
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    # Only create a sensor whose data point the device actually reports.
    # Humidifier-only models (e.g. W400 SMART) omit air quality (dp 118).
    async_add_entities([BonecoSensor(coordinator, description, dp, scale)
                        for description, dp, scale in SENSORS if dp in coordinator.data])

class BonecoSensor(BonecoEntity, SensorEntity):
    def __init__(self, coordinator, description, dp, scale):
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._dp = dp
        self._scale = scale

    @property
    def native_value(self):
        value = self.coordinator.data.get(self._dp)
        return value / self._scale if type(value) in (int, float) else None
