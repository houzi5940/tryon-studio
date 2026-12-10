"""阿里云电商经营助手 AiTryOn 适配器（核心试穿）。

文档: https://help.aliyun.com/zh/aidge/api-aidge-2026-04-28-aitryon
endpoint: aidge.cn-beijing.aliyuncs.com（RPC 风格，AK 鉴权，限流 1 QPS）
同步接口仅支持 1K 分辨率；Mode 目前仅支持 lite。
"""
from alibabacloud_aidge20260428 import models as aidge_models
from alibabacloud_aidge20260428.client import Client as AidgeClient
from alibabacloud_tea_openapi import models as open_api_models


class TryOnError(Exception):
    pass


def try_on(person_url: str, garment_urls: list, cloth_types: list, cfg: dict) -> dict:
    """调用 AiTryOn，返回 {"image_url", "width", "height", "count", "request_id"}。"""
    if not person_url:
        raise TryOnError("请先上传角色正面照")
    if not garment_urls:
        raise TryOnError("侧边栏至少上传一件服饰/配饰")
    if len(garment_urls) > 6:
        raise TryOnError("单次搭配最多 6 件服饰及配饰")
    if len(garment_urls) > 2:
        raise TryOnError("标准版单次调用最多 2 张商品图（每张图内可含多件商品），请合并商品图或减少件数")

    client = _client(cfg)
    req = aidge_models.AiTryOnRequest(
        model_image_url=person_url,
        cloth_image_url=",".join(garment_urls),
        cloth_type=",".join(cloth_types) if cloth_types else None,
        resolution=cfg.get("resolution") or "1K",
        tryon_type="multitryon" if len(garment_urls) > 1 else "singletryon",
        mode=cfg.get("mode") or "lite",
        ratio=cfg.get("ratio") or None,
    )
    try:
        resp = client.ai_try_on(req)
    except Exception as exc:  # SDK 网络层异常原样透出
        raise TryOnError("调用 AiTryOn 失败：{}".format(exc)) from exc

    body = resp.body
    if not (body and body.success):
        msg = getattr(body, "message", "") or "未知错误"
        code = getattr(body, "code", "") or ""
        raise TryOnError("AiTryOn 返回失败 [{}] {}".format(code, msg))

    data = body.data
    return {
        "image_url": data.image_url,
        "width": getattr(data, "image_width", ""),
        "height": getattr(data, "image_height", ""),
        "count": (data.usage_map.processed_image_count if data.usage_map else None),
        "request_id": body.request_id,
    }


def _client(cfg: dict) -> AidgeClient:
    if not (cfg.get("access_key_id") and cfg.get("access_key_secret")):
        raise TryOnError("请在「设置」中填写阿里云 AccessKeyId / AccessKeySecret")
    config = open_api_models.Config(
        access_key_id=cfg["access_key_id"],
        access_key_secret=cfg["access_key_secret"],
        endpoint=cfg.get("aidge_endpoint") or "aidge.cn-beijing.aliyuncs.com",
        connect_timeout=15000,
        read_timeout=180000,  # 同步生图耗时可达数分钟，SDK 默认 10s 会超时
    )
    return AidgeClient(config)
