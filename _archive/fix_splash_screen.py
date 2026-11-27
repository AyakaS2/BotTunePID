#!/usr/bin/env python3
"""
Fix splash screen issue - 3 steps:
1. Simplify launch_pidtoolbox() - Just subprocess + sleep(5)
2. Remove step 1 (close_dialog) in workflow
3. Update AI prompt to avoid clicking X button
"""

with open('bot.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("Starting fixes...\n")

# ============================================================
# FIX 1: Simplify launch_pidtoolbox() function
# ============================================================
print("[1/3] Fixing launch_pidtoolbox()...")

start_line = None
end_line = None

for i, line in enumerate(lines):
    if 'async def launch_pidtoolbox():' in line:
        start_line = i
    elif start_line is not None and 'def is_pidtoolbox_running' in line:
        end_line = i
        break

if start_line and end_line:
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
    lines = lines[:start_line] + [new_function] + lines[end_line:]
    print(f"   ✅ Replaced lines {start_line+1}-{end_line}")
else:
    print(f"   ❌ NOT FOUND (start: {start_line}, end: {end_line})")

# ============================================================
# FIX 2: Remove step 1 (close_dialog) in workflow
# ============================================================
print("\n[2/3] Removing step 1 (close_dialog)...")

# Tìm đoạn code close_dialog
start_step1 = None
end_step1 = None

for i, line in enumerate(lines):
    if '# Bước 1: Close welcome dialog' in line:
        start_step1 = i
    elif start_step1 is not None and '# Bước 2: Open File' in line:
        end_step1 = i
        break

if start_step1 and end_step1:
    # Xóa toàn bộ bước 1 (bao gồm cả await asyncio.sleep(1))
    # Nhưng giữ lại comment "# Bước 2"
    lines_to_keep = [line for j, line in enumerate(lines) if not (start_step1 <= j < end_step1)]

    # Inject lại comment "Bước 2" (đổi thành "Bước 1")
    for i, line in enumerate(lines_to_keep):
        if '# Bước 2: Open File' in line:
            lines_to_keep[i] = line.replace('# Bước 2:', '# Bước 1:')
        elif '# Bước 3:' in line:
            lines_to_keep[i] = line.replace('# Bước 3:', '# Bước 2:')
        elif '# Bước 4:' in line:
            lines_to_keep[i] = line.replace('# Bước 4:', '# Bước 3:')
        elif '# Bước 5:' in line:
            lines_to_keep[i] = line.replace('# Bước 5:', '# Bước 4:')
        elif '# Bước 6:' in line:
            lines_to_keep[i] = line.replace('# Bước 6:', '# Bước 5:')
        elif '# Bước 7:' in line:
            lines_to_keep[i] = line.replace('# Bước 7:', '# Bước 6:')
        elif '# Bước 8:' in line:
            lines_to_keep[i] = line.replace('# Bước 8:', '# Bước 7:')
        elif '# Bước 9:' in line:
            lines_to_keep[i] = line.replace('# Bước 9:', '# Bước 8:')
        elif '# Bước 10:' in line:
            lines_to_keep[i] = line.replace('# Bước 10:', '# Bước 9:')
        elif '# Bước 11:' in line:
            lines_to_keep[i] = line.replace('# Bước 11:', '# Bước 10:')

    lines = lines_to_keep
    print(f"   ✅ Removed lines {start_step1+1}-{end_step1} and renumbered steps")
else:
    print(f"   ❌ NOT FOUND (start: {start_step1}, end: {end_step1})")

# ============================================================
# FIX 3: Update AI prompt to avoid X button
# ============================================================
print("\n[3/3] Updating AI prompt to avoid clicking X button...")

for i, line in enumerate(lines):
    if 'prompt = f"""Tìm {description}. Chỉ trả về duy nhất chuỗi JSON' in line:
        # Tìm thấy dòng prompt
        old_prompt = line
        new_prompt = '        prompt = f"""Tìm {description}. TUYỆT ĐỐI KHÔNG click vào nút X (Close) hoặc nút thu nhỏ (Minimize) ở góc cửa sổ. Chỉ trả về duy nhất chuỗi JSON định dạng: {{"x_pct": 0.5, "y_pct": 0.5}}. Tuyệt đối không giải thích, không viết thêm chữ."""\n'
        lines[i] = new_prompt
        print(f"   ✅ Updated AI prompt at line {i+1}")
        break
else:
    print("   ❌ AI prompt line NOT FOUND")

# ============================================================
# Save file
# ============================================================
print("\nSaving bot.py...")
with open('bot.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("\nALL FIXES APPLIED!\n")
print("Summary:")
print("  1. launch_pidtoolbox() - Simplified to subprocess + sleep(5)")
print("  2. Removed step 1 (close_dialog) - Splash screen bien mat tu dong")
print("  3. AI prompt updated - TUYET DOI KHONG click nut X")
print("\nNext: Run bot and test with /tune")
