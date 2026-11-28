#!/usr/bin/env python3
r"""
迅雷网盘分享链接下载器（转存 + 递归 + 多线程 + 断点续传）。

特点:
  - 不依赖迅雷客户端；登录只用于拿到 pan token（见 xunlei_pan_login.py）
  - 先匿名扫描分享，可 --list 只出清单，不转存
  - 转存到自己的迅雷网盘，递归读取转存后的真实目录
  - 自动补齐服务端只转存了一部分顶层文件夹的情况
  - 图片多线程下载；zip/rar/7z 在 CONSUME 无直链时回退 PLAY/重命名
  - 完成后默认删除网盘里的临时转存目录

用法:
  python xunlei_pan.py "<https://pan.xunlei.com/s/xxx?pwd=abcd>" --list
  python xunlei_pan.py "<https://pan.xunlei.com/s/xxx?pwd=abcd>" --out D:\xunlei
  python xunlei_pan.py --check

依赖: pip install requests
登录: 先运行 xunlei_pan_login.py
"""

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

PAN_CLIENT_ID = "Xqp0kJBXWhwaTpB6"
PAN_VERSION = "1.92.89"
PAN_PACKAGE = "pan.xunlei.com"
PAN_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
# 2026-11-28 实测有效；官方约每 20 天轮换一次。失效时从当前 pan 登录 JS /
# Gopeed 扩展更新这组常量，见 references/api-notes.md。
PAN_SALTS = [
    "q1FLg", "OECaw0higFYs7qCdOWvMEe",
    "1UQvF/CWht+RATnmBnyakvJFHL1jaAb8MRYvdVHQLZ",
    "OV+xWBsbnAehPNmDEUnjcVT", "bbuvyCYHdJwBOtJ8Cdeg",
    "9ROgxnyRfQInpATpkchBTZW", "vXA2EpRk8", "oEd", "QCBQwX/",
    "P5NlYzyVtGjJUI/dIzi+SOL+mf0Wl17", "7GRbxu7OmpasI841c66J",
    "PEVQN9w+A4wRbGoX", "CJ3yz0fu1kqhPDOyL438W", "tD75Q",
]

APP_CLIENT_ID = "Xp6vsxz_7IYVw2BB"
APP_VERSION = "8.31.0.9726"
APP_PACKAGE = "com.xunlei.downloadprovider"
APP_UA = (
    "ANDROID-com.xunlei.downloadprovider/8.31.0.9726 netWorkType/5G appid/40 "
    "deviceName/Xiaomi_M2004j7ac deviceModel/M2004J7AC OSVersion/12 protocolVersion/301 "
    "platformVersion/10 sdkVersion/512000 Oauth2Client/0.9 "
    "(Linux 4_14_186-perf-gddfs8vbb238b) (JAVA 0)"
)
APP_SALTS = [
    "9uJNVj/wLmdwKrJaVj/omlQ",
    "Oz64Lp0GigmChHMf/6TNfxx7O9PyopcczMsnf",
    "Eb+L7Ce+Ej48u", "jKY0",
    "ASr0zCl6v8W4aidjPK5KHd1Lq3t+vBFf41dqv5+fnOd",
    "wQlozdg6r1qxh0eRmt3QgNXOvSZO6q/GXK",
    "gmirk+ciAvIgA/cxUUCema47jr/YToixTT+Q6O",
    "5IiCoM9B1/788ntB",
    "P07JH0h6qoM6TSUAK2aL9T5s2QBVeY9JWvalf", "+oK0AN",
]

DEFAULT_CONFIG = os.path.expanduser("~/.config/xunlei/config.json")
SHARE_URL_RE = re.compile(
    r"^https?://(?:[a-z0-9-]+\.)*pan\.xunlei\.com/s/([A-Za-z0-9_-]+)", re.I
)
ARCHIVE_EXTS = (".zip", ".rar", ".7z", ".001", ".tar", ".gz", ".bz2", ".xz")


def md5(text):
    return hashlib.md5(text.encode()).hexdigest()


def b64url_decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def jwt_payload(token):
    try:
        if token and token.count(".") == 2:
            return json.loads(b64url_decode(token.split(".")[1]))
    except Exception:
        pass
    return {}


class LoginRequired(RuntimeError):
    pass


class CaptchaCache:
    def __init__(self, client_id, version, package, salts, ua, device_id, user_id):
        self.client_id = client_id
        self.version = version
        self.package = package
        self.salts = salts
        self.ua = ua
        self.device_id = device_id
        self.user_id = user_id
        self.cache = {}
        self.lock = threading.Lock()

    def _init(self, action):
        ts = str(int(time.time() * 1000))
        h = self.client_id + self.version + self.package + self.device_id + ts
        for salt in self.salts:
            h = md5(h + salt)
        body = {
            "client_id": self.client_id,
            "action": action,
            "device_id": self.device_id,
            "meta": {
                "username": "", "phone_number": "", "email": "",
                "package_name": self.package,
                "client_version": self.version,
                "captcha_sign": "1." + h,
                "timestamp": ts,
                "user_id": self.user_id,
            },
            "redirect_uri": "xlaccsdk01://xunlei.com/callback?state=harbor",
        }
        r = requests.post(
            "https://xluser-ssl.xunlei.com/v1/shield/captcha/init",
            data=json.dumps(body),
            headers={
                "Content-Type": "text/plain;charset=UTF-8",
                "User-Agent": self.ua,
                "Origin": "https://pan.xunlei.com",
                "Referer": "https://pan.xunlei.com/",
            },
            timeout=20,
        )
        try:
            data = r.json()
        except Exception:
            data = {}
        if not data.get("captcha_token"):
            reason = data.get("error_description") or data.get("error") or r.text[:200]
            raise RuntimeError(f"captcha init failed: {reason}")
        return data["captcha_token"]

    def get(self, action, force=False):
        with self.lock:
            record = self.cache.get(action)
            if not force and record and record[1] > time.time():
                return record[0]
            token = self._init(action)
            self.cache[action] = (token, time.time() + 240)
            return token

    def invalidate(self, action):
        with self.lock:
            self.cache.pop(action, None)


class XunleiApi:
    def __init__(self, config_path=DEFAULT_CONFIG, require_login=False):
        self.config_path = config_path
        self.config = {}
        self.device_id = uuid.uuid4().hex
        self.user_id = "0"
        self.app_captcha = None
        self.pan_captcha = None
        if os.path.exists(config_path):
            try:
                self.config = json.load(open(config_path, encoding="utf-8"))
            except Exception:
                self.config = {}
        config_device = str(self.config.get("device_id") or "")
        if re.fullmatch(r"[0-9a-f]{32}", config_device):
            self.device_id = config_device
        self._init_app()
        if require_login:
            self.ensure_pan_login()

    def _init_app(self):
        self.app_captcha = CaptchaCache(
            APP_CLIENT_ID, APP_VERSION, APP_PACKAGE, APP_SALTS, APP_UA,
            self.device_id, "0",
        )

    def _init_pan(self):
        self.pan_captcha = CaptchaCache(
            PAN_CLIENT_ID, PAN_VERSION, PAN_PACKAGE, PAN_SALTS, PAN_UA,
            self.device_id, self.user_id,
        )

    def save_config(self):
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as fh:
            json.dump(self.config, fh, ensure_ascii=False, indent=2)
        try:
            os.chmod(self.config_path, 0o600)
        except Exception:
            pass

    def ensure_pan_login(self):
        token = self.config.get("access_token")
        if not token:
            raise LoginRequired(
                "未找到 pan token。请先运行: python scripts/xunlei_pan_login.py"
            )
        payload = jwt_payload(token)
        if payload.get("aud") != PAN_CLIENT_ID:
            raise LoginRequired(
                "当前 token 的 aud=%s，不是 pan 客户端。请重新运行 "
                "python scripts/xunlei_pan_login.py" % payload.get("aud")
            )
        self.user_id = str(self.config.get("user_id") or payload.get("sub") or "0")
        device_id = str(self.config.get("device_id") or "")
        if not re.fullmatch(r"[0-9a-f]{32}", device_id):
            device_id = uuid.uuid4().hex
            self.config["device_id"] = device_id
            self.config["updated_at"] = int(time.time())
            self.save_config()
        self.device_id = device_id
        self._init_app()
        expires_at = int(self.config.get("expires_at") or payload.get("exp") or 0)
        if expires_at and expires_at - time.time() < 300:
            if not self.refresh_pan_token():
                raise LoginRequired(
                    "pan token 已过期且刷新失败，请重新运行 scripts/xunlei_pan_login.py"
                )
        self._init_pan()

    def refresh_pan_token(self):
        refresh = self.config.get("refresh_token")
        if not refresh:
            return False
        headers = {
            "content-type": "application/json",
            "x-client-id": PAN_CLIENT_ID,
            "x-device-id": self.device_id,
            "user-agent": PAN_UA,
            "origin": "https://pan.xunlei.com",
            "referer": "https://pan.xunlei.com/",
        }
        body = {
            "grant_type": "refresh_token",
            "refresh_token": refresh,
            "client_id": PAN_CLIENT_ID,
            "client_version": PAN_VERSION,
            "device_id": self.device_id,
        }
        r = requests.post(
            "https://xluser-ssl.xunlei.com/v1/auth/token",
            json=body, headers=headers, timeout=20,
        )
        if r.status_code != 200:
            return False
        data = r.json()
        token = data.get("access_token")
        if not token:
            return False
        payload = jwt_payload(token)
        if payload.get("aud") != PAN_CLIENT_ID:
            return False
        self.config["access_token"] = token
        self.config["refresh_token"] = data.get("refresh_token") or refresh
        self.config["expires_at"] = int(
            payload.get("exp") or (time.time() + int(data.get("expires_in", 86400)))
        )
        self.config["user_id"] = data.get("user_id") or self.config.get("user_id")
        self.config["updated_at"] = int(time.time())
        self.save_config()
        self.user_id = str(self.config.get("user_id") or payload.get("sub") or "0")
        return True

    def _headers(self, profile, action):
        if profile == "app":
            return {
                "User-Agent": APP_UA,
                "Accept": "application/json, text/plain, */*",
                "Origin": "https://pan.xunlei.com",
                "Referer": "https://pan.xunlei.com/",
                "x-client-id": APP_CLIENT_ID,
                "x-client-version": APP_VERSION,
                "x-device-id": self.device_id,
                "x-captcha-token": self.app_captcha.get(action),
            }
        return {
            "Authorization": "Bearer " + self.config["access_token"],
            "User-Agent": PAN_UA,
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://pan.xunlei.com",
            "Referer": "https://pan.xunlei.com/",
            "x-client-id": PAN_CLIENT_ID,
            "x-client-version": PAN_VERSION,
            "x-device-id": self.device_id,
            "x-captcha-token": self.pan_captcha.get(action),
        }

    def request(self, profile, method, path, action, params=None, body=None, retries=4):
        url = "https://api-pan.xunlei.com/drive/v1/" + path
        last = ""
        for attempt in range(retries):
            try:
                headers = self._headers(profile, action)
                if body is not None:
                    headers["Content-Type"] = "application/json"
                r = requests.request(
                    method, url, headers=headers,
                    params=params or {}, json=body, timeout=60,
                )
            except Exception as exc:
                last = f"{type(exc).__name__}: {exc}"
                time.sleep(1 + attempt)
                continue
            if r.status_code == 200:
                try:
                    return r.json()
                except Exception:
                    return {}
            last = f"HTTP {r.status_code} {r.text[:240]}"
            if r.status_code in (400, 401, 403):
                text = r.text.lower()
                if "captcha" in text or "client_id" in text:
                    if profile == "app":
                        self.app_captcha.invalidate(action)
                    else:
                        self.pan_captcha.invalidate(action)
                    if profile == "pan" and ("token" in text or r.status_code == 401):
                        self.refresh_pan_token()
                    time.sleep(0.5 + attempt)
                    continue
                if profile == "pan" and r.status_code == 401 and self.refresh_pan_token():
                    continue
            time.sleep(1 + attempt)
        print(f"[api] {method} {path} 失败: {last}", file=sys.stderr)
        return None

    def app_get(self, path, action, params=None):
        return self.request("app", "GET", path, action, params=params)

    def pan_get(self, path, action, params=None):
        return self.request("pan", "GET", path, action, params=params)

    def pan_post(self, path, action, body):
        return self.request("pan", "POST", path, action, body=body)

    def pan_patch(self, path, action, body):
        return self.request("pan", "PATCH", path, action, body=body)

    def about(self):
        return self.pan_get("about", "get:/drive/v1/about")

    def share_root(self, share_id, pwd):
        return self.app_get(
            "share", "get:/drive/v1/share",
            {"share_id": share_id, "pass_code": pwd, "limit": 50,
             "pass_code_token": "", "page_token": "", "scene": "NORMAL",
             "order": "DEFAULT_ORDER", "thumbnail_size": "SIZE_MEDIUM"},
        )

    def share_children(self, share_id, pct, parent_id):
        items, page = [], ""
        while True:
            data = self.app_get(
                "share/detail", "get:/drive/v1/share/detail",
                {"share_id": share_id, "parent_id": parent_id,
                 "pass_code_token": pct, "limit": 50, "keyword": "",
                 "page_token": page, "scene": "NORMAL",
                 "order": "MODIFY_TIME_DESC_V2", "thumbnail_size": "SIZE_MEDIUM"},
            )
            if not data:
                break
            items += data.get("files", [])
            page = data.get("next_page_token", "")
            if not page:
                break
        return items

    def pan_children(self, parent_id):
        items, page = [], ""
        while True:
            data = self.pan_get(
                "files", "get:/drive/v1/files",
                {"parent_id": parent_id, "limit": 100, "space": "",
                 "page_token": page},
            )
            if not data:
                break
            items += data.get("files", [])
            page = data.get("next_page_token", "")
            if not page:
                break
        return items

    def restore(self, share_id, pct, file_ids, parent_id):
        data = self.pan_post(
            "share/restore", "post:/drive/v1/share/restore",
            {"parent_id": parent_id, "share_id": share_id,
             "pass_code_token": pct, "ancestor_ids": [],
             "file_ids": file_ids, "specify_parent_id": True},
        )
        if not data:
            return {}
        mapping = normalize_trace(parse_trace(data), file_ids)
        task_id = data.get("restore_task_id") or data.get("task_id")
        if mapping:
            return mapping
        if task_id:
            for _ in range(90):
                task = self.pan_get(
                    "tasks/" + task_id, "get:/drive/v1/tasks"
                )
                if task:
                    mapping = normalize_trace(parse_trace(task), file_ids)
                    if mapping:
                        return mapping
                    if str(task.get("phase", "")).upper() in (
                        "PHASE_TYPE_ERROR", "PHASE_TYPE_FAILED",
                    ):
                        break
                time.sleep(1)
        if len(file_ids) == 1 and data.get("file_id"):
            return {file_ids[0]: data["file_id"]}
        return {}

    def batch_delete(self, ids):
        return self.pan_post(
            "files:batchDelete", "post:/drive/v1/files:batchDelete",
            {"ids": ids, "space": ""},
        )

    def list_share_tree(self, share_id, pwd):
        root = self.share_root(share_id, pwd)
        if not root:
            return None
        pct = root.get("pass_code_token") or ""
        roots = root.get("files") or []
        files = []
        queue = []
        single_folder = (
            len(roots) == 1 and roots[0].get("kind") == "drive#folder"
        )
        for item in roots:
            group = None if single_folder else item.get("name", "?")
            queue.append((item["id"], item.get("name", "?"), group, item))
        seen = set()
        while queue:
            parent_id, path, group, source = queue.pop(0)
            if parent_id in seen:
                continue
            seen.add(parent_id)
            if source.get("kind") != "drive#folder":
                files.append({
                    "path": path, "size": int(source.get("size") or 0),
                    "mime": source.get("mime_type", ""), "id": source.get("id"),
                    "top": group or path.split("/")[0],
                })
                continue
            for child in self.share_children(share_id, pct, parent_id):
                child_path = path + "/" + child.get("name", "?")
                if group is None:
                    child_group = (
                        child.get("name", "?")
                        if child.get("kind") == "drive#folder"
                        else roots[0].get("name", "?")
                    )
                else:
                    child_group = group
                if child.get("kind") == "drive#folder":
                    queue.append((child["id"], child_path, child_group, child))
                else:
                    files.append({
                        "path": child_path, "size": int(child.get("size") or 0),
                        "mime": child.get("mime_type", ""), "id": child.get("id"),
                        "top": child_group,
                    })
        return {"title": roots[0].get("name") if roots else "xunlei-share",
                "pct": pct, "roots": roots, "files": files}

    def ensure_full_restore(self, share_id, pct, roots, mapping):
        for source in roots:
            if source.get("kind") != "drive#folder":
                continue
            restored_id = mapping.get(source["id"])
            if not restored_id:
                print(f"[warn] 未拿到 {source.get('name')} 的转存 ID", file=sys.stderr)
                continue
            for _ in range(3):
                source_children = self.share_children(share_id, pct, source["id"])
                restored_children = self.pan_children(restored_id)
                existing = {x.get("name") for x in restored_children}
                missing = [x for x in source_children if x.get("name") not in existing]
                if not missing:
                    break
                print(f"[restore] {source.get('name')} 缺 {len(missing)} 项，补转存...",
                      flush=True)
                submap = self.restore(
                    share_id, pct, [x["id"] for x in missing], restored_id
                )
                mapping.update(submap)
                time.sleep(1)
        return mapping

    def build_manifest(self, roots, mapping):
        entries = []
        for source in roots:
            restored_id = mapping.get(source["id"])
            if not restored_id:
                continue
            if source.get("kind") != "drive#folder":
                entries.append({
                    "path": source.get("name", restored_id),
                    "name": source.get("name", restored_id),
                    "id": restored_id,
                    "size": int(source.get("size") or 0),
                    "mime": source.get("mime_type", ""),
                })
                continue
            top = source.get("name", "xunlei-folder")
            queue = [(restored_id, top)]
            seen = set()
            while queue:
                parent_id, path = queue.pop(0)
                if parent_id in seen:
                    continue
                seen.add(parent_id)
                for child in self.pan_children(parent_id):
                    child_path = path + "/" + child.get("name", "?")
                    if child.get("kind") == "drive#folder":
                        queue.append((child["id"], child_path))
                    else:
                        entries.append({
                            "path": child_path,
                            "name": child.get("name", "?"),
                            "id": child["id"],
                            "size": int(child.get("size") or 0),
                            "mime": child.get("mime_type", ""),
                        })
        return entries


def parse_trace(data):
    if not data:
        return {}
    params = data.get("params") or {}
    raw = params.get("trace_file_ids") or data.get("trace_file_ids")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            return {}
    if isinstance(raw, dict):
        return {str(k): str(v) for k, v in raw.items() if v}
    if data.get("file_id"):
        return {"__single__": data["file_id"]}
    return {}


def normalize_trace(mapping, file_ids):
    if not mapping:
        return {}
    if list(mapping.keys()) == ["__single__"] and len(file_ids) == 1:
        return {file_ids[0]: mapping["__single__"]}
    return mapping


def parse_share(url, pwd):
    match = SHARE_URL_RE.search(url)
    if match:
        share_id = match.group(1)
        if not pwd:
            query = url.split("?", 1)[1] if "?" in url else ""
            for part in query.split("&"):
                if part.startswith("pwd="):
                    pwd = part.split("=", 1)[1]
    else:
        share_id = url.strip()
    return share_id, pwd


def extract_link(info):
    if not info:
        return None
    link = info.get("web_content_link")
    if link:
        return link
    for value in (info.get("links") or {}).values():
        if isinstance(value, dict) and value.get("url"):
            return value["url"]
    for media in info.get("media") or info.get("medias") or []:
        url = (media.get("link") or {}).get("url")
        if url and "thumbnail" not in url:
            return url
    return None


def safe_segment(segment):
    segment = re.sub(r'[<>:"/\\|?*]', "_", segment).strip().rstrip(".")
    if segment in ("", ".", ".."):
        segment = "_"
    return segment


def safe_path(path):
    return os.path.join(*[safe_segment(p) for p in path.split("/") if p])


def is_archive(name, mime):
    lower = (name or "").lower()
    return (
        lower.endswith(ARCHIVE_EXTS)
        or mime in ("application/zip", "application/x-7z-compressed",
                    "application/x-rar-compressed")
    )


class Downloader:
    def __init__(self, api, out_dir, workers=8, no_clean=False, images_only=False):
        self.api = api
        self.out_dir = os.path.abspath(out_dir)
        self.workers = max(1, workers)
        self.no_clean = no_clean
        self.images_only = images_only
        self.print_lock = threading.Lock()
        self.start = time.time()
        self.done = 0
        self.bytes_done = 0
        self.results = []
        self.log_path = os.path.join(self.out_dir, "download.log")
        os.makedirs(self.out_dir, exist_ok=True)
        open(self.log_path, "a", encoding="utf-8").close()

    def log(self, message):
        line = f"{time.strftime('%H:%M:%S')} {message}"
        with self.print_lock:
            print(line, flush=True)
            try:
                with open(self.log_path, "a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
            except Exception:
                pass

    def get_link(self, entry):
        name = entry.get("name") or os.path.basename(entry["path"])
        for usage in ("CONSUME", "PLAY"):
            info = self.api.pan_get(
                f"files/{entry['id']}", "get:/drive/v1/files",
                {"space": "", "usage": usage},
            )
            link = extract_link(info)
            if link:
                return link
        if is_archive(name, entry.get("mime", "")):
            new_name = f"{name}.{int(time.time()) % 1000:03d}"
            self.log(f"rename {name} -> {new_name} (archive 无直链)")
            self.api.pan_patch(
                f"files/{entry['id']}", "patch:/drive/v1/files",
                {"name": new_name, "space": ""},
            )
            time.sleep(1)
            for usage in ("CONSUME", "PLAY"):
                info = self.api.pan_get(
                    f"files/{entry['id']}", "get:/drive/v1/files",
                    {"space": "", "usage": usage},
                )
                link = extract_link(info)
                if link:
                    return link
        return None

    def download_one(self, entry):
        dest = os.path.join(self.out_dir, safe_path(entry["path"]))
        part = dest + ".part"
        size = int(entry.get("size") or 0)
        if os.path.exists(dest) and (size == 0 or os.path.getsize(dest) == size):
            return "skip", entry, 0
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        link = self.get_link(entry)
        if not link:
            return "no_link", entry, 0
        last_error = ""
        for attempt in range(4):
            try:
                pos = os.path.getsize(part) if os.path.exists(part) else 0
                headers = {"User-Agent": PAN_UA}
                if pos and (not size or pos < size):
                    headers["Range"] = f"bytes={pos}-"
                with requests.get(link, headers=headers, stream=True,
                                  timeout=(20, 120)) as response:
                    if response.status_code == 416 and os.path.exists(part):
                        break
                    if response.status_code not in (200, 206):
                        raise RuntimeError(f"HTTP {response.status_code}")
                    mode = "ab" if response.status_code == 206 and pos else "wb"
                    with open(part, mode) as fh:
                        for chunk in response.iter_content(262144):
                            if chunk:
                                fh.write(chunk)
                got = os.path.getsize(part) if os.path.exists(part) else 0
                if size and got != size:
                    raise RuntimeError(f"size {got} != {size}")
                os.replace(part, dest)
                return "ok", entry, got
            except Exception as exc:
                last_error = str(exc)[:160]
                if attempt < 3:
                    time.sleep(1 + attempt)
                    link = self.get_link(entry) or link
        return "fail", entry, last_error

    def run_batch(self, entries, allow_rename=False):
        total = self.total
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            futures = {pool.submit(self.download_one, entry): entry for entry in entries}
            for future in as_completed(futures):
                status, entry, info = future.result()
                self.done += 1
                if status == "ok":
                    self.bytes_done += info
                self.results.append({"status": status, "entry": entry, "info": info})
                if self.done % 5 == 0 or status != "ok":
                    speed = self.bytes_done / max(1, time.time() - self.start) / 1024 ** 2
                    self.log(f"[{self.done}/{total}] {status} {entry['path']} "
                             f"({speed:.1f} MB/s)")

    def run(self, entries, cleanup_ids):
        self.total = len(entries)
        images = [e for e in entries if str(e.get("mime", "")).startswith("image/")]
        others = [e for e in entries if not str(e.get("mime", "")).startswith("image/")]
        if self.images_only:
            others = []
        self.log(f"共 {len(entries)} 个文件，"
                 f"{sum(int(e.get('size') or 0) for e in entries)/1024**3:.2f} GB；"
                 f"图片 {len(images)}，其他 {len(others)}")
        self.run_batch(images)
        if others:
            old_workers = self.workers
            self.workers = min(2, self.workers)
            self.run_batch(others, allow_rename=True)
            self.workers = old_workers
        ok = sum(1 for r in self.results if r["status"] == "ok")
        skip = sum(1 for r in self.results if r["status"] == "skip")
        failed = [r for r in self.results if r["status"] not in ("ok", "skip")]
        self.log(f"完成: ok={ok} skip={skip} fail={len(failed)} "
                 f"用时 {time.time()-self.start:.1f}s")
        for result in failed:
            self.log(f"  FAIL {result['status']} {result['entry']['path']} "
                     f"{result['info']}")
        manifest = os.path.join(self.out_dir, "download_manifest.json")
        with open(manifest, "w", encoding="utf-8") as fh:
            json.dump([
                {"status": r["status"], "path": r["entry"]["path"],
                 "size": r["entry"].get("size"), "mime": r["entry"].get("mime"),
                 "info": str(r["info"])}
                for r in self.results
            ], fh, ensure_ascii=False, indent=2)
        self.log("结果清单: " + manifest)
        if not self.no_clean and not failed and cleanup_ids:
            result = self.api.batch_delete(cleanup_ids)
            self.log(f"清理网盘临时转存: {'OK' if result is not None else '失败'}")
        elif failed:
            self.log("有失败文件，保留网盘临时转存目录，修复后重跑同一命令即可")
        return 0 if not failed else 1


def print_quota(api):
    about = api.about()
    if not about:
        print("[ERROR] 无法读取配额，token 可能已失效", file=sys.stderr)
        return 1
    quota = about.get("quota") or {}
    limit = int(quota.get("limit") or 0)
    usage = int(quota.get("usage") or 0)
    print(f"user_id: {api.user_id}")
    print(f"总空间: {limit/1024**3:.1f} GB")
    print(f"已使用: {usage/1024**3:.1f} GB")
    print(f"可用:   {(limit-usage)/1024**3:.1f} GB")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="迅雷网盘分享链接下载器（转存 + 递归 + 多线程）"
    )
    parser.add_argument("url", nargs="?", help="分享链接或 share_id")
    parser.add_argument("--pwd", default="", help="提取码（链接里的 pwd 参数）")
    parser.add_argument("--out", default=os.path.join(os.getcwd(), "xunlei-downloads"),
                        help="本地保存目录（默认 ./xunlei-downloads）")
    parser.add_argument("--workers", type=int, default=8, help="图片并发数（默认 8）")
    parser.add_argument("--list", action="store_true", help="只匿名扫描分享并输出清单，不转存")
    parser.add_argument("--dry-run", action="store_true", help="转存并列出恢复后的文件，不下载")
    parser.add_argument("--no-clean", action="store_true", help="保留网盘临时转存目录")
    parser.add_argument("--images-only", action="store_true", help="只下载图片")
    parser.add_argument("--target-folder", default="", help="转存到指定网盘文件夹 ID（默认根目录）")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="config.json 路径")
    parser.add_argument("--check", action="store_true", help="只检查登录/配额")
    args = parser.parse_args()

    if args.check:
        try:
            api = XunleiApi(args.config, require_login=True)
        except LoginRequired as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 2
        return print_quota(api)

    if not args.url:
        parser.error("需要分享链接/ID，或使用 --check")

    share_id, pwd = parse_share(args.url, args.pwd)

    if args.list:
        api = XunleiApi(args.config, require_login=False)
        tree = api.list_share_tree(share_id, pwd)
        if not tree:
            print("[ERROR] 分享读取失败（链接失效/提取码错误/captcha 变化）", file=sys.stderr)
            return 1
        files = tree["files"]
        print(f"分享: {tree['title']}")
        print(f"文件: {len(files)} 个，总大小: {sum(f['size'] for f in files)/1024**3:.2f} GB")
        tops = {}
        for item in files:
            tops.setdefault(item["top"], [0, 0])
            tops[item["top"]][0] += 1
            tops[item["top"]][1] += item["size"]
        for name, (count, size) in sorted(tops.items(), key=lambda x: -x[1][1]):
            print(f"  {name}: {count} 个，{size/1024**2:.1f} MB")
        return 0

    try:
        api = XunleiApi(args.config, require_login=True)
    except LoginRequired as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    root = api.share_root(share_id, pwd)
    if not root:
        print("[ERROR] 分享根目录读取失败", file=sys.stderr)
        return 1
    pct = root.get("pass_code_token") or ""
    roots = root.get("files") or []
    print(f"分享: {roots[0].get('name') if roots else share_id}")
    print("开始转存到你的迅雷网盘（完成后默认自动清理）...")
    mapping = api.restore(
        share_id, pct, [item["id"] for item in roots], args.target_folder
    )
    if not mapping:
        print("[ERROR] 转存失败：没有拿到 trace_file_ids", file=sys.stderr)
        return 1
    mapping = api.ensure_full_restore(share_id, pct, roots, mapping)
    cleanup_ids = [mapping[item["id"]] for item in roots if item["id"] in mapping]
    entries = api.build_manifest(roots, mapping)
    entries.sort(key=lambda x: x["path"])
    print(f"恢复后文件: {len(entries)} 个，"
          f"{sum(int(e.get('size') or 0) for e in entries)/1024**3:.2f} GB")

    if args.dry_run:
        for entry in entries[:50]:
            print(f"  {entry['size']:>12} {entry['path']}")
        if len(entries) > 50:
            print(f"  ... 其余 {len(entries)-50} 个")
        if not args.no_clean and cleanup_ids:
            api.batch_delete(cleanup_ids)
            print("已清理网盘临时转存目录")
        return 0

    downloader = Downloader(
        api, args.out, workers=args.workers,
        no_clean=args.no_clean, images_only=args.images_only,
    )
    return downloader.run(entries, cleanup_ids)


if __name__ == "__main__":
    sys.exit(main())
