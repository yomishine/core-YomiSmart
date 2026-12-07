"""根据成功取得的云端快照清理当前账号的残留设备。"""

from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import DOMAIN


def reconcile_devices(hass, entry_id: str, active_sns: set[str]) -> None:
    """以持久注册表为准，兼容启动时无内存快照的情况。"""
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    owned_entities = list(er.async_entries_for_config_entry(entities, entry_id))
    for device in list(dr.async_entries_for_config_entry(devices, entry_id)):
        sns = {value for domain, value in device.identifiers if domain == DOMAIN}
        if not sns or sns & active_sns:
            continue
        for entity in owned_entities:
            if entity.device_id == device.id:
                entities.async_remove(entity.entity_id)
        if device.config_entries - {entry_id}:
            devices.async_update_device(device.id, remove_config_entry_id=entry_id)
        else:
            devices.async_remove_device(device.id)
