import asyncio
import io
import time
import cv2
import mss
import numpy as np
import pyautogui
from PIL import Image, ImageChops

from config import ASSETS_DIR, OWNER_ID
from window_utils import (
    find_main_window,
    find_step_response_window,
    maximize_and_focus_window,
)

_TEMPLATE_CACHE: dict[str, np.ndarray] = {}
_MULTI_SCALES = [1.0, 0.9, 1.1, 0.8, 1.2, 0.75, 1.25, 0.65, 1.35, 1.5, 0.55]


def load_template_gray(image_name: str) -> np.ndarray | None:
    """Đọc ảnh template grayscale (có cache để polling nhanh)."""
    if image_name in _TEMPLATE_CACHE:
        return _TEMPLATE_CACHE[image_name]
    image_path = ASSETS_DIR / image_name
    if not image_path.exists():
        print(f"[TEMPLATE] Không tồn tại: {image_path}")
        return None
    tmpl = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if tmpl is None:
        print(f"[TEMPLATE] Không đọc được ảnh: {image_path}")
        return None
    _TEMPLATE_CACHE[image_name] = tmpl
    return tmpl


def find_template_in_gray(
    screen_gray: np.ndarray,
    monitor_left: int,
    monitor_top: int,
    image_name: str,
    confidence: float = 0.8,
) -> tuple[int, int, float, float] | None:
    """
    Tìm template trên ảnh màn hình grayscale bằng multi-scale matching.
    Thử scale 1.0 trước (nhanh nhất), nếu không khớp mới thử các tỷ lệ khác.
    """
    tmpl = load_template_gray(image_name)
    if tmpl is None:
        return None

    sh, sw = screen_gray.shape[:2]
    th, tw = tmpl.shape[:2]

    for scale in _MULTI_SCALES:
        if scale == 1.0:
            resized = tmpl
        else:
            nw, nh = int(round(tw * scale)), int(round(th * scale))
            if nw < 10 or nh < 10 or nw > sw or nh > sh:
                continue
            interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
            resized = cv2.resize(tmpl, (nw, nh), interpolation=interp)

        rh, rw = resized.shape[:2]
        if rw > sw or rh > sh:
            continue

        res = cv2.matchTemplate(screen_gray, resized, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val >= confidence:
            cx = monitor_left + max_loc[0] + rw // 2
            cy = monitor_top + max_loc[1] + rh // 2
            return cx, cy, float(max_val), scale

    return None


def grab_primary_gray() -> tuple[np.ndarray, int, int]:
    """Chụp màn hình chính và chuyển sang grayscale."""
    with mss.MSS() as sct:
        monitor = sct.monitors[1]
        shot = sct.grab(monitor)
        bgra = np.asarray(shot)
        gray = cv2.cvtColor(bgra, cv2.COLOR_BGRA2GRAY)
        return gray, monitor["left"], monitor["top"]


def grab_region_gray(region: dict) -> np.ndarray:
    """Chụp một vùng màn hình và trả về mảng grayscale."""
    with mss.MSS() as sct:
        shot = sct.grab(region)
        bgra = np.asarray(shot)
        return cv2.cvtColor(bgra, cv2.COLOR_BGRA2GRAY)


async def wait_for_image(
    image_name: str, timeout: int = 30, confidence: float = 0.8, poll_interval: float = 0.25
) -> bool:
    """Poll cho đến khi tìm thấy ảnh (KHÔNG click), hỗ trợ multi-scale."""
    def _wait():
        if load_template_gray(image_name) is None:
            return False
        start_time = time.time()
        end_time = start_time + timeout
        while time.time() < end_time:
            try:
                gray, left, top = grab_primary_gray()
                match = find_template_in_gray(gray, left, top, image_name, confidence)
                if match:
                    elapsed = time.time() - start_time
                    print(f"[WAIT] Found {image_name} after {elapsed:.1f}s (conf={match[2]:.2f}, scale={match[3]})")
                    return True
            except Exception as e:
                print(f"[WAIT] Error: {e}")
            time.sleep(poll_interval)
        print(f"[WAIT] Timeout {timeout}s for {image_name}")
        return False
    return await asyncio.to_thread(_wait)


async def wait_and_click(
    image_name: str, timeout: int = 15, confidence: float = 0.8, poll_interval: float = 0.25
) -> bool:
    """Tìm ảnh trên màn hình (multi-scale, không sleep cứng) và click."""
    def _find_and_click():
        if load_template_gray(image_name) is None:
            print(f"[WARNING] Template không tồn tại: {ASSETS_DIR / image_name}")
            return False

        end_time = time.time() + timeout
        while time.time() < end_time:
            try:
                gray, left, top = grab_primary_gray()
                match = find_template_in_gray(gray, left, top, image_name, confidence)
                if match:
                    cx, cy, score, scale = match
                    pyautogui.click(cx, cy)
                    print(f"[SUCCESS] Clicked {image_name} at ({cx}, {cy}) [conf={score:.2f}, scale={scale}]")
                    return True
            except Exception as e:
                print(f"[WARNING] Error during image search: {e}")

            time.sleep(poll_interval)

        print(f"[FAIL] Không tìm thấy {image_name}")
        return False

    return await asyncio.to_thread(_find_and_click)


async def wait_for_screen_stable(
    stable_duration: float = 1.5, timeout: int = 30, region: dict | tuple | None = None
) -> bool:
    """Chờ đến khi màn hình/vùng chỉ định không đổi trong `stable_duration` giây."""
    def _wait():
        start_time = time.time()
        end_time = start_time + timeout
        last_img = None
        stable_since = None
        while time.time() < end_time:
            with mss.MSS() as sct:
                monitor = region if region else sct.monitors[1]
                shot = sct.grab(monitor)
                current = Image.frombytes("RGB", shot.size, shot.rgb)
            if last_img is not None:
                diff = ImageChops.difference(current, last_img)
                if diff.getbbox() is None:
                    if stable_since is None:
                        stable_since = time.time()
                    elif time.time() - stable_since >= stable_duration:
                        elapsed = time.time() - start_time
                        print(f"[STABLE] Screen stable for {stable_duration}s (detected after {elapsed:.1f}s)")
                        return True
                else:
                    stable_since = None
            last_img = current
            time.sleep(0.25)
        print(f"[STABLE] Timeout {timeout}s waiting for stable screen")
        return False
    return await asyncio.to_thread(_wait)


async def take_screenshot(user_id: int) -> bytes:
    """
    Chụp màn hình có phân quyền.
    Owner: Toàn màn hình chính
    User: Chỉ cửa sổ PIDtoolbox (ưu tiên Step Response nếu đang mở)
    """
    def _capture():
        with mss.MSS() as sct:
            if user_id == OWNER_ID:
                monitor = sct.monitors[1]
                screenshot = sct.grab(monitor)
                print("[SCREENSHOT] Owner - Full screen")
            else:
                target = find_step_response_window() or find_main_window()
                if not target or not maximize_and_focus_window(target, timeout=1.5):
                    print("[SCREENSHOT] ERROR - Cannot find/focus PIDtoolbox window")
                    img = Image.new("RGB", (800, 600), color="white")
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format="PNG")
                    return img_bytes.getvalue()

                monitor = {
                    "left": target.left,
                    "top": target.top,
                    "width": max(1, target.width),
                    "height": max(1, target.height),
                }
                screenshot = sct.grab(monitor)
                print(
                    f"[SCREENSHOT] User - Window only ({target.title}: "
                    f"{monitor['left']},{monitor['top']} {monitor['width']}x{monitor['height']})"
                )

            img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            img_bytes = io.BytesIO()
            img.save(img_bytes, format="PNG")
            return img_bytes.getvalue()

    return await asyncio.to_thread(_capture)


async def resize_image_for_ai(image_bytes: bytes, max_width: int = 1024) -> bytes:
    """Resize ảnh để tối ưu upload, giữ tỷ lệ."""
    def _resize():
        img = Image.open(io.BytesIO(image_bytes))
        if img.width <= max_width:
            return image_bytes

        ratio = max_width / img.width
        new_height = int(img.height * ratio)
        img_resized = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

        output = io.BytesIO()
        img_resized.save(output, format="PNG")
        print(f"[RESIZE] {img.width}x{img.height} -> {max_width}x{new_height}")
        return output.getvalue()

    return await asyncio.to_thread(_resize)
