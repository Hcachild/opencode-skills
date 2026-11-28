---
name: xunlei-pan-download
description: Use when the user posts a pan.xunlei.com/s/... share link, asks to 下载/转存/拉取/搬运 迅雷网盘/迅雷云盘分享, or needs Xunlei Pan files downloaded without the desktop client. Handles terminal QR login, server-side transfer to the user's own drive, recursive folder download, resume, archive links and cleanup; also feeds fanqie-image-restore for *_encrypted.png.
---

# 迅雷网盘分享下载 (xunlei-pan-download)

用 `scripts/xunlei_pan.py` 把 `pan.xunlei.com/s/...` 分享转存到自己的迅雷网盘，再递归多线程下载到本地。**不需要电脑安装迅雷客户端**；手机迅雷 App 只在首次扫码登录时用一次。

## 快速开始

先登录（终端会打印 ASCII 二维码，无 PNG、无浏览器窗口）：

```powershell
python "$env:USERPROFILE\.config\opencode\skills\xunlei-pan-download\scripts\xunlei_pan_login.py"
```

```bash
python ~/.config/opencode/skills/xunlei-pan-download/scripts/xunlei_pan_login.py
```

用手机迅雷 App 扫码并确认；token 保存到 `~/.config/xunlei/config.json`，refresh_token 会自动续期。检查登录/配额：

```powershell
python "...\scripts\xunlei_pan.py" --check
```

先只列清单（匿名扫描，不转存、不下载）：

```powershell
python "...\scripts\xunlei_pan.py" "https://pan.xunlei.com/s/xxxx?pwd=abcd" --list
```

确认后下载（默认转存到网盘根目录，结束后自动清理临时转存）：

```powershell
python "...\scripts\xunlei_pan.py" "https://pan.xunlei.com/s/xxxx?pwd=abcd" --out "D:\xunlei" --workers 8
```

常用参数：

| 参数 | 作用 |
|------|------|
| `--out` | 本地父目录；实际文件在 `<out>/<分享根文件夹名>/...` |
| `--workers` | 图片并发数，默认 8；免费号单连接约 1 MB/s，靠并发提速 |
| `--list` | 只匿名扫描分享，打印文件数/大小/各顶层目录统计，不转存 |
| `--dry-run` | 转存并列出恢复后的文件，不下载；默认会清理临时目录 |
| `--images-only` | 只下载图片（png/jpg 等），zip/apk 跳过 |
| `--no-clean` | 保留网盘里的临时转存目录（默认成功后删除） |
| `--target-folder` | 转存到指定网盘文件夹 ID（默认根目录） |
| `--check` | 只检查 pan token 和网盘配额 |

## 关键行为

- **不依赖迅雷客户端**：登录走 `pan.xunlei.com` 网页扫码，API 走 `api-pan.xunlei.com`，下载走 `vod*.xunlei.com` CDN 直链。
- **登录 token 分两种**：`/v1/auth/device/code`（device-code）拿到的是 `aud=XW5...` 登录 token，pan API 会报 `client_id not match`；本 skill 的 `xunlei_pan_login.py` 拿的是 pan 网页 `credentials_Xqp0k...`（`aud=Xqp0k...`），这才是 `/drive/v1/files` 能用的 token。
- **先清单后下载**：大分享先 `--list`，把文件数和总大小给用户确认；`--list` 完全匿名，不会动用户网盘。
- **转存可能只复制部分顶层文件夹**：实测一个 6 文件夹的分享首次只转存了 3 个；脚本会自动对比分享目录与转存目录，把缺失的顶层/子项补转存，最多 3 轮。
- **直链回退**：普通文件/图片用 `/files/{id}?usage=CONSUME`；zip/rar/7z 若没有直链，自动试 `PLAY`，仍无则临时重命名（加 3 位随机后缀）再取链。APK 若两轮都无直链会被标记 `no_link`，可用 `--no-clean` 保留网盘副本手动处理。
- **断点续传且幂等**：下载写 `.part`，中断后重跑同一命令会从断点续；已完成且大小一致的文件自动跳过。失败时保留网盘临时目录，修好后直接重跑。
- **输出结构**：`<out>/<分享根文件夹名>/...` 原样保留目录；同时写 `download.log` 和 `download_manifest.json`。
- **清理**：全部成功且未加 `--no-clean` 时，调用 `files:batchDelete` 删除本次转存的根目录；有失败则保留，避免丢文件。
- **速度**：免费账号单连接约 1 MB/s，8 并发约 1.2 MB/s（实测 1.27 GB / 242 文件）。遇到风控/报错多时把 `--workers` 降到 4。
- **番茄混淆图**：如果下载到 `*_encrypted.png`，下载完成后用 `fanqie-image-restore` skill 解混淆。

## Agent 使用流程

1. 从用户消息提取 `pan.xunlei.com/s/<id>` 和 `?pwd=`；带 `&path=/目录` 的链接也能用（脚本从根目录递归，`path` 仅作提示）。
2. 先跑 `--check`。失败（`未找到 pan token` / `aud=...` / 过期）就让用户在本机终端跑 `xunlei_pan_login.py` 扫码；不要尝试用账号密码或 device-code token 绕过。
3. 跑 `--list`，把「文件数 / 总大小 / 各顶层目录」给用户确认。
4. 问清保存目录（默认 `./xunlei-downloads`），以及是否只下图片/是否保留网盘副本；然后跑下载命令。
5. 汇总 `download.log` 的 `完成: ok=... skip=... fail=...`；有失败按路径重跑同一命令即可。`no_link` 的 APK/特殊文件单独向用户说明。
6. 若文件是 `*_encrypted.png`，调用 `fanqie-image-restore`。

## 登录与凭证

```powershell
python "...\scripts\xunlei_pan_login.py"            # 默认 180 秒等待
python "...\scripts\xunlei_pan_login.py" --timeout 300 --browser chromium
```

- 二维码 120 秒左右过期，脚本会自动刷新并在终端打印新码；终端字体/窗口尽量放大。
- token 默认存 `~/.config/xunlei/config.json`（0600），浏览器 state 存 `~/.config/xunlei/state.json`。
- `device_id` 必须是 **32 位纯 hex**（captcha 签名要求）；脚本会自动生成/修正。不要用浏览器里的 `wdi10...` 设备号。
- pan access token 约 12 小时；脚本用 refresh_token 自动续期。refresh 也失败时重跑登录即可。
- 手机 App 只用于首次扫码；之后下载不再需要手机或迅雷客户端。

## 故障排查

| 现象 | 处理 |
|------|------|
| `未找到 pan token` | 先跑 `xunlei_pan_login.py` |
| `当前 token 的 aud=XW5...` | 这是 device-code 登录 token，pan API 不认；重跑 pan 网页扫码 |
| `client_id not match` | 同上：token 不是 pan 客户端，或 captcha 的 client_id 与 token 不一致 |
| `invalid captcha_sign` | 官方轮换了 web 盐表；更新 `scripts/xunlei_pan.py` 里的 `PAN_SALTS/PAN_VERSION`，见 `references/api-notes.md` |
| `captcha_token is empty` / `captcha_invalid` | 检查 `device_id` 是否 32 位 hex；删掉 `~/.config/xunlei/config.json` 后重新登录最稳 |
| 转存后目录少了几个文件夹 | 脚本会自动补转存；若仍缺，重跑同一命令，或检查分享是否在更新 |
| zip/rar 没有直链 | 脚本会自动 `PLAY`/重命名；仍失败时用 `--no-clean` 保留网盘文件 |
| APK `no_link` | 有些安装包不给直链；保留网盘副本，手动用迅雷 App 下载，或跳过 |
| CDN 403 / 连接重置 | 匿名 `share/file_info` 链接对大文件会 403，必须走「登录 + 转存 + `/files/{id}`」；本 skill 已这样做 |
| 速度只有 ~1 MB/s | 免费账号限速，不是脚本问题；可适当加 `--workers`，但不要过高 |
| 下载中断 | 直接重跑原命令，`.part` 会续传 |

## 安全边界

- 仅用于用户自己的迅雷账号；不绕过会员/敏感资源/第三方权限，不提供匿名直链破解。
- token 只写本地配置文件，脚本不打印 access_token/refresh_token，不写日志。
- 转存会在用户网盘产生临时副本；默认下载完成后删除，`--no-clean` 可保留。
- 大分享/未知内容先 `--list` 并让用户确认，不要直接全量下载。

## 文件

```
scripts/xunlei_pan_login.py   # pan 网页扫码登录，终端 ASCII 二维码
scripts/xunlei_pan.py         # 分享解析 / 转存 / 递归 / 下载 / 清理
references/api-notes.md       # API、captcha 身份、转存怪癖、盐表更新方法
```

技术细节与实测记录见 `references/api-notes.md`（最后验证：2026-11-28，242 文件 / 1.27 GB，PNG+JPEG 下载成功，zip 需 PLAY/重命名）。
