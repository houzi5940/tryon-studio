# 虚拟试穿工作台（tryon-studio）

个人虚拟试穿 Web 应用：左侧角色照、右侧分品类衣柜、生成后前后对比滑块，另配一句话编辑（改版型/换背景）。

架构：Gradio 前端 + 可插拔适配器。

| 能力 | 适配器 | 云服务 | 需要的密钥 |
|---|---|---|---|
| 核心试穿（14 品类、多件） | `aidge_aitryon` | 阿里云电商经营助手 AiTryOn（¥0.4/张 1K，免费额度 30 张） | 阿里云 AccessKeyId/Secret |
| 本地上传图床 | `hosts` | 阿里云 OSS（生成带签名临时链接） | 同上 + OSS Bucket/Endpoint |
| 自然语言编辑 / 换背景 | `bailian_edit` | 百炼 `qwen-image-2.0-pro` | DASHSCOPE_API_KEY |

换核心试穿模型时，在 `tryon/adapters/` 新增适配器并在 `TRY_ON_PROVIDERS` 登记，前端不动。

## 运行（Mac）

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
# 浏览器打开 http://127.0.0.1:7860 →「设置」填入密钥 → 保存
```

## 部署（NAS Docker）

```bash
docker compose up -d --build   # 端口 7861 → 7860
```

## 已知约束（AiTryOn API）

- 入参图片必须是公网 http(s) URL（本地图经 OSS 中转；也可直接填 URL）
- 同步接口仅 1K 分辨率；模式当前仅 `lite`；限流 1 QPS
- 标准版单次最多 2 张商品图，单次搭配最多 6 件服饰配饰
- 结果图链接 24 小时过期，应用会自动下载到 `data/` 保存

## 密钥位置

`config.json`（项目根目录，0600，gitignore），或在界面「设置」页填写。
**没有阿里云 AccessKey / OSS Bucket / 百炼 Key？** 看申请教程：[docs/aliyun-setup.md](docs/aliyun-setup.md)（约 15 分钟，含免费额度与常见报错对照）。
