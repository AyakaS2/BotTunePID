# 🐛 Bugfix - Sửa lỗi nhập đường dẫn file

## Vấn đề

Khi bot chạy đến bước 5 (Nhập đường dẫn file), `pyautogui.write()` **không thể gõ đúng đường dẫn file** có ký tự đặc biệt như:
- Dấu gạch dưới `_`
- Dấu chấm `.`
- Backslash `\`

Nguyên nhân: `pyautogui.write()` gõ từng ký tự một, và trên Windows có thể bị lỗi với ký tự đặc biệt.

### Triệu chứng:
- Bot chỉ gõ được `C:\rea_logs` (đường dẫn thư mục)
- Không gõ được tên file phía sau (ví dụ: `C:\rea_logs\my_log_file.bbl`)

---

## Giải pháp

Thay thế `pyautogui.write()` bằng **phương pháp Clipboard**:

### Trước (Lỗi):
```python
file_path_str = f'"{str(file_path.parent)}"'
pyautogui.write(file_path_str, interval=0.05)
pyautogui.press('enter')
```

### Sau (Đã sửa):
```python
# Sử dụng Clipboard
file_path_str = str(file_path)  # Đường dẫn đầy đủ
pyperclip.copy(file_path_str)

time.sleep(0.5)

# Dán bằng Ctrl+V
pyautogui.hotkey('ctrl', 'v')

time.sleep(0.5)
pyautogui.press('enter')
```

---

## Thay đổi trong code

### 1. Thêm thư viện pyperclip

**File: `requirements.txt`**
```diff
  openai>=1.12.0
  python-dotenv>=1.0.0
+ pyperclip>=1.8.2
```

### 2. Import pyperclip

**File: `bot.py`**
```diff
  import pyautogui
+ import pyperclip
  import mss
```

### 3. Sửa hàm nhập đường dẫn

**File: `bot.py` - Bước 5**
```python
def type_file_path():
    import time
    time.sleep(0.5)
    
    # Sử dụng Clipboard thay vì pyautogui.write()
    file_path_str = str(file_path)  # Đường dẫn đầy đủ đến file .bbl
    pyperclip.copy(file_path_str)
    
    time.sleep(0.5)
    
    # Dán đường dẫn bằng Ctrl+V
    pyautogui.hotkey('ctrl', 'v')
    
    time.sleep(0.5)
    pyautogui.press('enter')
```

---

## Lợi ích

✅ **Đáng tin cậy hơn**: Clipboard không bị lỗi với ký tự đặc biệt  
✅ **Nhanh hơn**: Không cần gõ từng ký tự  
✅ **An toàn hơn**: Không bị lỗi timing trên Windows  
✅ **Tương thích tốt**: Hoạt động với mọi đường dẫn file

---

## Cài đặt

Nếu chưa có thư viện pyperclip:

```powershell
.\venv\Scripts\Activate
pip install pyperclip
```

Hoặc cài từ requirements.txt:

```powershell
pip install -r requirements.txt
```

---

## Test

Chạy test để đảm bảo pyperclip hoạt động:

```python
import pyperclip

# Test copy
pyperclip.copy("C:\\rea_logs\\test_file_123.bbl")

# Test paste
print(pyperclip.paste())
# Kết quả: C:\rea_logs\test_file_123.bbl
```

---

## Lưu ý

- **pyperclip** yêu cầu Windows có clipboard hoạt động
- Nếu chạy qua RDP/Remote Desktop, đảm bảo clipboard redirection được bật
- Trên Linux/macOS, pyperclip có thể cần cài thêm `xclip` hoặc `xsel`

---

## Kết quả

Sau khi sửa, bot sẽ:
1. Copy đường dẫn file đầy đủ vào clipboard
2. Dán vào hộp thoại bằng Ctrl+V
3. Nhấn Enter

**Không còn bị lỗi gõ ký tự đặc biệt!** ✅

---

**Ngày sửa:** 2026-10-27  
**Phiên bản:** 2.0.1  
**Bug ID:** #001-clipboard-fix
