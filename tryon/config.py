"""配置读写：config.json 存于项目根目录（gitignore），权限 0600。"""
import json
import os
import threading

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(_PROJECT_ROOT, "config.json")
_LOCK = threading.Lock()

_DEFAULTS = {
    "access_key_id": "",
    "access_key_secret": "",
    "aidge_endpoint": "aidge.cn-beijing.aliyuncs.com",
    "oss_bucket": "",
    "oss_endpoint": "oss-cn-beijing.aliyuncs.com",
    "dashscope_api_key": "",
    "dashscope_base_url": "https://dashscope.aliyuncs.com",
    "edit_model": "qwen-image-2.0-pro",
    "resolution": "1K",
    "mode": "lite",
    "ratio": "",
}
_SECRET_KEYS = {"access_key_id", "access_key_secret", "dashscope_api_key"}


def load() -> dict:
    cfg = dict(_DEFAULTS)
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            stored = json.load(f)
        for k in _DEFAULTS:
            if stored.get(k, "") != "":
                cfg[k] = stored[k]
    return cfg


def save(update: dict) -> dict:
    cfg = load()
    for k, v in update.items():
        if k not in _DEFAULTS:
            continue
        # 含掩码圆点（占位符）或为空时不要覆盖真实值
        if k in _SECRET_KEYS and (v is None or "•" in v):
            continue
        cfg[k] = (v or "").strip()
    with _LOCK:
        fd = os.open(CONFIG_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    return load()


def masked(cfg: dict) -> dict:
    return {k: (_mask(v) if k in _SECRET_KEYS and v else v) for k, v in cfg.items()}


def missing(cfg: dict) -> list:
    need = []
    if not cfg["access_key_id"] or not cfg["access_key_secret"]:
        need.append("阿里云 AccessKey（试穿必需）")
    if not cfg["dashscope_api_key"]:
        need.append("百炼 DASHSCOPE_API_KEY（自然语言编辑必需）")
    return need


def _mask(v: str) -> str:
    if len(v) <= 6:
        return "•" * len(v)
    return v[:4] + "•" * (len(v) - 8) + v[-4:]
