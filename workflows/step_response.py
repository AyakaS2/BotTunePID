import asyncio
import ctypes
import subprocess
import time
from pathlib import Path

import cv2
import mss
import numpy as np
import psutil
import pyautogui
import pygetwindow as gw
import pyperclip

from config import PIDTOOLBOX_PATH
from vision import (
    find_template_in_gray,
    grab_primary_gray,
    grab_region_gray,
    load_template_gray,
    wait_and_click,
    wait_for_image,
    wait_for_screen_stable,
)
from window_utils import (
    close_step_response_window,
    dismiss_feedforward_warning,
    find_feedforward_warning_window,
    find_main_window,
    find_step_response_window,
    get_main_plot_region,
    get_pidtoolbox_windows,
    get_step_chart_region,
    maximize_and_focus_window,
    wait_for_window,
)


def is_pidtoolbox_running() -> bool:
    """Kiểm tra PIDtoolbox có đang chạy không (an toàn khi có 1 hoặc nhiều cửa sổ)."""
    return len(get_pidtoolbox_windows()) > 0


async def launch_pidtoolbox():
    """
    Mở PIDtoolbox bằng polling (không sleep cứng):
    - Kill process cũ và poll đến khi tắt hẳn
    - Khởi động app
    - Đưa cửa sổ lên foreground + maximize ngay khi xuất hiện và chờ OpenFile.png
    """
    def _launch():
        print("[APP] Checking for running PIDtoolbox processes...")
        killed_any = False
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                if proc.info["name"] and "PIDtoolbox" in proc.info["name"]:
                    print(f"[APP] Killing old process: {proc.info['name']} (PID: {proc.info['pid']})")
                    proc.kill()
                    killed_any = True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass

        if killed_any:
            end_time = time.time() + 10
            while time.time() < end_time:
                still_running = any(
                    p.info["name"] and "PIDtoolbox" in p.info["name"]
                    for p in psutil.process_iter(["name"])
                )
                if not still_running:
                    break
                time.sleep(0.2)
            print("[APP] Old process terminated")

        print("[APP] Launching PIDtoolbox...")
        subprocess.Popen([PIDTOOLBOX_PATH])

    await asyncio.to_thread(_launch)

    print("[APP] Đang chờ cửa sổ PIDtoolbox xuất hiện & load giao diện...")

    def _wait_ready_and_focus():
        if load_template_gray("OpenFile.png") is None:
            return None
        end_time = time.time() + 60.0
        while time.time() < end_time:
            win = find_main_window()
            if win:
                hwnd = getattr(win, "_hWnd", None)
                is_fg = (not hwnd) or (ctypes.windll.user32.GetForegroundWindow() == hwnd)
                if not is_fg or not win.isMaximized:
                    maximize_and_focus_window(win, timeout=1.0)

                try:
                    gray, left, top = grab_primary_gray()
                    match = find_template_in_gray(gray, left, top, "OpenFile.png", confidence=0.8)
                    if match:
                        maximize_and_focus_window(win, timeout=1.0)
                        print(f"[APP] App ready! (OpenFile conf={match[2]:.2f}, scale={match[3]})")
                        return win
                except Exception as e:
                    print(f"[APP] Error checking OpenFile: {e}")
            time.sleep(0.25)

        print("[APP] Cảnh báo: Timeout 60s không thấy nút OpenFile.png. Có thể app bị treo.")
        return None

    return await asyncio.to_thread(_wait_ready_and_focus)


def _has_chart_in_region(region: dict, before_gray: np.ndarray | None = None) -> bool:
    """Kiểm tra vùng biểu đồ đã có đồ thị vẽ lên chưa (tránh nhầm nền xám trống)."""
    gray = grab_region_gray(region)
    if float(np.std(gray)) <= 8.0:
        return False
    if before_gray is not None and float(np.std(before_gray)) > 8.0 and before_gray.shape == gray.shape:
        diff_mean = float(np.mean(np.abs(gray.astype(np.int16) - before_gray.astype(np.int16))))
        if diff_mean < 2.0:
            return False
    return True


async def wait_for_chart_ready(main_win, before_gray: np.ndarray | None = None, timeout: int = 60) -> bool:
    """Chờ biểu đồ chính hiện ra và vẽ ổn định (không còn popup SelectAll)."""
    region = get_main_plot_region(main_win)
    if not region:
        return await wait_for_screen_stable(stable_duration=1.5, timeout=timeout)

    def _wait_chart_appear():
        end_time = time.time() + timeout
        while time.time() < end_time:
            try:
                gray_full, m_left, m_top = grab_primary_gray()
                if find_template_in_gray(gray_full, m_left, m_top, "SelectAll.png", 0.8):
                    time.sleep(0.25)
                    continue
                if _has_chart_in_region(region, before_gray):
                    return True
            except Exception as e:
                print(f"[CHART_WAIT] Error: {e}")
            time.sleep(0.25)
        return False

    appeared = await asyncio.to_thread(_wait_chart_appear)
    if not appeared:
        return False

    return await wait_for_screen_stable(stable_duration=1.0, timeout=15, region=region)


async def wait_for_select_all_or_chart(
    main_win, before_gray: np.ndarray | None = None, timeout: int = 60
) -> str | None:
    """
    Sau khi nhập đường dẫn file .bbl:
    - Nếu nhiều chuyến bay: thấy SelectAll.png -> "select_all".
    - Nếu 1 chuyến bay: thấy biểu đồ ở cửa sổ chính -> "chart_ready".
    """
    region = get_main_plot_region(main_win)

    def _poll():
        start_time = time.time()
        end_time = start_time + timeout
        while time.time() < end_time:
            try:
                gray_full, m_left, m_top = grab_primary_gray()
                if find_template_in_gray(gray_full, m_left, m_top, "SelectAll.png", 0.8):
                    elapsed = time.time() - start_time
                    print(f"[WORKFLOW] Detected SelectAll.png after {elapsed:.1f}s (multi-session)")
                    return "select_all"

                if region and _has_chart_in_region(region, before_gray):
                    elapsed = time.time() - start_time
                    print(f"[WORKFLOW] Detected chart in main window after {elapsed:.1f}s (single-session)")
                    return "chart_ready"
            except Exception as e:
                print(f"[WAIT_LOAD] Error: {e}")
            time.sleep(0.25)
        return None

    result = await asyncio.to_thread(_poll)
    if result == "chart_ready" and region:
        await wait_for_screen_stable(stable_duration=1.0, timeout=15, region=region)
    return result


async def reset_main_app() -> None:
    """Đóng riêng cửa sổ Step Response rồi bấm Reset.png -> YesRessetapp.png ở cửa sổ chính."""
    await asyncio.to_thread(close_step_response_window, 5.0)
    main_win = await asyncio.to_thread(find_main_window)
    if not main_win:
        return

    await asyncio.to_thread(maximize_and_focus_window, main_win, 1.5)

    def click_reset_in_panel() -> bool:
        panel_region = {
            "left": main_win.left + int(main_win.width * 0.85),
            "top": main_win.top + int(main_win.height * 0.04),
            "width": max(50, int(main_win.width * 0.15)),
            "height": max(50, int(main_win.height * 0.20)),
        }
        end_time = time.time() + 6.0
        while time.time() < end_time:
            gray = grab_region_gray(panel_region)
            match = find_template_in_gray(
                gray, panel_region["left"], panel_region["top"], "Reset.png", confidence=0.8
            )
            if match:
                cx, cy, score, scale = match
                pyautogui.click(cx, cy)
                print(f"[APP] Clicked Reset.png at ({cx}, {cy}) [conf={score:.2f}, scale={scale}]")
                return True
            time.sleep(0.2)
        return False

    if await asyncio.to_thread(click_reset_in_panel):
        if await wait_and_click("YesRessetapp.png", timeout=5, confidence=0.8):
            print("[APP] Đã reset PIDtoolbox thành công")
        else:
            print("[APP] Cảnh báo: Không thấy YesRessetapp.png (có thể app chưa load file nào)")
    else:
        print("[APP] Cảnh báo: Không tìm thấy Reset.png ở Control Panel")


async def run_step_response_workflow(
    interaction, log_file_path: Path, allow_multi_session: bool = True
) -> bool:
    """
    Quy trình mở file .bbl -> (chọn all nếu cho phép) -> Step Response Tool -> Y corr.
    - allow_multi_session=True  (cho /tune): hỗ trợ cả 1 và nhiều chuyến bay.
    - allow_multi_session=False (cho /tuneai): bắt buộc 1 chuyến bay; nếu >= 2 sẽ hủy và báo lỗi.
    """
    try:
        # ==== MO APP ====
        app_running = await asyncio.to_thread(is_pidtoolbox_running)

        if not app_running:
            await interaction.edit_original_response(content="Dang mo PIDtoolbox...")
            launched = await launch_pidtoolbox()
            if not launched:
                await interaction.followup.send("Khong mo duoc PIDtoolbox!")
                return False
        else:
            await interaction.edit_original_response(content="Dang focus PIDtoolbox...")

            def prepare_existing_app():
                if find_step_response_window():
                    close_step_response_window(timeout=5.0)
                main_win = find_main_window()
                if main_win:
                    maximize_and_focus_window(main_win, timeout=2.0)
                else:
                    print("[FOCUS] Khong tim thay cua so chinh PIDtoolbox")

            await asyncio.to_thread(prepare_existing_app)

        main_win = await asyncio.to_thread(find_main_window)
        plot_region = get_main_plot_region(main_win)
        before_plot_gray = await asyncio.to_thread(grab_region_gray, plot_region) if plot_region else None

        # ==== BUOC 1: CLICK OPEN FILE ====
        await interaction.edit_original_response(content="Buoc 1/7: Mo file...")
        prev_active_title = await asyncio.to_thread(
            lambda: (gw.getActiveWindow().title if gw.getActiveWindow() else "")
        )

        if not await wait_and_click("OpenFile.png", timeout=15, confidence=0.8):
            await interaction.followup.send("KHONG TIM THAY OpenFile.png. Kiem tra file assets/OpenFile.png!")
            return False

        # ==== BUOC 2: DAN DUONG DAN FILE ====
        def wait_and_paste_file_path() -> bool:
            from pywinauto import Desktop

            target_path = str(log_file_path)
            pyperclip.copy(target_path)
            end_clip = time.time() + 1.0
            while time.time() < end_clip:
                if pyperclip.paste() == target_path:
                    break
                time.sleep(0.02)

            def _get_fg_class(hwnd: int) -> str:
                buf = ctypes.create_unicode_buffer(256)
                ctypes.windll.user32.GetClassNameW(hwnd, buf, 256)
                return buf.value

            fg_hwnd = 0
            is_std_dialog = False
            end_time = time.time() + 10.0
            while time.time() < end_time:
                hwnd = ctypes.windll.user32.GetForegroundWindow()
                if hwnd:
                    if _get_fg_class(hwnd) == "#32770":
                        fg_hwnd = hwnd
                        is_std_dialog = True
                        break
                    aw = gw.getActiveWindow()
                    if aw and aw.title != prev_active_title:
                        fg_hwnd = hwnd
                        break
                time.sleep(0.05)

            if is_std_dialog and fg_hwnd:
                try:
                    dlg = Desktop(backend="win32").window(handle=fg_hwnd)
                    file_box = dlg.child_window(control_id=1148)
                    if file_box.exists(timeout=0.5):
                        edit_ctrl = file_box.child_window(class_name="Edit")
                        if edit_ctrl.exists(timeout=0.3):
                            edit_ctrl.set_focus()
                            pyautogui.hotkey("ctrl", "a")
                            pyautogui.hotkey("ctrl", "v")
                            paste_end = time.time() + 1.0
                            while time.time() < paste_end:
                                if log_file_path.name in (edit_ctrl.window_text() or ""):
                                    break
                                time.sleep(0.03)
                            pyautogui.press("enter")
                            return True
                except Exception as e:
                    print(f"[WORKFLOW] Loi thao tac control_id 1148: {e}")

            time.sleep(0.15)
            pyautogui.hotkey("ctrl", "a")
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.1)
            pyautogui.press("enter")
            return False

        await interaction.edit_original_response(content="Buoc 2/7: Nhap duong dan file...")
        pasted_ok = await asyncio.to_thread(wait_and_paste_file_path)
        print(f"[WORKFLOW] Pasted file path ({'verified Edit' if pasted_ok else 'fallback'}): {log_file_path}")

        # ==== BUOC 3: CHO SELECT ALL HOAC BIEU DO LOAD XONG ====
        await interaction.edit_original_response(content="Buoc 3/7: Dang tai du lieu log...")

        load_state = await wait_for_select_all_or_chart(main_win, before_gray=before_plot_gray, timeout=60)

        if load_state == "select_all":
            if not allow_multi_session:
                print("[WORKFLOW] Multi-session detected in /tuneai -> cancelling")
                if not await wait_and_click("Cancel.png", timeout=3, confidence=0.8):
                    await asyncio.to_thread(pyautogui.press, "esc")
                await interaction.edit_original_response(content="❌ File có nhiều hơn 1 chuyến bay.")
                await interaction.followup.send("❌ Vui lòng chỉ thực hiện 1 chuyến bay")
                return False

            await interaction.edit_original_response(content="Buoc 3/7: Phat hien nhieu chuyen bay, dang chon tat ca...")
            if not await wait_and_click("SelectAll.png", timeout=5, confidence=0.8):
                await interaction.followup.send("KHONG CLICK DUOC SelectAll.png!")
                return False

            if not await wait_and_click("Ok.png", timeout=10, confidence=0.8):
                await interaction.followup.send("KHONG TIM THAY Ok.png sau SelectAll!")
                return False

            await interaction.edit_original_response(content="Buoc 3.5/7: Cho app load xong bieu do...")
            chart_ready = await wait_for_chart_ready(main_win, before_gray=before_plot_gray, timeout=60)
            if not chart_ready:
                await interaction.followup.send("❌ Timeout chờ biểu đồ load xong sau khi chọn Select All!")
                return False
        elif load_state == "chart_ready":
            print("[WORKFLOW] 1 session - Bieu do da load xong")
        else:
            await interaction.followup.send("❌ Timeout chờ bảng chọn file hoặc biểu đồ xuất hiện!")
            return False

        # ==== BUOC 4: CLICK STEP_RESP_TOOL & MAXIMIZE ====
        await interaction.edit_original_response(content="Buoc 4/7: Mo Step Response Tool...")

        if not await wait_and_click("StepRespTool.png", timeout=10, confidence=0.8):
            await interaction.followup.send("KHONG TIM THAY StepRespTool.png!")
            return False

        def wait_and_maximize_step():
            step_win = wait_for_window(find_step_response_window, timeout=20.0, poll_interval=0.2)
            if not step_win:
                print("[APP] WARNING: Timeout 20s không tìm thấy cửa sổ 'Step Response'")
                return None
            maximize_and_focus_window(step_win, timeout=2.0)
            return find_step_response_window() or step_win

        step_win = await asyncio.to_thread(wait_and_maximize_step)
        if not step_win:
            await interaction.followup.send("❌ Không tìm thấy cửa sổ Step Response Tool!")
            return False

        # ==== BUOC 5: CLICK VAO BANG CHON FILE -> CTRL+A ====
        await interaction.edit_original_response(content="Buoc 5/7: Chon tat ca file...")

        def select_all_files_in_list():
            list_x = step_win.left + int(step_win.width * 0.938)
            list_y = step_win.top + int(step_win.height * 0.18)
            pyautogui.click(list_x, list_y)
            pyautogui.hotkey("ctrl", "a")
            print(f"[WORKFLOW] Clicked file list at ({list_x}, {list_y}) and pressed Ctrl+A")

        await asyncio.to_thread(select_all_files_in_list)

        # ==== BUOC 6: CLICK Y_CORR_D (OPTIONAL) ====
        await interaction.edit_original_response(content="Buoc 6/7: Kiem tra y_corr_d...")

        if await wait_and_click("Y corr d.png", timeout=3, confidence=0.8):
            print("[WORKFLOW] Clicked Y corr d.png")
        else:
            print("[WORKFLOW] No Y corr d.png - Skipping")

        # ==== BUOC 7: KIEM TRA CANH BAO FF & CHO BIEU DO VE XONG ====
        await interaction.edit_original_response(content="Buoc 7/7: Cho bieu do load...")
        print("[WORKFLOW] Waiting for Step Response chart (or Feedforward Warning)...")

        step_chart_region = get_step_chart_region(step_win)

        def wait_step_chart_or_ff_warning() -> str:
            end_time = time.time() + 45.0
            last_gray = None
            stable_since = None
            with mss.MSS() as sct:
                monitor = step_chart_region if step_chart_region else sct.monitors[1]
                while time.time() < end_time:
                    if find_feedforward_warning_window():
                        return "ff_warning"

                    shot = sct.grab(monitor)
                    bgra = np.asarray(shot)
                    current_gray = cv2.cvtColor(bgra, cv2.COLOR_BGRA2GRAY)

                    # Bắt buộc biểu đồ phải thực sự đã vẽ lên (không còn nền xám trống std <= 8.0)
                    has_chart = float(np.std(current_gray)) > 8.0
                    if not has_chart:
                        last_gray = current_gray
                        stable_since = None
                        time.sleep(0.25)
                        continue

                    if last_gray is not None and last_gray.shape == current_gray.shape:
                        if np.array_equal(current_gray, last_gray):
                            if stable_since is None:
                                stable_since = time.time()
                            elif time.time() - stable_since >= 1.0:
                                return "ready"
                        else:
                            stable_since = None
                    last_gray = current_gray
                    time.sleep(0.25)
            return "timeout"

        step_status = await asyncio.to_thread(wait_step_chart_or_ff_warning)

        if step_status == "ff_warning" or await asyncio.to_thread(find_feedforward_warning_window):
            print("[WORKFLOW] Detected Feedforward Warning (FF > 0)")
            await asyncio.to_thread(dismiss_feedforward_warning, 3.0)
            await interaction.edit_original_response(content="⚠️ Phát hiện FF > 0!")
            await interaction.followup.send("⚠️ Kéo FF về 0 rồi thực hiện tune lại")
            return False

        if step_status == "timeout":
            print("[CHART] Warning: Timeout 45s chờ biểu đồ, thử chụp trạng thái hiện tại")
        else:
            print("[CHART] Chart rendering complete")

        await interaction.edit_original_response(content="Hoan thanh quy trinh RPA!")
        return True

    except Exception as e:
        await interaction.followup.send(f"Loi RPA: {e}")
        return False
