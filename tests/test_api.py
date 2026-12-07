"""令牌接口业务错误和正常响应回归测试。"""
from unittest.mock import patch
import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from custom_components.yomismart import api

TOKEN = {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600, "account_id": "42"}

@pytest.mark.asyncio
@pytest.mark.parametrize("operation,code,error", [
    ("refresh", 400, api.YomiSmartAuthError),
    ("refresh", 401, api.YomiSmartAuthError),
    ("exchange", 400, api.YomiSmartInvalidCode),
    ("exchange", 401, api.YomiSmartInvalidCode),
    ("exchange", 404, api.YomiSmartInvalidCode),
    ("refresh", 503, api.YomiSmartApiError),
    ("exchange", 500, api.YomiSmartApiError),
])
async def test_business_error_inside_http_success(operation, code, error):
    async def token_handler(request):
        return web.json_response({"code": code, "data": None, "message": "invalid_grant"})
    app = web.Application()
    app.router.add_post('/auth/home-assistant/token', token_handler)
    async with TestServer(app) as server, ClientSession() as session:
        client = api.YomiSmartAPI(session, "old-access", "old-refresh")
        with patch.object(api, "API_BASE_URL", str(server.make_url('')).rstrip('/')):
            with pytest.raises(error) as caught:
                if operation == "refresh":
                    await client.refresh_access_token()
                else:
                    await client.exchange_auth_code(session, '123-456')
        assert type(caught.value) is error
        assert client.access_token == "old-access"
        assert client.refresh_token == "old-refresh"


@pytest.mark.parametrize('payload', [TOKEN, {"code": 200, "data": TOKEN}, {
    "data": {"accessToken": "new-access", "refreshToken": "new-refresh", "expiresIn": 3600, "accountId": "42"}
}])
def test_successful_token_formats(payload):
    assert api.YomiSmartAPI._normalize_token_response(payload) == TOKEN


@pytest.mark.asyncio
async def test_refresh_success_updates_credentials_and_callback():
    async def token_handler(request):
        assert await request.json() == {'grantType': 'refresh_token', 'refreshToken': 'old-refresh'}
        return web.json_response({'code': 200, 'data': TOKEN})
    app = web.Application()
    app.router.add_post('/auth/home-assistant/token', token_handler)
    saved = []
    async with TestServer(app) as server, ClientSession() as session:
        client = api.YomiSmartAPI(session, 'old-access', 'old-refresh', saved.append)
        with patch.object(api, 'API_BASE_URL', str(server.make_url('')).rstrip('/')):
            await client.refresh_access_token()
    assert client.access_token == 'new-access'
    assert client.refresh_token == 'new-refresh'
    assert saved == [TOKEN]
