"""插件请求标识，版本由随包清单提供。"""
import json
from pathlib import Path

_VERSION = json.loads(Path(__file__).with_name("manifest.json").read_text(encoding="utf-8"))["version"]


def client_headers() -> dict[str, str]:
    """返回独立字典，不修改 Home Assistant 共享会话。"""
    return {"X-Yomi-Client": "homeassistant", "X-Yomi-Client-Version": _VERSION}
