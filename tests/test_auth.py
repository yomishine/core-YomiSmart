"""授权错误分类与换码回归测试。"""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.yomismart import api
from custom_components.yomismart.config_flow import YomiSmartConfigFlow

TOKEN = {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600, "account_id": "42"}


@pytest.mark.asyncio
async def test_existing_account_replaces_credentials_without_creating_entry():
    flow = YomiSmartConfigFlow()
    flow.hass = MagicMock()
    flow.context = {"source": "user"}
    entry = SimpleNamespace(entry_id="existing-entry", unique_id="42", data={"account_id": "42", "access_token": "old", "refresh_token": "old", "custom": "keep"})
    def save_entry(**kwargs):
        kwargs['entry'].data = kwargs['data']
        return True
    flow.hass.config_entries.async_update_entry.side_effect = save_entry
    with (
        patch.object(api.YomiSmartAPI, 'exchange_auth_code', AsyncMock(return_value=TOKEN)),
        patch.object(flow, 'async_set_unique_id', AsyncMock(return_value=entry)),
    ):
        result = await flow.async_step_user({"code": "123-456"})
    assert result['reason'] == 'reauth_successful'
    flow.hass.config_entries.async_schedule_reload.assert_called_once_with('existing-entry')
    data = entry.data
    assert data['custom'] == 'keep'
    assert data['access_token'] == 'new-access'
    assert data['refresh_token'] == 'new-refresh'
    assert data['account_id'] == '42'


@pytest.mark.asyncio
async def test_reauth_rejects_different_account():
    flow = YomiSmartConfigFlow()
    flow.hass = MagicMock()
    entry = SimpleNamespace(data={"account_id": "other", "access_token": "old"})
    with (
        patch.object(api.YomiSmartAPI, 'exchange_auth_code', AsyncMock(return_value=TOKEN)),
        patch.object(flow, '_get_reauth_entry', return_value=entry),
    ):
        result = await flow.async_step_reauth_confirm({"code": "123-456"})
    assert result['reason'] == 'wrong_account'
    assert entry.data['access_token'] == 'old'


def test_shipped_translations_have_resolved_messages():
    root = Path(__file__).resolve().parents[1] / 'custom_components/yomismart'
    for path in [root / 'strings.json', * (root / 'translations').glob('*.json')]:
        data = json.loads(path.read_text())
        assert '[%key:' not in json.dumps(data)
        assert data['config']['abort']['reauth_successful']


@pytest.mark.asyncio
async def test_first_account_creates_entry():
    flow = YomiSmartConfigFlow()
    flow.hass = MagicMock()
    flow.context = {"source": "user"}
    with (
        patch.object(api.YomiSmartAPI, 'exchange_auth_code', AsyncMock(return_value=TOKEN)),
        patch.object(flow, 'async_set_unique_id', AsyncMock(return_value=None)),
        patch.object(flow, '_abort_if_unique_id_configured'),
    ):
        result = await flow.async_step_user({"code": "123-456"})
    assert result['type'] == 'create_entry'
    assert result['data']['account_id'] == '42'
    assert result['data']['access_token'] == 'new-access'
