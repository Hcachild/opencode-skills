#!/usr/bin/env python3
"""
迅雷网盘 pan 网页扫码登录（终端 ASCII 二维码，无 PNG、无浏览器窗口）。

流程:
  1. 无头 Chrome 打开 https://pan.xunlei.com/login/
  2. 切到二维码登录，提取二维码并在终端打印
  3. 手机迅雷 App 扫码确认
  4. 从页面 localStorage 的 credentials_<pan_client> 中提取 pan token
  5. 保存到 ~/.config/xunlei/config.json（device_id 使用 32 位 hex，供 API captcha 使用）

依赖:
  pip install playwright qrcode opencv-python zxing-cpp
  playwright install chromium   # 如果本机没有 Chrome，可用 Playwright 自带 Chromium

注意:
  device-code 登录（/v1/auth/device/code）拿到的是 XW5... 登录 token，
  pan API 会报 client_id not match；本脚本拿的是 pan 网页 token（aud=Xqp0k...）。
"""

import argparse
import base64
import json
import os
import sys
import time
import uuid

try:
    import cv2
    import numpy as np
    import qrcode
    import zxingcpp
except ImportError as exc:
    raise SystemExit(
        "缺少依赖: %s\n请先运行: pip install playwright qrcode opencv-python zxing-cpp" % exc
    )

from playwright.sync_api import sync_playwright

PAN_CLIENT_ID = "Xqp0kJBXWhwaTpB6"
LOGIN_URL = "https://pan.xunlei.com/login/"
DEFAULT_CONFIG = os.path.expanduser("~/.config/xunlei/config.json")
DEFAULT_STATE = os.path.expanduser("~/.config/xunlei/state.json")
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def b64url_decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def jwt_payload(token):
    try:
        if token and token.count(".") == 2:
            return json.loads(b64url_decode(token.split(".")[1]))
    except Exception:
        pass
    return {}


def print_qr(text):
    qr = qrcode.QRCode(
        border=2,
        box_size=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
    )
    qr.add_data(text)
    qr.make(fit=True)
    qr.print_ascii(invert=True)


def decode_qr_image(png_bytes):
    img = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    try:
        results = zxingcpp.read_barcodes(img)
        if results:
            return results[0].text
    except Exception:
        pass
    try:
        text, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
        return text or None
    except Exception:
        return None


def find_login_frame(page, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        for frame in page.frames:
            if "i.xunlei.com" in frame.url:
                return frame
        time.sleep(0.5)
    return None


def find_login_iframe(page):
    for element in page.query_selector_all("iframe"):
        try:
            frame = element.content_frame()
            if frame and "i.xunlei.com" in frame.url:
                return element
        except Exception:
            continue
    return None


def get_qr_text(page):
    # 优先从 i.xunlei.com frame 的 data URL 图片解码
    for frame in page.frames:
        if "i.xunlei.com" not in frame.url:
            continue
        try:
            images = frame.evaluate(
                """() => [...document.querySelectorAll('img')]
                    .map(i => ({src: i.src, w: i.width, h: i.height}))"""
            )
        except Exception:
            continue
        images.sort(key=lambda x: (x.get("w") or 0) * (x.get("h") or 0), reverse=True)
        for image in images:
            src = image.get("src") or ""
            if src.startswith("data:image") and (image.get("w") or 0) >= 80:
                try:
                    text = decode_qr_image(base64.b64decode(src.split(",", 1)[1]))
                    if text:
                        return text
                except Exception:
                    pass
    # 回退：截取登录 iframe
    element = find_login_iframe(page)
    if element:
        try:
            text = decode_qr_image(element.screenshot())
            if text:
                return text
        except Exception:
            pass
    return None


def extract_credentials(page):
    found = []
    try:
        storage = page.evaluate("() => Object.assign({}, window.localStorage)")
    except Exception:
        return found
    for name, value in storage.items():
        if not isinstance(value, str) or not value.startswith("{"):
            continue
        try:
            obj = json.loads(value)
        except Exception:
            continue
        if isinstance(obj, dict) and obj.get("access_token"):
            obj["_storage_key"] = name
            found.append(obj)
    return found


def save_config(cred, config_path, state_path, browser_device_id):
    token = cred["access_token"]
    payload = jwt_payload(token)
    expires_at = int(payload.get("exp") or (time.time() + int(cred.get("expires_in", 86400))))
    config = {
        "access_token": token,
        "refresh_token": cred.get("refresh_token"),
        "user_id": cred.get("user_id") or payload.get("sub"),
        "device_id": uuid.uuid4().hex,
        "expires_at": expires_at,
        "client_id": PAN_CLIENT_ID,
        "browser_device_id": browser_device_id or "",
        "source": "pan_web",
        "updated_at": int(time.time()),
    }
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False, indent=2)
    try:
        os.chmod(config_path, 0o600)
    except Exception:
        pass
    return config


def launch_browser(playwright, mode):
    args = ["--no-sandbox", "--disable-dev-shm-usage"]
    if mode in ("auto", "chrome"):
        try:
            return playwright.chromium.launch(headless=True, channel="chrome", args=args)
        except Exception:
            if mode == "chrome":
                raise
    try:
        return playwright.chromium.launch(headless=True, args=args)
    except Exception as exc:
        raise SystemExit(
            "无法启动浏览器（Chrome/Chromium）。请安装 Chrome，或运行: playwright install chromium\n%s" % exc
        )


def main():
    parser = argparse.ArgumentParser(description="迅雷网盘 pan 网页扫码登录（终端二维码）")
    parser.add_argument("--timeout", type=int, default=180, help="等待扫码秒数（默认 180）")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="config.json 路径")
    parser.add_argument("--state", default=DEFAULT_STATE, help="浏览器 state.json 路径")
    parser.add_argument("--browser", choices=["auto", "chrome", "chromium"], default="auto")
    args = parser.parse_args()

    captured = []

    with sync_playwright() as playwright:
        browser = launch_browser(playwright, args.browser)
        context = browser.new_context(user_agent=UA)
        page = context.new_page()

        def on_response(response):
            url = response.url.lower()
            if not any(key in url for key in ("auth/token", "signin", "oauth", "login")):
                return
            try:
                data = response.json()
            except Exception:
                return
            if isinstance(data, dict) and data.get("access_token"):
                captured.append(data)

        page.on("response", on_response)
        page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
        time.sleep(3)

        try:
            iframe_element = page.wait_for_selector("iframe", timeout=30000)
            first_frame = iframe_element.content_frame()
            if first_frame:
                try:
                    first_frame.locator(
                        ".xlucommon-login-icon-code, .xluweb-login-switch__qr"
                    ).first.click(timeout=5000)
                except Exception:
                    box = iframe_element.bounding_box()
                    if box:
                        page.mouse.click(box["x"] + box["width"] - 25, box["y"] + 25)
        except Exception:
            pass

        login_frame = find_login_frame(page, 30)
        if not login_frame:
            browser.close()
            print("[ERROR] 没有找到迅雷登录 iframe", file=sys.stderr)
            return 1

        time.sleep(2)
        qr_text = get_qr_text(page)
        if not qr_text:
            browser.close()
            print("[ERROR] 没有提取到二维码；请重试，或检查 Chrome 是否可用", file=sys.stderr)
            return 1

        print("=" * 68)
        print("请用手机迅雷 App 扫描下面的二维码，并在手机上确认登录")
        print("终端二维码较小的话，请放大终端字体/窗口；脚本会自动刷新过期二维码")
        print("=" * 68)
        print_qr(qr_text)
        print("=" * 68)
        print("等待扫码中...", flush=True)

        start = time.time()
        last_qr = qr_text
        last_tick = 0
        browser_device_id = ""

        while time.time() - start < args.timeout:
            try:
                storage = page.evaluate("() => Object.assign({}, window.localStorage)")
            except Exception:
                storage = {}
            browser_device_id = storage.get("deviceid") or browser_device_id

            candidates = list(captured) + extract_credentials(page)
            for entry in candidates:
                token = entry.get("access_token") or ""
                payload = jwt_payload(token)
                if payload.get("aud") != PAN_CLIENT_ID:
                    continue
                config = save_config(entry, args.config, args.state, browser_device_id)
                try:
                    context.storage_state(path=args.state)
                except Exception:
                    pass
                print()
                print("[OK] 登录成功，已获取 pan token")
                print("user_id:", config.get("user_id"))
                print("refresh_token:", "有" if config.get("refresh_token") else "无")
                print("expires_at:", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(config["expires_at"])))
                print("凭据文件:", args.config)
                browser.close()
                return 0

            elapsed = int(time.time() - start)
            if elapsed - last_tick >= 15:
                last_tick = elapsed
                print(f"  仍在等待扫码... ({elapsed}s)", flush=True)

            new_qr = get_qr_text(page)
            if new_qr and new_qr != last_qr:
                last_qr = new_qr
                print()
                print("[*] 二维码已刷新，请扫新的：")
                print_qr(new_qr)
                print("等待扫码中...", flush=True)

            time.sleep(1)

        browser.close()
        print("[TIMEOUT] 未在限定时间内完成扫码", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
