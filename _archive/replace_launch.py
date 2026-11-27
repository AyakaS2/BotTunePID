with open('bot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find và thay thế phần while loop bằng sleep(5)
old_wait_logic = '''        # 4. Đợi cửa sổ xuất hiện (vòng lặp while, không sleep cố định)
        timeout = 30  # Timeout tối đa 30 giây
        start_time = time.time()
        check_interval = 0.5  # Kiểm tra mỗi 0.5 giây

        while time.time() - start_time < timeout:
            try:
                # Thử kết nối với cửa sổ
                app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=1)
                window = app.top_window()

                # Kiểm tra cửa sổ có tồn tại thật không
                if window.exists():
                    elapsed = time.time() - start_time
                    print(f"[APP] Window appeared after {elapsed:.1f}s")

                    # Maximize và focus
                    window.maximize()
                    window.set_focus()
                    time.sleep(0.5)

                    return app
            except Exception:
                # Chưa thấy cửa sổ, chờ thêm
                pass

            time.sleep(check_interval)

        # 5. Timeout - Không thấy cửa sổ sau 30s
        print(f"[APP] ERROR: Window did not appear after {timeout}s")
        return None'''

new_wait_logic = '''        # 4. Chờ 5 giây cho app load xong và splash screen biến mất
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
            return None'''

if old_wait_logic in content:
    content = content.replace(old_wait_logic, new_wait_logic)
    print("OK: Replaced wait logic")
else:
    print("ERROR: Pattern not found")
    exit(1)

# Fix docstring
old_doc = '''    Mở PIDtoolbox an toàn với kiểm tra process

    FIXED:
    - Kiểm tra và kill process cũ trước khi mở
    - Chờ 2 giây sau khi kill
    - Dùng vòng lặp while với pywinauto để đợi cửa sổ xuất hiện (timeout 30s)
    - Không dùng time.sleep cố định'''

new_doc = '''    Mở PIDtoolbox đơn giản và đáng tin cậy

    FIXED v4.1:
    - Kill process cũ
    - Khởi động app
    - Chờ 5 giây cho splash screen biến mật tự động
    - KHÔNG tìm close_dialog.png (tránh click nhầm nút X)'''

if old_doc in content:
    content = content.replace(old_doc, new_doc)
    print("OK: Replaced docstring")
else:
    print("WARN: Docstring not found (may be already updated)")

# Save
with open('bot.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("DONE!")
