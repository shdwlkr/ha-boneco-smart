"""Serialize local requests and share one status poll across entities."""
import asyncio
from datetime import timedelta
import logging
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .client import BonecoClient, BonecoError
from .const import CONF_DEVICE_ID, CONF_LOCAL_KEY, DOMAIN

_LOGGER = logging.getLogger(__name__)
# Polls that may fail in a row before entities go unavailable; last values are kept meanwhile.
MAX_MISSED_POLLS = 2

class BonecoCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN,
                         update_interval=timedelta(seconds=30), always_update=False)
        self.device_id = entry.data[CONF_DEVICE_ID]
        self.client = BonecoClient(entry.data['host'], self.device_id, entry.data[CONF_LOCAL_KEY])
        self._lock = asyncio.Lock()
        self._missed = 0

    async def _async_update_data(self):
        async with self._lock:
            try:
                data = await self.hass.async_add_executor_job(self.client.read)
            except BonecoError as exc:
                if self.data is None or self._missed >= MAX_MISSED_POLLS:
                    raise UpdateFailed(str(exc)) from exc
                self._missed += 1
                _LOGGER.debug('Missed poll %s of %s: %s', self._missed, MAX_MISSED_POLLS, exc)
                return self.data
            self._missed = 0
            return data

    async def async_write(self, values):
        async with self._lock:
            try:
                data = await self.hass.async_add_executor_job(self.client.write, values)
            except ValueError as exc:
                raise ServiceValidationError(str(exc)) from exc
            except BonecoError as exc:
                self.async_set_update_error(exc)
                raise HomeAssistantError(str(exc)) from exc
        self._missed = 0
        self.async_set_updated_data(data)
