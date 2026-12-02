"""实际 HTTP 请求应带插件类型和清单版本，并保留鉴权。"""
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from custom_components.yomismart import api


@pytest.mark.asyncio
async def test_headers_on_exchange_refresh_query_command_and_unlink():
    version = json.loads((Path(api.__file__).parent / 'manifest.json').read_text())['version']
    seen = []

    async def handler(request):
        assert request.headers['X-Yomi-Client'] == 'homeassistant'
        assert request.headers['X-Yomi-Client-Version'] == version
        seen.append(request.path)
        if request.path.endswith('/token'):
            return web.json_response({'access_token': 'new', 'refresh_token': 'refresh', 'expires_in': 3600, 'account_id': '42'})
        assert request.headers['Authorization'] == 'Bearer new'
        return web.json_response({'code': 200, 'data': []})

    app = web.Application()
    app.router.add_route('*', '/{path:.*}', handler)
    async with TestServer(app) as server, ClientSession() as session:
        with patch.object(api, 'API_BASE_URL', str(server.make_url('')).rstrip('/')):
            await api.YomiSmartAPI.exchange_auth_code(session, '123-456')
            client = api.YomiSmartAPI(session, 'old', 'refresh')
            await client.refresh_access_token()
            await client.devices()
            await client._request('POST', '/app/devices/SN/commands', json={})
            await client.unlink()
        assert 'X-Yomi-Client' not in session.headers
    assert len(seen) == 5
