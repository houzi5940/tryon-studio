# 阿里云密钥与 OSS 开通教程

给 tryon-studio 准备三样东西：**阿里云 AccessKey**（试穿 + OSS 图床共用）、**OSS Bucket**（本地图片中转）、**百炼 API Key**（一句话编辑）。全程约 15 分钟。

## 0. 前置：注册与实名

没有阿里云账号先到 [aliyun.com](https://www.aliyun.com) 注册并完成**个人实名认证**（试穿和 OSS 都是按量付费，无需预充值，免费额度够先跑通）。

## 1. 开通电商经营助手（试穿 API 的归属服务）

1. 打开 [ecoa.console.aliyun.com](https://ecoa.console.aliyun.com)（电商经营助手 Aidge 控制台）。
2. 首次进入按提示**开通服务**（免费开通，开通即发放虚拟试穿免费额度 30 张，90 天有效）。
3. 不需要在控制台里试穿，我们只用它的 API。

## 2. 创建 RAM 子账号 + AccessKey（不要用主账号密钥）

1. 打开 [ram.console.aliyun.com](https://ram.console.aliyun.com) → 左侧「身份管理 → 用户」→ **创建用户**。
   - 登录名随意（如 `tryon-studio`），显示名同。
   - 访问模式勾选 **「OpenAPI 调用访问」**（只生成 AccessKey，不用控制台登录）。
2. 创建成功页会显示 **AccessKeyId** 和 **AccessKeySecret**，**Secret 只显示这一次**，立即复制保存（丢了只能新建）。
3. 用户列表里点该用户 → 「权限管理」→ **新增授权**，勾选两条系统策略：
   - `AliyunAidgeFullAccess`（电商经营助手，试穿调用权限）
   - `AliyunOSSFullAccess`（OSS 图床上传权限；介意全量可自建只含 `oss:PutObject`/`oss:GetObject` 的自定义策略）

## 3. 创建 OSS Bucket（本地图片的公网中转）

> 💡 先去 [free.aliyun.com](https://free.aliyun.com/) 领 **OSS 新用户免费试用包**（条件：尚未开通 OSS）：标准存储 20GB / 3 个月 + 外网流出 2GB / 3 个月 + 请求 20 万次 / 3 个月。领完再回来开通、建 Bucket。

1. 打开 [oss.console.aliyun.com](https://oss.console.aliyun.com) → Bucket 列表 → **创建 Bucket**。
2. 关键选项：
   - **名称**：全局唯一，随意（如 `houzi-tryon`），这就是「设置」页要填的 Bucket 名称。
   - **地域**：选 **华北2（北京）**，与试穿接口同区，延迟最低。
   - **存储类型**：标准存储。
   - **读写权限**：**私有** 即可——应用上传后会生成带签名的临时链接，Bucket 不需要公开。
   - 其余（版本控制、加密等）保持默认。
3. Bucket 详情页能看到 **Endpoint**（外网访问域名，形如 `oss-cn-beijing.aliyuncs.com`），填到「设置」页。

上传的图都放在 bucket 的 `tryon/` 前缀下，想清理在 OSS 控制台按前缀删除即可，存储费可忽略不计。

## 4. 获取百炼 API Key（一句话编辑用）

1. 打开 [百炼控制台](https://bailian.console.aliyun.com) → 右上角头像 → **API-KEY 管理** → **创建 API-KEY**。
2. 复制 `sk-` 开头的 Key，填到「设置」页的 DASHSCOPE_API_KEY。

## 5. 填入应用

浏览器打开 tryon-studio →「设置」标签页，填五项后**保存**：

| 设置项 | 填什么 |
|---|---|
| 阿里云 AccessKeyId | 第 2 步的 ID（`LTAI` 开头） |
| 阿里云 AccessKeySecret | 第 2 步的 Secret |
| OSS Bucket 名称 | 第 3 步的 Bucket 名 |
| OSS Endpoint | 第 3 步的 Endpoint |
| 百炼 DASHSCOPE_API_KEY | 第 4 步的 `sk-` Key |

## 6. 费用参考（个人用量）

| 项目 | 计价 | 免费额度 |
|---|---|---|
| AiTryOn 试穿 | ¥0.4/张（1K） | 30 张（开通发放，90 天） |
| 百炼图像编辑 | 按张计费，见[百炼计费页](https://help.aliyun.com/zh/model-studio/billing) | 各模型有新用户额度 |
| OSS 存储/流量 | 分厘级 | **新用户试用包**（见下方说明） |

> **OSS 新用户免费试用**（官方条款，2026-10 更新）：已实名认证且**尚未开通 OSS** 的用户，可在[阿里云免费套餐](https://free.aliyun.com/)领取——标准存储 20GB / 3 个月、外网流出流量 2GB / 3 个月、请求 20 万次 / 3 个月，全部地域适用。本应用上传走 OSS 入站（免费），试穿接口读取的是流出流量（2GB 足够几千次调用）。注意顺序：**先领试用包，再开通 OSS / 创建 Bucket**；一旦先开通就领不到了。

## 常见报错对照

| 报错关键词 | 原因 |
|---|---|
| `InvalidAccessKeyId` | AccessKeyId 填错或已删除 |
| `SignatureDoesNotMatch` | AccessKeySecret 填错（注意首尾空格） |
| `Forbidden.RAM` / 无权限 | 第 2 步授权漏了 `AliyunAidgeFullAccess` |
| `InvalidBucketName` / OSS 404 | Bucket 名或 Endpoint 填错、区域不一致 |
| 试穿接口 403 且带 `CallWithBearerToken` 字样 | 服务未开通（回第 1 步） |
