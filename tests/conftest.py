"""仅加载被测模块，避免导入集成入口时初始化无关平台。"""
import sys
from pathlib import Path
from types import ModuleType

root = Path(__file__).resolve().parents[1]
for name, path in [('custom_components', root / 'custom_components'),
                   ('custom_components.yomismart', root / 'custom_components/yomismart')]:
    package = ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package

# 配置流程单元测试替身：只提供框架边界，不启动 Home Assistant 实例。
# 保留条目数据合并、重载调用与重复账号中止语义。
from unittest.mock import MagicMock

class ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        pass

    async def async_set_unique_id(self, unique_id):
        return None

    def _abort_if_unique_id_configured(self):
        raise RuntimeError('already_configured')

    def async_abort(self, *, reason):
        return {'type': 'abort', 'reason': reason}

    def async_create_entry(self, *, title, data):
        return {'type': 'create_entry', 'title': title, 'data': data}

    def async_show_form(self, **kwargs):
        return {'type': 'form', **kwargs}

    def _get_reauth_entry(self):
        raise NotImplementedError

    def async_update_reload_and_abort(self, entry, *, data_updates, reason='reauth_successful'):
        self.hass.config_entries.async_update_entry(entry=entry, data=entry.data | data_updates)
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason=reason)

for name in ['homeassistant', 'homeassistant.config_entries', 'homeassistant.const',
             'homeassistant.helpers', 'homeassistant.helpers.aiohttp_client']:
    sys.modules[name] = ModuleType(name)
sys.modules['homeassistant.config_entries'].ConfigFlow = ConfigFlow
sys.modules['homeassistant.config_entries'].ConfigFlowResult = dict
sys.modules['homeassistant.const'].CONF_ACCESS_TOKEN = 'access_token'
sys.modules['homeassistant.const'].CONF_CODE = 'code'
sys.modules['homeassistant.helpers.aiohttp_client'].async_get_clientsession = MagicMock()

# 设备注册表边界替身，用于名称同步测试。
sys.modules['homeassistant.helpers.device_registry'] = ModuleType('homeassistant.helpers.device_registry')
sys.modules['homeassistant.helpers.device_registry'].async_get = MagicMock()

for name in ['device_registry', 'entity_registry']:
    module = sys.modules.setdefault('homeassistant.helpers.' + name, ModuleType(name))
    module.async_get = MagicMock()
    module.async_entries_for_config_entry = MagicMock()
