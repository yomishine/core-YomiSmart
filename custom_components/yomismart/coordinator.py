"""Data coordinator for YomiSmart devices."""

import asyncio
from datetime import timedelta
import logging
from typing import TypeAlias, override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    YomiSmartAPI,
    YomiSmartApiError,
    YomiSmartAuthError,
    YomiSmartDevice,
)
from .const import DEFAULT_POLL_INTERVAL, DOMAIN, REQUEST_TIMEOUT
from .device_names import sync_device_names
from .device_cleanup import reconcile_devices

_LOGGER = logging.getLogger(__name__)

YomiSmartConfigEntry: TypeAlias = ConfigEntry["YomiSmartUpdateCoordinator"]


class YomiSmartUpdateCoordinator(
    DataUpdateCoordinator[dict[str, YomiSmartDevice]]
):
    """Fetch device snapshots and notify entities."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        api_client: YomiSmartAPI,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_POLL_INTERVAL),
        )
        self.api_client = api_client
        self._entry_id = config_entry.entry_id

    @override
    async def _async_update_data(self) -> dict[str, YomiSmartDevice]:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                devices = await self.api_client.devices()
        except YomiSmartAuthError as err:
            raise ConfigEntryAuthFailed from err
        except YomiSmartApiError as err:
            if self.data:
                _LOGGER.warning(
                    "YomiSmart cloud is unavailable; refreshing cached devices locally: %s",
                    err,
                )
                devices = dict(self.data)
                for device in devices.values():
                    if device.device_type == "SP01":
                        device.state["online"] = False
            else:
                raise UpdateFailed(
                    f"Error communicating with YomiSmart: {err}"
                ) from err
        else:
            sync_device_names(self.hass, devices, self._entry_id)
            reconcile_devices(self.hass, self._entry_id, set(devices))
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                return await self.api_client.refresh_local_state(devices)
        except YomiSmartAuthError as err:
            raise ConfigEntryAuthFailed from err
        except YomiSmartApiError as err:
            raise UpdateFailed(f"Error communicating with YomiSmart: {err}") from err
