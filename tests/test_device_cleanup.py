"""启动对账、共享设备和异常响应回归。"""
from types import SimpleNamespace as Record
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.yomismart import device_cleanup as cleanup
from custom_components.yomismart.api import YomiSmartAPI, YomiSmartApiError


@pytest.mark.parametrize('active', [set(), {'still-bound'}])
def test_startup_removes_stale_registry_entries_without_memory_snapshot(active):
    stale = Record(id='old', identifiers={('yomismart', 'unbound')}, config_entries={'account'})
    kept = Record(id='kept', identifiers={('yomismart', 'still-bound')}, config_entries={'account'})
    unrelated = Record(id='foreign-domain', identifiers={('other', 'unbound')}, config_entries={'account'})
    registry, entities = MagicMock(), MagicMock()
    with patch.object(cleanup.dr, 'async_get', return_value=registry), patch.object(cleanup.er, 'async_get', return_value=entities), patch.object(cleanup.dr, 'async_entries_for_config_entry', return_value=[stale, kept, unrelated]) as entries, patch.object(cleanup.er, 'async_entries_for_config_entry', return_value=[Record(device_id='old', entity_id='sensor.legacy_unknown'), Record(device_id='kept', entity_id='sensor.kept')]):
        cleanup.reconcile_devices(object(), 'account', active)
    entries.assert_called_once_with(registry, 'account')
    registry.async_remove_device.assert_any_call('old')
    entities.async_remove.assert_any_call('sensor.legacy_unknown')
    removed = {call.args[0] for call in registry.async_remove_device.call_args_list}
    assert removed == ({'old', 'kept'} if not active else {'old'})
    registry.async_update_device.assert_not_called()


def test_shared_device_only_detaches_current_account():
    shared = Record(id='shared', identifiers={('yomismart', 'SN')}, config_entries={'account', 'other-account'})
    registry, entities = MagicMock(), MagicMock()
    with patch.object(cleanup.dr, 'async_get', return_value=registry), patch.object(cleanup.er, 'async_get', return_value=entities), patch.object(cleanup.dr, 'async_entries_for_config_entry', return_value=[shared]), patch.object(cleanup.er, 'async_entries_for_config_entry', return_value=[Record(device_id='shared', entity_id='sensor.owned')]) as owned:
        cleanup.reconcile_devices(object(), 'account', set())
    owned.assert_called_once_with(entities, 'account')
    entities.async_remove.assert_called_once_with('sensor.owned')
    registry.async_update_device.assert_called_once_with('shared', remove_config_entry_id='account')
    registry.async_remove_device.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize('payload', [None, {}, {'data': None}, {'code': 500, 'data': []}, {'code': 401, 'data': []}, {'data': [{}]}, {'data': [{'sn': 'SN'}]}])
async def test_invalid_cloud_list_is_not_an_authoritative_empty_list(payload):
    client = YomiSmartAPI(MagicMock(), 'access')
    with patch.object(client, '_request', AsyncMock(return_value=payload)):
        with pytest.raises(YomiSmartApiError):
            await client.devices()


@pytest.mark.asyncio
@pytest.mark.parametrize('payload', [{'code': 200, 'data': []}, {'devices': []}, []])
async def test_successful_empty_list_allows_cleanup(payload):
    client = YomiSmartAPI(MagicMock(), 'access')
    with patch.object(client, '_request', AsyncMock(return_value=payload)):
        assert await client.devices() == {}
