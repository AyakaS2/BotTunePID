# Hướng dẫn chụp ảnh Template cho Image Recognition

## Tổng quan

Bot sử dụng **pyautogui.locateOnScreen()** để tìm các nút trên màn hình. Bạn cần cung cấp ảnh mẫu (template) của từng nút.

## Các file cần chụp

### 1. OpenFile.png
**Mô tả:** Nút "Open File" hoặc biểu tượng mở file trên thanh công cụ của PIDtoolbox

**Cách chụp:**
1. Mở PIDtoolbox
2. Windows Key + Shift + S (Snipping Tool)
3. Chụp chỉ biểu tượng/nút "Open File"
4. Lưu vào `assets/OpenFile.png`

**Lưu ý:** Chỉ chụp phần icon/text của nút, không chụp cả thanh công cụ

---

### 2. SelectAll.png
**Mô tả:** Nút "Select All" trong hộp thoại chọn file

**Cách chụp:**
1. Mở PIDtoolbox → Click Open File
2. Hộp thoại chọn file sẽ hiện ra
3. Tìm nút "Select All" (thường ở dưới danh sách file)
4. Chụp chỉ nút đó
5. Lưu vào `assets/SelectAll.png`

**Tip:** Nếu không có nút "Select All", bạn có thể bỏ qua bước này và xóa dòng code liên quan trong bot.py

---

### 3. Ok.png
**Mô tả:** Nút "OK" trong hộp thoại chọn file

**Cách chụp:**
1. Trong hộp thoại chọn file (sau khi mở Open File)
2. Tìm nút "OK" (thường ở góc dưới bên phải)
3. Chụp chỉ nút OK
4. Lưu vào `assets/Ok.png`

**Lưu ý:** Đảm bảo nút không đang bị hover (đổi màu)

---

### 4. StepRespTool.png
**Mô tả:** Nút "Step Response Tool" trên thanh công cụ hoặc menu

**Cách chụp:**
1. Mở PIDtoolbox
2. Tìm nút "Step Response Tool" (có thể là icon hoặc text)
3. Chụp phần đó
4. Lưu vào `assets/StepRespTool.png`

**Tip:** Nếu là menu dropdown, hãy chụp mục menu chứ không phải nút mở menu

---

### 5. Y corr d.png
**Mô tả:** Checkbox "Y corr d" (Y correction) trong cửa sổ Step Response Tool

**Cách chụp:**
1. Mở Step Response Tool thủ công
2. Tìm checkbox "Y corr d" (thường ở bảng điều khiển bên phải hoặc trên)
3. Chụp cả checkbox và text "Y corr d"
4. Lưu vào `assets/Y corr d.png`

**Lưu ý:** Chụp khi checkbox **chưa được tick** (trạng thái OFF)

---

## Quy tắc chung khi chụp

### ✅ NÊN:
- Chụp sắc nét, rõ ràng
- Chụp đủ sáng (không quá tối/quá sáng)
- Chỉ chụp phần cần thiết (nút/checkbox/text)
- Chụp ở độ phân giải mà bạn sẽ chạy bot
- Lưu ở định dạng PNG để giữ chất lượng

### ❌ KHÔNG NÊN:
- Chụp khi con trỏ chuột đang hover
- Chụp khi nút đang được focus (viền xanh/highlight)
- Chụp quá to hoặc quá nhỏ
- Chụp mờ, bị nhiễu
- Chụp khi cửa sổ bị che khuất một phần

---

## Kiểm tra ảnh đã chụp

### Test thủ công với Python:

```python
import pyautogui

# Test xem có tìm thấy ảnh không
location = pyautogui.locateOnScreen("assets/OpenFile.png", confidence=0.8)

if location:
    print(f"Tìm thấy tại: {location}")
    # Click vào để test
    center = pyautogui.center(location)
    # pyautogui.click(center)  # Uncomment để test click
else:
    print("Không tìm thấy ảnh trên màn hình")
```

### Thử với độ tin cậy khác nhau:

```python
for conf in [0.9, 0.8, 0.7, 0.6]:
    location = pyautogui.locateOnScreen("assets/OpenFile.png", confidence=conf)
    print(f"Confidence {conf}: {location}")
```

---

## Xử lý khi không tìm thấy ảnh

### Giảm độ tin cậy (confidence):

Trong `bot.py`, sửa:

```python
found = await wait_and_click("OpenFile.png", timeout=20, confidence=0.8)
```

Thành:

```python
found = await wait_and_click("OpenFile.png", timeout=20, confidence=0.7)
```

Hoặc thậm chí `0.6` nếu vẫn không được.

### Chụp lại ảnh:

- Đảm bảo cùng độ phân giải
- Đảm bảo cùng theme/zoom level của app
- Chụp lại trên chính máy sẽ chạy bot

### Kiểm tra tên file:

- Phân biệt hoa thường: `OpenFile.png` ≠ `openfile.png`
- Đảm bảo đúng extension: `.png` chứ không phải `.PNG` hoặc `.jpg`

---

## Cấu trúc thư mục mẫu

```
BotTunePid/
├── assets/
│   ├── OpenFile.png       ← Nút Open File
│   ├── SelectAll.png      ← Nút Select All
│   ├── Ok.png             ← Nút OK
│   ├── StepRespTool.png   ← Nút Step Response Tool
│   └── Y corr d.png       ← Checkbox Y corr d
├── venv/
├── bot.py
├── requirements.txt
├── .env
└── README.md
```

---

## Ví dụ kích thước ảnh

- **Nút nhỏ:** 50x30 pixels
- **Nút vừa:** 100x50 pixels
- **Checkbox + text:** 150x30 pixels

Không cần chụp quá to, chỉ cần đủ để nhận diện được.

---

## Tips nâng cao

### 1. Chụp nhiều biến thể

Nếu nút có thể có nhiều trạng thái (hover, normal, focus), hãy chụp trạng thái **normal** (không tương tác).

### 2. Sử dụng All Matches (nâng cao)

Nếu muốn tìm tất cả các nút giống nhau:

```python
locations = list(pyautogui.locateAllOnScreen("assets/OpenFile.png", confidence=0.8))
print(f"Tìm thấy {len(locations)} nút")
```

### 3. Chụp với màu nền khác

Nếu app có theme sáng/tối, hãy chụp theo theme bạn dùng khi chạy bot.

---

## Xong rồi!

Sau khi chụp đủ 5 ảnh, chạy bot và kiểm tra xem có tìm thấy không. Nếu bot báo "Không tìm thấy nút X", hãy chụp lại ảnh đó theo đúng hướng dẫn trên.

**Chúc may mắn! 🚀**
