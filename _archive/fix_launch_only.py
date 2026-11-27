#!/usr/bin/env python3
"""Only fix launch_pidtoolbox() function"""

with open('bot.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find function boundaries
start = None
end = None
for i, line in enumerate(lines):
    if 'async def launch_pidtoolbox():' in line:
        start = i
    elif start is not None and 'def is_pidtoolbox_running' in line:
        end = i
        break

if not start or not end:
    print(f"ERROR: Cannot find function (start={start}, end={end})")
    exit(1)

print(f"Found function at lines {start+1} to {end}")

# New function
new_function = '''async def launch_pidtoolbox():
    """
    Mở PIDtoolbox đơn giản và đáng tin cậy

    FIXED v4.1:
    - Kill process cũ
    - Khởi động app
    - Chờ 5 giây cho splash screen biến mật tự động
    - KHÔNG tìm close_dialog.png (tránh click nhầm nút X)
    """
    def _launch():
        import subprocess
        import time
        import psutil

        # 1. Kiểm tra và kill process PIDtoolboxPro.exe cũ
        print("[APP] Checking for running PIDtoolbox processes...")
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] and 'PIDtoolbox' in proc.info['name']:
                    print(f"[APP] Found running process: {proc.info['name']} (PID: {proc.info['pid']})")
                    print(f"[APP] Killing process...")
                    proc.kill()
                    time.sleep(2)  # Chờ process tắt hẳn
                    print(f"[APP] Process killed")
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass

        # 2. Kiểm tra bằng pywinauto xem còn cửa sổ nào không
        try:
            app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=1)
            print("[APP] Found window, closing...")
            app.kill()
            time.sleep(2)
        except Exception:
            print("[APP] No existing window found")

        # 3. Khởi động app mới
        print("[APP] Launching PIDtoolbox...")
        subprocess.Popen([PIDTOOLBOX_PATH])

        # 4. Chờ 5 giây cho app load xong và splash screen biến mất
        print("[APP] Waiting 5 seconds for app to load and splash screen to disappear...")
        time.sleep(5)

        # 5. Focus và maximize
        try:
            app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=10)
            window = app.top_window()
            window.maximize()
            window.set_focus()
            time.sleep(0.5)
            print("[APP] App ready!")
            return app
        except Exception as e:
            print(f"[APP] ERROR: Cannot connect to window: {e}")
            return None

    return await asyncio.to_thread(_launch)


'''

# Replace
lines = lines[:start] + [new_function] + lines[end:]

# Save
with open('bot.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print(f"DONE: Replaced lines {start+1}-{end} with new function")
