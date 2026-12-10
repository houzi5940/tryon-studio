"""虚拟试穿工作台（Gradio 前端）。

运行: .venv/bin/python app.py  →  http://127.0.0.1:7860
"""
import os
import time
import uuid

# macOS 系统代理会劫持 Gradio 启动自检（localhost 503），必须在导入 gradio 前排除
os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1,::1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1,::1")

import gradio as gr
import requests

from tryon import config, hosts
from tryon.adapters import aidge_aitryon, bailian_edit

# 品类表：值必须与 aidge ClothType 枚举完全一致（含 braceles 的原始拼写）
CATEGORIES = [
    ("tops", "上装"),
    ("outwear", "外套"),
    ("bottoms", "下装"),
    ("dresses", "连衣裙"),
    ("tops_and_bottoms", "连体衣"),
    ("socks", "袜子"),
    ("shoes", "鞋子"),
    ("hats", "帽子"),
    ("earrings", "耳饰"),
    ("necklaces", "项链"),
    ("braceles", "手链"),
    ("scarves", "围巾"),
    ("bags", "包包"),
    ("glasses", "眼镜"),
]
RATIOS = [("默认跟随原图", ""), ("1:1", "1:1"), ("2:3", "2:3"), ("3:4", "3:4"), ("9:16", "9:16")]
SET_FIELDS = ["access_key_id", "access_key_secret", "oss_bucket", "oss_endpoint",
              "dashscope_api_key", "edit_model"]
_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(_DATA_DIR, exist_ok=True)


def _download(url: str) -> str:
    """结果图 URL 有效期 24 小时，立即落盘保存。"""
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()
    path = os.path.join(
        _DATA_DIR, "{}_{}.png".format(time.strftime("%Y%m%d_%H%M%S"), uuid.uuid4().hex[:6])
    )
    with open(path, "wb") as f:
        f.write(resp.content)
    return path


def _result_of(slider_value):
    """对比滑块的值是 (原图, 结果图) 元组；编辑只吃结果图。"""
    if isinstance(slider_value, (tuple, list)) and slider_value:
        return slider_value[-1]
    return slider_value


def run_tryon(person_image, person_url_text, *args):
    garment_images, resolution, ratio, mode = args[:len(CATEGORIES)], *args[len(CATEGORIES):]
    cfg = config.load()
    cfg.update({"resolution": resolution, "ratio": ratio, "mode": mode})
    if not person_image and not (person_url_text or "").strip():
        raise gr.Error("请先上传角色正面照（或填写公网图片 URL）")
    person_ref = (person_url_text or "").strip() or person_image
    garments = [(code, img) for (code, _), img in zip(CATEGORIES, garment_images) if img]
    if not garments:
        raise gr.Error("侧边栏至少上传一件服饰/配饰")

    try:
        person_url = hosts.resolve(person_ref, cfg)
        garment_urls, cloth_types = [], []
        for code, img in garments:
            garment_urls.append(hosts.resolve(img, cfg))
            cloth_types.append(code)
        result = aidge_aitryon.try_on(person_url, garment_urls, cloth_types, cfg)
        result_path = _download(result["image_url"])
    except (hosts.HostingError, aidge_aitryon.TryOnError, requests.RequestException) as exc:
        raise gr.Error(str(exc))

    person_path = getattr(person_image, "name", None) or person_image
    if isinstance(person_path, str) and person_path.startswith("http"):
        person_path = _download(person_path)
    status = "✅ 试穿完成 · 处理 {} 张 · {}×{}\nRequestID: {}".format(
        result["count"] or "?", result["width"], result["height"], result["request_id"]
    )
    return (person_path, result_path), status


def run_edit(current_result, instruction):
    cfg = config.load()
    image = _result_of(current_result)
    if not image:
        raise gr.Error("还没有结果图，请先完成一次试穿")
    try:
        result = bailian_edit.edit(image, instruction, cfg)
        new_path = _download(result["image_url"])
    except (bailian_edit.EditError, requests.RequestException) as exc:
        raise gr.Error(str(exc))
    status = "✅ 编辑完成（{}×{}）\nRequestID: {}".format(
        result["width"], result["height"], result["request_id"]
    )
    return new_path, status


def save_settings(access_key_id, access_key_secret, oss_bucket, oss_endpoint,
                  dashscope_api_key, edit_model):
    cfg = config.save(dict(zip(SET_FIELDS, [
        access_key_id, access_key_secret, oss_bucket, oss_endpoint,
        dashscope_api_key, edit_model,
    ])))
    missing = config.missing(cfg)
    tip = "还有待填: " + "、".join(missing) if missing else "✅ 必填项齐全，可以开始试穿"
    masked = config.masked(cfg)
    return masked["access_key_id"], masked["access_key_secret"], masked["dashscope_api_key"], tip


def _load_settings():
    """密钥框不回显（留空=保持不变），避免掩码被再次保存覆盖真实值。"""
    cfg = config.load()
    missing = config.missing(cfg)
    tip = "✅ 已保存的密钥有效" if not missing else "还有待填: " + "、".join(missing)
    return "", "", "", tip


def _load_tutorial() -> str:
    doc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "aliyun-setup.md")
    with open(doc, "r", encoding="utf-8") as f:
        return f.read()


def build_ui():
    with gr.Blocks(title="虚拟试穿工作台") as demo:
        gr.Markdown("# 🪞 虚拟试穿工作台")
        with gr.Tabs():
            with gr.Tab("试穿"):
                with gr.Row():
                    with gr.Column(scale=3):
                        with gr.Row():
                            person_image = gr.Image(label="角色正面照", type="filepath", height=420)
                        person_url_text = gr.Textbox(
                            label="角色照公网 URL（可选，与上传二选一）",
                            placeholder="https://...",
                        )
                        compare = gr.ImageSlider(label="前后对比", type="filepath")
                        run_btn = gr.Button("开始试穿", variant="primary", scale=1)
                        status = gr.Textbox(label="状态", lines=2)
                    with gr.Column(scale=1):
                        gr.Markdown("### 👕 衣柜（分品类上传）")
                        garment_images = []
                        for code, label in CATEGORIES:
                            with gr.Accordion(label, open=False):
                                img = gr.Image(label=label + "商品图", type="filepath", height=180)
                            garment_images.append(img)
                with gr.Row():
                    resolution = gr.Radio(["1K"], value="1K", label="分辨率")
                    ratio = gr.Dropdown(RATIOS, value="", label="输出比例")
                    mode = gr.Radio(["lite"], value="lite", label="模式（当前仅 lite）")
            with gr.Tab("自然语言编辑"):
                gr.Markdown("对当前结果图一句话改图：换背景、改版型、加配饰等。")
                edit_instruction = gr.Textbox(
                    label="编辑指令", placeholder="例如：把背景换成海边黄昏，或把袖子卷起来"
                )
                edit_btn = gr.Button("应用编辑", variant="primary")
                edit_status = gr.Textbox(label="状态", lines=2)
            with gr.Tab("设置"):
                gr.Markdown(
                    "密钥保存在项目根目录 `config.json`（权限 0600，已在 .gitignore）。"
                    "掩码框不填则保留原值。本地图片走 OSS 图床（带签名临时链接），"
                    "Bucket 为私有也可。"
                )
                ak = gr.Textbox(label="阿里云 AccessKeyId（试穿 + OSS）")
                sk = gr.Textbox(label="阿里云 AccessKeySecret", type="password")
                oss_bucket = gr.Textbox(label="OSS Bucket 名称（本地上传图床）")
                oss_endpoint = gr.Textbox(
                    label="OSS Endpoint", value="oss-cn-beijing.aliyuncs.com"
                )
                dash_key = gr.Textbox(label="百炼 DASHSCOPE_API_KEY（编辑）", type="password")
                edit_model = gr.Textbox(label="编辑模型", value="qwen-image-2.0-pro")
                save_btn = gr.Button("保存设置", variant="primary")
                settings_state = gr.Markdown()
                with gr.Accordion("📖 密钥申请教程（AccessKey / OSS / 百炼 Key，约 15 分钟）", open=False):
                    gr.Markdown(_load_tutorial())
        run_btn.click(
            run_tryon,
            inputs=[person_image, person_url_text, *garment_images,
                    resolution, ratio, mode],
            outputs=[compare, status],
        )
        edit_btn.click(
            run_edit, inputs=[compare, edit_instruction], outputs=[compare, edit_status]
        )
        save_btn.click(
            save_settings,
            inputs=[ak, sk, oss_bucket, oss_endpoint, dash_key, edit_model],
            outputs=[ak, sk, dash_key, settings_state],
        )
        demo.load(_load_settings, outputs=[ak, sk, dash_key, settings_state])
    return demo


if __name__ == "__main__":
    app = build_ui()
    app.queue()
    app.launch(server_name="0.0.0.0", server_port=7860, show_error=True)
