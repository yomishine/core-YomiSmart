"""设备改名与账号隔离、用户自定义名称保留回归。"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from custom_components.yomismart.device_names import sync_device_names


def test_cloud_rename_preserves_custom_name_and_identity():
    device = SimpleNamespace(id='stable-id', name='Old', name_by_user='My name', identifiers={('yomismart', 'SN1')})
    registry = MagicMock()
    with patch('custom_components.yomismart.device_names.dr.async_get', return_value=registry), patch('custom_components.yomismart.device_names.dr.async_entries_for_config_entry', return_value=[device]) as entries:
        sync_device_names(object(), {'SN1': SimpleNamespace(name='New')}, 'account-a')
    entries.assert_called_once_with(registry, 'account-a')
    registry.async_update_device.assert_called_once_with('stable-id', name='New')
    assert device.name_by_user == 'My name'


def test_unchanged_name_and_unregistered_device_do_not_write():
    registry = MagicMock()
    device = SimpleNamespace(name='Same', identifiers={('yomismart', 'SN1')})
    with patch('custom_components.yomismart.device_names.dr.async_get', return_value=registry), patch('custom_components.yomismart.device_names.dr.async_entries_for_config_entry', return_value=[device]):
        sync_device_names(object(), {'SN1': SimpleNamespace(name='Same'), 'SN2': SimpleNamespace(name='New')}, 'account-a')
    registry.async_update_device.assert_not_called()
