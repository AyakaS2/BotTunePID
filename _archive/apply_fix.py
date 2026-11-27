#!/usr/bin/env python3
"""Script để apply fix cho hàm ask_ai_for_coordinates"""

# Đọc file bot.py
with open('bot.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Đọc hàm mới
with open('ai_vision_fix.py', 'r', encoding='utf-8') as f:
    new_function = f.read()

# Tìm vị trí bắt đầu và kết thúc hàm ask_ai_for_coordinates
start_line = None
end_line = None

for i, line in enumerate(lines):
    if line.strip().startswith('async def ask_ai_for_coordinates'):
        start_line = i
    elif start_line is not None and (
        line.strip().startswith('async def ') or
        line.strip().startswith('@bot.')
    ):
        end_line = i
        break

if start_line is not None and end_line is not None:
    print(f"Tìm thấy hàm từ dòng {start_line+1} đến {end_line}")

    # Thay thế
    new_lines = lines[:start_line] + [new_function + '\n\n\n'] + lines[end_line:]

    # Ghi lại file
    with open('bot.py', 'w', encoding='utf-8') as f:
        f.writelines(new_lines)

    print("✅ Đã apply fix thành công!")
else:
    print("❌ Không tìm thấy hàm")
