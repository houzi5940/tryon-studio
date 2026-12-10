"""图床：aidge 入参要求公网 http(s) URL。

- 输入已是 http(s) URL → 原样透传
- 本地文件 → 上传到用户配置的阿里云 OSS，返回带签名的临时 URL（默认 2 小时有效）
"""
import mimetypes
import os
import time
import uuid

import oss2


class HostingError(Exception):
    pass


def resolve(image, cfg: dict) -> str:
    """image 可以是 http(s) URL 字符串，也可以是本地文件路径。返回可公网访问的 URL。"""
    if isinstance(image, str) and image.startswith(("http://", "https://")):
        return image
    path = getattr(image, "name", image)
    if not path or not os.path.exists(path):
        raise HostingError("图片不存在，请重新上传")
    bucket, endpoint = _oss_target(cfg)
    if not (bucket and endpoint and cfg["access_key_id"]):
        raise HostingError(
            "本地图片需要先上传到 OSS 才能调用试穿 API。"
            "请在「设置」里填写 OSS Bucket 名称与 Endpoint（Bucket 若为私有也可，会生成带签名的临时链接）。"
            "或者直接在图片地址栏填公网 URL。"
        )
    return _upload_to_oss(path, cfg)


def _oss_target(cfg: dict):
    """兼容两种填法：Bucket 名，或粘贴了 Bucket 的完整域名/URL。"""
    bucket, endpoint = (cfg.get("oss_bucket") or "").strip(), (cfg.get("oss_endpoint") or "").strip()
    if "." in bucket:  # Bucket 名不允许含点，含点说明粘贴了域名或 URL
        host = bucket.split("//")[-1].split("/")[0]
        name, _, endpoint_from_host = host.partition(".")
        bucket = name
        if endpoint_from_host:
            endpoint = endpoint_from_host
    if "." not in endpoint:
        endpoint = ""
    return bucket, endpoint


def _upload_to_oss(path: str, cfg: dict) -> str:
    bucket_name, endpoint = _oss_target(cfg)
    auth = oss2.Auth(cfg["access_key_id"], cfg["access_key_secret"])
    bucket = oss2.Bucket(auth, endpoint, bucket_name)
    ext = os.path.splitext(path)[1].lower() or mimetypes.guess_extension(
        mimetypes.guess_type(path)[0] or ""
    ) or ".png"
    key = "tryon/{}/{}{}".format(time.strftime("%Y%m%d"), uuid.uuid4().hex, ext)
    bucket.put_object_from_file(key, path)
    return bucket.sign_url("GET", key, 7200)
