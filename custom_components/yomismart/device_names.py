"""将云端名称同步到当前账号设备注册表，保留用户命名。"""

from homeassistant.helpers import device_registry as dr

from .const import DOMAIN


def sync_device_names(hass, devices, entry_id: str) -> None:
    """按配置条目查找，兼容同一设备出现在多个账号下。"""
    registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(registry, entry_id):
        for domain, sn in device.identifiers:
            if domain != DOMAIN or sn not in devices:
                continue
            if device.name != devices[sn].name:
                registry.async_update_device(device.id, name=devices[sn].name)
            break
