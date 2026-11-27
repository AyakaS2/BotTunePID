import ctypes
import time
import pygetwindow as gw
import pyautogui


def enable_dpi_awareness() -> None:
    """Bật Per-Monitor DPI Awareness trên Windows để tọa độ pixel nhất quán giữa các màn hình/DPI."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


enable_dpi_awareness()


def get_pidtoolbox_windows():
    """Lấy danh sách các cửa sổ PIDtoolbox hiển thị hợp lệ."""
    try:
        return [
            w for w in gw.getWindowsWithTitle("PIDtoolbox")
            if w.width > 50 and w.height > 50
        ]
    except Exception as e:
        print(f"[WINDOW] Lỗi lấy danh sách cửa sổ: {e}")
        return []


def is_step_response_window(w) -> bool:
    """Kiểm tra cửa sổ có phải là Step Response không."""
    title = (w.title or "").lower()
    return "step response" in title or "stepresp" in title


def find_step_response_window():
    """Tìm cửa sổ Step Response (ưu tiên title khớp, fallback cửa sổ phụ nếu có >=2 cửa sổ)."""
    windows = get_pidtoolbox_windows()
    for w in windows:
        if is_step_response_window(w):
            return w
    if len(windows) >= 2:
        for w in reversed(windows):
            if w.isActive:
                return w
        return windows[-1]
    return None


def find_main_window():
    """Tìm cửa sổ chính PIDtoolbox."""
    windows = get_pidtoolbox_windows()
    for w in windows:
        if not is_step_response_window(w):
            return w
    return windows[0] if windows else None


def force_foreground_hwnd(hwnd: int) -> bool:
    """Ép cửa sổ lên foreground trên Windows (vượt chặn SetForegroundWindow của background process)."""
    if not hwnd:
        return False
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    if user32.GetForegroundWindow() == hwnd:
        return True

    fg_hwnd = user32.GetForegroundWindow()
    fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
    cur_tid = kernel32.GetCurrentThreadId()

    attached = False
    try:
        if fg_tid and fg_tid != cur_tid:
            attached = bool(user32.AttachThreadInput(fg_tid, cur_tid, True))
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            user32.AttachThreadInput(fg_tid, cur_tid, False)

    if user32.GetForegroundWindow() != hwnd:
        user32.keybd_event(0x12, 0, 0, 0)
        user32.keybd_event(0x12, 0, 2, 0)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)

    return user32.GetForegroundWindow() == hwnd


def maximize_and_focus_window(w, timeout: float = 2.0) -> bool:
    """Khôi phục, phóng to hết cỡ và ép focus cửa sổ lên trước."""
    if not w:
        return False
    try:
        hwnd = getattr(w, "_hWnd", None)
        if w.isMinimized:
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            else:
                w.restore()

        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
        try:
            w.maximize()
        except Exception:
            pass

        if hwnd:
            force_foreground_hwnd(hwnd)
        else:
            w.activate()

        end_time = time.time() + timeout
        while time.time() < end_time:
            is_fg = (not hwnd) or (ctypes.windll.user32.GetForegroundWindow() == hwnd)
            if w.isMaximized and w.width > 100 and w.height > 100 and is_fg:
                break
            if hwnd and not is_fg:
                force_foreground_hwnd(hwnd)
            time.sleep(0.05)

        fg_ok = (not hwnd) or (ctypes.windll.user32.GetForegroundWindow() == hwnd)
        print(f"[WINDOW] Maximized & Focused (fg={fg_ok}): {w.title} ({w.width}x{w.height})")
        return True
    except Exception as e:
        print(f"[WINDOW] Lỗi maximize/focus: {e}")
        return False


def wait_for_window(finder_fn, timeout: float = 20.0, poll_interval: float = 0.25):
    """Poll cho đến khi cửa sổ mục tiêu xuất hiện."""
    end_time = time.time() + timeout
    while time.time() < end_time:
        win = finder_fn()
        if win:
            return win
        time.sleep(poll_interval)
    return None


def find_feedforward_warning_window():
    """Tìm hộp thoại cảnh báo 'Feedforward Warning!' nếu user để FF > 0."""
    try:
        for w in gw.getAllWindows():
            if "feedforward" in (w.title or "").lower():
                return w
    except Exception:
        pass
    return None


def dismiss_feedforward_warning(timeout: float = 3.0) -> bool:
    """Đóng hộp thoại Feedforward Warning nếu đang mở."""
    win = find_feedforward_warning_window()
    if not win:
        return True
    try:
        try:
            win.activate()
        except Exception:
            pass
        pyautogui.press("enter")
        end_time = time.time() + timeout
        while time.time() < end_time:
            if not find_feedforward_warning_window():
                print("[WINDOW] Đã đóng hộp thoại Feedforward Warning")
                return True
            time.sleep(0.1)
        win.close()
    except Exception as e:
        print(f"[WINDOW] Lỗi đóng Feedforward Warning: {e}")
    return find_feedforward_warning_window() is None


def close_step_response_window(timeout: float = 5.0) -> bool:
    """Đóng riêng cửa sổ Step Response (giữ lại cửa sổ chính PIDtoolbox)."""
    dismiss_feedforward_warning(timeout=2.0)
    win = find_step_response_window()
    if not win:
        return True
    try:
        title = win.title
        win.close()
        end_time = time.time() + timeout
        while time.time() < end_time:
            if not find_step_response_window():
                print(f"[WINDOW] Đã đóng cửa sổ: {title}")
                return True
            time.sleep(0.1)
        print(f"[WINDOW] Cảnh báo: Timeout khi đóng {title}")
        return False
    except Exception as e:
        print(f"[WINDOW] Lỗi đóng cửa sổ Step Response: {e}")
        return False


def get_main_plot_region(main_win) -> dict | None:
    """Lấy vùng biểu đồ bên trái cửa sổ chính (tránh popup giữa màn hình và Control Panel bên phải)."""
    if not main_win:
        return None
    left = main_win.left + int(main_win.width * 0.04)
    top = main_win.top + int(main_win.height * 0.12)
    width = max(50, int(main_win.width * 0.30))
    height = max(50, int(main_win.height * 0.72))
    return {"left": left, "top": top, "width": width, "height": height}


def get_step_chart_region(step_win) -> dict | None:
    """Lấy vùng vẽ biểu đồ trong cửa sổ Step Response (tránh taskbar, Discord và panel bên phải)."""
    if not step_win:
        return None
    left = step_win.left + int(step_win.width * 0.02)
    top = step_win.top + int(step_win.height * 0.05)
    width = max(100, int(step_win.width * 0.80))
    height = max(100, int(step_win.height * 0.85))
    return {"left": left, "top": top, "width": width, "height": height}
