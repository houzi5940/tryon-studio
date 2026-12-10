"""百炼图像编辑适配器（自然语言编辑 / 背景替换共用）。

文档: https://help.aliyun.com/zh/model-studio/qwen-image-edit-api
POST {base}/api/v1/services/aigc/multimodal-generation/generation
输入图支持公网 URL 或 base64 data URL，本地文件直接走 base64，无需图床。
"""
import base64
import os

import requests


class EditError(Exception):
    pass


def edit(image, instruction: str, cfg: dict) -> dict:
    """image 为本地路径或 http(s) URL；返回 {"image_url", "width", "height", "request_id"}。"""
    if not instruction or not instruction.strip():
        raise EditError("请输入编辑指令")
    api_key = cfg.get("dashscope_api_key")
    if not api_key:
        raise EditError("请在「设置」中填写百炼 DASHSCOPE_API_KEY")

    image_ref = _to_data_url(image) if _is_local(image) else image
    body = {
        "model": cfg.get("edit_model") or "qwen-image-2.0-pro",
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"image": image_ref},
                        {"text": instruction.strip()},
                    ],
                }
            ]
        },
        "parameters": {"n": 1, "watermark": False},
    }
    url = (cfg.get("dashscope_base_url") or "https://dashscope.aliyuncs.com").rstrip(
        "/"
    ) + "/api/v1/services/aigc/multimodal-generation/generation"
    resp = requests.post(
        url,
        json=body,
        headers={"Authorization": "Bearer " + api_key},
        timeout=300,
    )
    data = resp.json()
    if resp.status_code != 200 or "output" not in data:
        code = data.get("code", resp.status_code)
        msg = data.get("message", resp.text[:300])
        raise EditError("百炼编辑失败 [{}] {}".format(code, msg))

    choices = data["output"].get("choices") or []
    content = (choices[0].get("message", {}).get("content") or []) if choices else []
    image_url = content[0].get("image") if content else None
    if not image_url:
        raise EditError("百炼编辑未返回图像：{}".format(data.get("output", {})))
    usage = data.get("usage") or {}
    return {
        "image_url": image_url,
        "width": usage.get("width", ""),
        "height": usage.get("height", ""),
        "request_id": data.get("request_id", ""),
    }


def _is_local(image) -> bool:
    path = getattr(image, "name", image)
    return not (isinstance(path, str) and path.startswith(("http://", "https://")))


def _to_data_url(image) -> str:
    path = getattr(image, "name", image)
    if not path or not os.path.exists(path):
        raise EditError("当前没有可编辑的结果图，请先生成试穿")
    if os.path.getsize(path) > 10 * 1024 * 1024:
        raise EditError("图片超过 10MB，请压缩后再编辑")
    ext = (os.path.splitext(path)[1].lower().lstrip(".") or "png").replace("jpg", "jpeg")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return "data:image/{};base64,{}".format(ext, b64)
