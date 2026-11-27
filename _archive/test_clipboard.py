"""
Script test để kiểm tra pyperclip hoạt động đúng không.

Cách dùng:
    python test_clipboard.py
"""

import pyperclip
import time

print("=" * 60)
print("TEST PYPERCLIP - Kiểm tra Clipboard")
print("=" * 60)
print()

# Test 1: Copy text đơn giản
print("Test 1: Copy text đơn giản")
test_text = "Hello, World!"
pyperclip.copy(test_text)
time.sleep(0.2)
result = pyperclip.paste()

if result == test_text:
    print(f"   ✅ Copy/Paste thành công: '{result}'")
else:
    print(f"   ❌ Lỗi: Mong đợi '{test_text}', nhận được '{result}'")

print()

# Test 2: Copy đường dẫn file với ký tự đặc biệt
print("Test 2: Copy đường dẫn file (có ký tự đặc biệt)")
test_path = r"C:\rea_logs\my_log_file_123.bbl"
pyperclip.copy(test_path)
time.sleep(0.2)
result = pyperclip.paste()

if result == test_path:
    print(f"   ✅ Copy/Paste đường dẫn thành công:")
    print(f"      {result}")
else:
    print(f"   ❌ Lỗi: Mong đợi '{test_path}', nhận được '{result}'")

print()

# Test 3: Copy đường dẫn với dấu gạch dưới
print("Test 3: Copy đường dẫn phức tạp (_, ., \\)")
test_path_complex = r"C:\Users\kboys\Documents\BotTunePid\test_file_2024.10.27_v2.bbl"
pyperclip.copy(test_path_complex)
time.sleep(0.2)
result = pyperclip.paste()

if result == test_path_complex:
    print(f"   ✅ Copy/Paste đường dẫn phức tạp thành công:")
    print(f"      {result}")
else:
    print(f"   ❌ Lỗi: Mong đợi '{test_path_complex}', nhận được '{result}'")

print()

# Test 4: Copy Unicode
print("Test 4: Copy text Unicode (tiếng Việt)")
test_unicode = "Đây là file .bbl của tôi"
pyperclip.copy(test_unicode)
time.sleep(0.2)
result = pyperclip.paste()

if result == test_unicode:
    print(f"   ✅ Copy/Paste Unicode thành công: '{result}'")
else:
    print(f"   ❌ Lỗi: Mong đợi '{test_unicode}', nhận được '{result}'")

print()

# Tổng kết
print("=" * 60)
print("KẾT LUẬN")
print("=" * 60)
print()
print("Nếu tất cả test đều ✅, pyperclip hoạt động bình thường!")
print("Bot sẽ có thể dán đường dẫn file vào hộp thoại Open File.")
print()
print("Nếu có bất kỳ test nào ❌:")
print("  - Kiểm tra pyperclip đã được cài đặt: pip install pyperclip")
print("  - Kiểm tra clipboard của Windows hoạt động")
print("  - Nếu chạy qua RDP, bật clipboard redirection")
print()
