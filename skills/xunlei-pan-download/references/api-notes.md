# 迅雷网盘 API 与实现备注

最后验证：2026-11-28（Windows 11 / Python 3.11 / Chrome 131）。
本文件只记录公开接口形态与实测结论，不含任何 token、账号、分享 ID。

## 1. 链接与接口

- 分享短链：`https://pan.xunlei.com/s/<share_id>?pwd=<提取码>`
- 分享深链：`?pwd=...&path=/目录/子目录`（`path` 只是提示，脚本从分享根递归）
- 分享 API：`https://api-pan.xunlei.com/drive/v1/...`
- 登录/验证码 API：`https://xluser-ssl.xunlei.com/...`
- 下载：`https://vod*.xunlei.com/download/?fid=...`（CDN 直链，约 6 小时有效）

| 用途 | 方法 | 路径 |
|------|------|------|
| 分享根（顺带返回 `pass_code_token`） | GET | `/drive/v1/share` |
| 分享目录分页 | GET | `/drive/v1/share/detail` |
| 转存（登录态） | POST | `/drive/v1/share/restore` |
| 转存任务查询 | GET | `/drive/v1/tasks/{task_id}` |
| 我的网盘列表 | GET | `/drive/v1/files?parent_id=&limit=100` |
| 文件详情/直链 | GET | `/drive/v1/files/{file_id}?space=&usage=CONSUME` |
| 播放/压缩包直链回退 | GET | `/drive/v1/files/{file_id}?space=&usage=PLAY` |
| 重命名（压缩包回退） | PATCH | `/drive/v1/files/{file_id}` |
| 批量删除 | POST | `/drive/v1/files:batchDelete` |
| 账号/配额 | GET | `/drive/v1/about` |

## 2. 两种登录 token（关键）

### 2.1 device-code 登录（不适用于 pan API）

`POST https://xluser-ssl.xunlei.com/v1/auth/device/code`
body：`{"scope":"","client_id":"XW5SkOhLDjnOZP7J"}`
返回 `device_code`、`user_code`、`verification_uri_complete`、`short_uri_complete`、`expires_in=120`、`interval=2`。

轮询：`POST https://xluser-ssl.xunlei.com/v1/auth/token`
body：`{"grant_type":"urn:ietf:params:oauth:grant-type:device_code","device_code":"...","client_id":"XW5SkOhLDjnOZP7J"}`
成功后 token 的 `aud=XW5SkOhLDjnOZP7J`。**pan API 不认这个 token**，`/drive/v1/files` 会报
`captcha_invalid / client_id not match`。

### 2.2 pan 网页登录（本 skill 使用）

1. 无头 Chrome 打开 `https://pan.xunlei.com/login/`，点二维码登录。
2. 登录 iframe 是 `https://i.xunlei.com/center/account/personal/auth/?...`，二维码是 160×160 的 data URL PNG。
3. 手机迅雷 App 扫码确认后，pan 页面把凭据写入 localStorage：
   - key：`credentials_Xqp0kJBXWhwaTpB6`
   - JSON 字段：`access_token`、`refresh_token`、`user_id`、`expires_at`、`expires_in`、`token_type`
   - JWT payload 的 `aud=Xqp0kJBXWhwaTpB6`、`scope=profile pan sso user`
4. 只接受 `aud=Xqp0kJBXWhwaTpB6` 的 token。登录 iframe 也会产生 `credentials_XW5...`，必须忽略。

### 2.3 refresh

`POST https://xluser-ssl.xunlei.com/v1/auth/token`
body：
```json
{
  "grant_type": "refresh_token",
  "refresh_token": "<pan refresh_token>",
  "client_id": "Xqp0kJBXWhwaTpB6",
  "client_version": "1.92.89",
  "device_id": "<32 位 hex>"
}
```
头：`x-client-id: Xqp0kJBXWhwaTpB6`、`x-device-id: <32 位 hex>`、Chrome UA、`Origin/Referer: https://pan.xunlei.com/`。
实测 200，返回新的 pan token（aud 仍为 `Xqp0k...`）。device-code 的 refresh token 用 pan client_id 换会 `invalid_grant`。

### 2.4 device_id 必须 32 位 hex

captcha 签名使用 `client_id + client_version + package_name + device_id + timestamp` 的 md5 链。
浏览器 localStorage 里的 `deviceid` 形如 `wdi10.xxxx...`，**不能**用于 captcha 签名，否则 `invalid captcha_sign`。
本 skill 登录时另存 32 位随机 hex 到 `config.json.device_id`，并记录 `browser_device_id` 仅作参考。

## 3. captcha

```
h = client_id + client_version + package_name + device_id + timestamp_ms
for salt in SALTS: h = md5(h + salt)
captcha_sign = "1." + h

POST https://xluser-ssl.xunlei.com/v1/shield/captcha/init
Content-Type: text/plain;charset=UTF-8
{
  "client_id": "...",
  "action": "get:/drive/v1/share",
  "device_id": "<32 hex>",
  "meta": {
    "username": "", "phone_number": "", "email": "",
    "package_name": "...", "client_version": "...",
    "captcha_sign": "1....", "timestamp": "<ms>",
    "user_id": "<真实 user_id，游客用 0>"
  },
  "redirect_uri": "xlaccsdk01://xunlei.com/callback?state=harbor"
}
→ { "captcha_token": "ck0....", "expires_in": 300 }
```

- token 有效期约 300 秒；本 skill 缓存 240 秒，按 `action` 分别缓存。
- `action` 语义是 `method:path`，例如 `get:/drive/v1/files`、`post:/drive/v1/share/restore`。
- 分享匿名扫描用 app 身份：`Xp6vsxz_7IYVw2BB / 8.31.0.9726 / com.xunlei.downloadprovider`。
- 登录后的 pan API 用 web 身份：`Xqp0kJBXWhwaTpB6 / 1.92.89 / pan.xunlei.com`。
- 两套身份不能混用 client_id 和盐表，否则 `invalid captcha_sign`。
- 官方约每 20 天轮换一次 web 盐表。失效表现：captcha init 400 `invalid captcha_sign`。
  更新方法：从当前 `pan.xunlei.com` 登录 JS / Gopeed 扩展 `gopeed-extension-xunlei` 的
  `captchaSign` 常量抄新的 `CLIENT_VERSION` + 14 条盐，替换 `scripts/xunlei_pan.py` 的
  `PAN_SALTS/PAN_VERSION`。app 身份的 10 条盐相对稳定，也可能轮换。

## 4. 转存流程（实测）

1. 分享根：`GET /share?share_id=...&pass_code=...&limit=50...`
   → `files[]`（根项，可能是 1 个文件夹）、`pass_code_token`、`user_info.user_id`
2. 直接 `POST /share/restore`：
```json
{
  "parent_id": "",
  "share_id": "<share_id>",
  "pass_code_token": "<pass_code_token>",
  "ancestor_ids": [],
  "file_ids": ["<分享根项 id>"],
  "specify_parent_id": true
}
```
   - 实测**不需要**先 `POST /settings {restore_path}`；直接 restore 成功。
   - 返回 `restore_status: RESTORE_START` + `restore_task_id`；轮询 `/tasks/{id}`。
   - 任务 `params.trace_file_ids` 是 JSON 字符串：`{"分享 file id":"我盘 file id"}`。
   - 任务 `phase=PHASE_TYPE_COMPLETE`、`message=完成` 后再列目录。
3. **部分转存怪癖**：一个根文件夹包含 6 个子文件夹时，首次 restore 只复制了 3 个
   （原神/绝区零/崩铁），缺 鸣潮/混淆图/终末地。补转存缺失项即可：
```json
{"parent_id": "<我盘里的转存根目录 id>", "share_id": "...",
 "pass_code_token": "...", "ancestor_ids": [],
 "file_ids": ["<缺失的分享子项 id>", "..."], "specify_parent_id": true}
```
   - 补转存会返回新的 `trace_file_ids`；子项落在同一个转存根目录下。
   - 脚本对比「分享目录子项名称」和「我盘子项名称」，缺失就补，最多 3 轮。
4. 递归列我盘：`GET /files?parent_id=<id>&limit=100&space=`，用 `next_page_token` 翻页。
5. 直链：`GET /files/{id}?space=&usage=CONSUME`
   - 优先 `links["application/octet-stream"].url`，其次 `web_content_link`，再 `medias[].link.url`。
   - CDN 直链不需要 Authorization/Referer/UA；URL 自带签名，约 6 小时过期。
   - 匿名 `share/file_info` 的链接对部分大图/普通文件会 403 或直接断连；必须走登录转存后的
     `/files/{id}` 链接。
6. 压缩包：`usage=CONSUME` 可能没有 `web_content_link`/`links`；先试 `usage=PLAY`，
   仍无则 `PATCH /files/{id}` body `{"name":"<原名>.<3位随机>","space":""}`，再取链。
   重命名只作用于网盘里的临时转存副本，本地文件名保持原名。
7. 清理：`POST /files:batchDelete` body `{"ids":["<转存根 id>"],"space":""}`。
   删除根文件夹会连带删除子项；失败时保留，便于重跑。

## 5. 实测数字

- 分享：6 个顶层文件夹，67 个目录，242 个文件，1.27 GB。
- 类型：161 PNG + 64 JPEG + 16 ZIP + 1 APK。
- 图片直链下载：HTTP 200，PNG 头 `89504e470d0a1a0a`，大小与元数据一致。
- 免费账号速度约 1.0–1.2 MB/s；8 并发按文件下载。
- 首次 restore 只得到 3/6 顶层文件夹；补转存后 6/6 齐全。
- 失败/中断：`.part` 续传；重跑同一命令即可。

## 6. 安全

- 不记录/不打印 access_token、refresh_token、captcha_token。
- 配置写 `~/.config/xunlei/config.json`，权限 0600（Windows 上 chmod 可能无效）。
- 不绕过会员/敏感资源/第三方权限；只操作当前登录账号自己的网盘。
- 转存会在用户网盘产生临时副本，默认成功后删除；`--no-clean` 可保留。
