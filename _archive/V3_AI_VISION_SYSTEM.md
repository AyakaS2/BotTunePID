# 🚀 Version 3.0.0 - AI Vision Fallback System

## 🎯 Tổng quan

**Đập đi xây lại toàn bộ** logic tương tác GUI với hệ thống **AI Vision Fallback** cực kỳ robust. Bot giờ đây:

- ✅ **Không bao giờ crash** khi không tìm thấy ảnh
- ✅ **Tự động retry** với nhiều phương pháp
- ✅ **Dùng AI Vision** như fallback cuối cùng
- ✅ **Báo lỗi chi tiết** với screenshot khi thất bại hoàn toàn
- ✅ **Lệnh !click_ai** để điều khiển bất kỳ element nào

---

## 🏗️ Kiến trúc mới

### 1. Core Functions

#### `wait_and_click(image_name, timeout=15, confidence=0.8)`

**Tìm và click ảnh với Image Recognition.**

**Flow:**
1. Chờ 1.5 giây đầu tiên
2. Lặp tìm ảnh mỗi 0.5 giây
3. Nếu thấy → Click và return `True`
4. Nếu hết timeout → Return `False` (KHÔNG raise Exception)

**Cải tiến:**
- ✅ Robust: Không bao giờ crash
- ✅ Timeout linh hoạt
- ✅ Log chi tiết

```python
found = await wait_and_click("OpenFile.png", timeout=15)
if found:
    print("Thành công!")
else:
    print("Không tìm thấy, nhưng không crash")
```

---

#### `ask_ai_for_coordinates(description)`

**Dùng AI Vision để tìm và click element.**

**Flow:**
1. Chụp màn hình
2. Gửi cho OpenAI Vision với prompt:
   ```
   Tìm [description] trên màn hình.
   Trả về JSON: {"x": 123, "y": 456}
   Nếu không thấy: {"error": "not_found"}
   ```
3. Parse JSON response
4. Click vào tọa độ (x, y)
5. Return `{"success": True/False, ...}`

**Prompt ví dụ:**
```python
result = await ask_ai_for_coordinates("nút Open File trên thanh công cụ")

if result["success"]:
    print(f"Đã click vào ({result['x']}, {result['y']})")
else:
    print(f"Lỗi: {result['message']}")
```

---

#### `robust_action_step(ctx, step_name, image_name, ai_description, previous_image_name=None)`

**Hàm Fallback VẼT CẠN - Đảm bảo thành công với mọi giá.**

**5-Step Fallback Strategy:**

```
┌─────────────────────────────────────────┐
│ BƯỚC 1: Image Recognition               │
│ wait_and_click(image_name)              │
└────────────┬────────────────────────────┘
             │
          Success?
             │
        ┌────┴────┐
       YES       NO
        │         │
        ├─────────┤
        │    BƯỚC 2: Retry
        │    Click lại nút trước (previous_image)
        │    Chờ 1.5s
        │         │
        │    BƯỚC 3: Image Recognition (lần 2)
        │    wait_and_click(image_name)
        │         │
        │      Success?
        │         │
        │    ┌────┴────┐
        │   YES       NO
        │    │         │
        └────┼─────────┤
             │    BƯỚC 4: AI Vision Fallback
             │    ask_ai_for_coordinates(ai_description)
             │         │
             │      Success?
             │         │
             │    ┌────┴────┐
             │   YES       NO
             │    │         │
             └────┼─────────┤
                  │    BƯỚC 5: Chụp ảnh báo lỗi
                  │    Screenshot + Gửi Discord
                  │    Return FALSE
                  │
             ✅ SUCCESS
```

**Ví dụ sử dụng:**

```python
success = await robust_action_step(
    ctx=ctx,
    step_name="[3/11] Mở hộp thoại",
    image_name="OpenFile.png",
    ai_description="nút Open File trên thanh công cụ",
    previous_image_name="MenuFile.png",  # Optional
    status_msg=status_msg
)

if success:
    # Tiếp tục bước tiếp theo
else:
    # Bot đã gửi screenshot lỗi lên Discord
    return
```

---

## 📋 Luồng RPA mới (11 bước)

### Bước 1-2: Tải file và mở app
- Giống cũ, không đổi

### Bước 3: Mở hộp thoại (ROBUST)
```python
success = await robust_action_step(
    ctx=ctx,
    step_name="[3/11] Mở hộp thoại",
    image_name="OpenFile.png",
    ai_description="nút Open File trên thanh công cụ",
    status_msg=status_msg
)
```

**Nếu Image Recognition thất bại:**
1. Retry với previous_image (nếu có)
2. Dùng AI Vision tìm "nút Open File"
3. Click vào tọa độ AI trả về
4. Nếu vẫn fail → Screenshot + báo lỗi

### Bước 4: Nhập đường dẫn
- Dùng Clipboard (giống cũ)

### Bước 5-6: Chọn Session
- Dùng `wait_and_click` đơn giản
- Tự động bỏ qua nếu file 1 session

### Bước 7: Mở Step Response Tool (ROBUST)
```python
success = await robust_action_step(
    ctx=ctx,
    step_name="[7/11] Mở Step Response Tool",
    image_name="StepRespTool.png",
    ai_description="nút Step Response Tool trên thanh công cụ",
    status_msg=status_msg
)
```

### Bước 8: Phóng to cửa sổ
- Dùng pywinauto (giống cũ)

### Bước 9: Chọn file (AI ONLY)
```python
result = await ask_ai_for_coordinates(
    "Ô danh sách chứa tên các file bên dưới dòng chữ 'select files (max 10)'"
)

if result["success"]:
    # Click vào danh sách
    # Ctrl + A để bôi đen
```

**Lý do dùng AI:**
- Vị trí danh sách file thay đổi
- Không có ảnh template cố định
- AI tìm chính xác hơn

### Bước 10: Bật Y Corr
- Chỉ dùng `wait_and_click` (không cần AI)
- Nếu không thấy → Đã bật sẵn

### Bước 11: Chụp ảnh kết quả
- Screenshot toàn màn hình
- Gửi lên Discord

---

## 🆕 Lệnh mới: !click_ai

### Cú pháp:
```
!click_ai <mô tả element>
```

### Ví dụ:
```
!click_ai nút Run màu xám
!click_ai checkbox bên cạnh dòng chữ Enable Filter
!click_ai ô input có placeholder "Enter your name"
```

### Flow:
1. Nhận mô tả từ user
2. Gọi `ask_ai_for_coordinates(description)`
3. Click vào tọa độ AI trả về
4. Chờ 3 giây
5. Chụp ảnh xác nhận
6. Gửi lên Discord

### Use case:
- Debug: Kiểm tra AI có tìm đúng không
- Thử nghiệm: Click vào element mới chưa có ảnh template
- Tương tác nhanh: Không cần chụp ảnh template

---

## 🔄 So sánh với Version cũ

| Tính năng | v2.0.3 | v3.0.0 |
|-----------|--------|--------|
| **Image Recognition** | ✅ | ✅ |
| **AI Vision** | ❌ | ✅ |
| **Fallback Strategy** | ❌ | ✅ (5 bước) |
| **Retry logic** | Đơn giản | Thông minh |
| **Báo lỗi** | Text only | Screenshot + Text |
| **Crash khi không tìm thấy ảnh** | ⚠️ Có thể | ✅ Không bao giờ |
| **Lệnh !click_ai** | ❌ | ✅ |
| **Chọn file** | Tọa độ cố định | AI tìm động |

---

## 🎯 Tại sao dùng AI Vision?

### 1. Fallback cuối cùng
Khi Image Recognition thất bại (ảnh template không khớp), AI có thể:
- Hiểu ngữ nghĩa: "nút Open File"
- Tìm theo màu sắc, vị trí
- Nhận diện text trên nút

### 2. Linh hoạt hơn
- Không cần chụp ảnh template cho mọi element
- Giao diện thay đổi → AI vẫn tìm được
- Zoom, theme khác → AI vẫn hoạt động

### 3. Debug dễ dàng
- Lệnh `!click_ai` giúp test nhanh
- Không cần deploy lại bot
- Screenshot xác nhận

---

## 📊 Chi phí AI

### Ước tính token:

**Mỗi lần gọi AI Vision:**
- Input: ~1500 tokens (image + prompt)
- Output: ~50 tokens (JSON response)
- **Tổng: ~1550 tokens/lần**

**Chi phí (GPT-4o - $2.50/1M input, $10/1M output):**
- Input: 1500 * $2.50 / 1,000,000 = $0.00375
- Output: 50 * $10 / 1,000,000 = $0.0005
- **Tổng: ~$0.0043/lần**

**Kịch bản xấu nhất (tất cả bước dùng AI):**
- Bước 3: OpenFile
- Bước 7: StepRespTool
- Bước 9: Danh sách file
- **Tổng: 3 lần = $0.013/file**

**Kịch bản thực tế (AI chỉ là fallback):**
- Image Recognition thành công 90%
- AI chỉ dùng 10% → **$0.0013/file**

---

## ⚙️ Cấu hình

### Model OpenAI

Trong `.env`:
```env
OPENAI_MODEL=gpt-4o          # Khuyến nghị
# OPENAI_MODEL=gpt-4-turbo   # Rẻ hơn nhưng chậm hơn
# OPENAI_MODEL=gpt-4o-mini   # Rẻ nhất nhưng kém chính xác
```

### Timeout

Trong code (`bot.py`):
```python
# Image Recognition timeout
found = await wait_and_click("OpenFile.png", timeout=15)  # 15s

# AI Vision timeout (trong ask_ai_for_coordinates)
# Tự động timeout theo API call
```

---

## 🐛 Xử lý lỗi

### Lỗi 1: AI không trả về JSON hợp lệ

**Triệu chứng:**
```
[AI ERROR] Không parse được JSON: The button is located at...
```

**Nguyên nhân:** AI trả về text thay vì JSON

**Giải pháp:**
- Bot tự động parse và extract JSON từ markdown
- Nếu vẫn lỗi → Return `{"success": False}`

### Lỗi 2: AI trả về tọa độ sai

**Triệu chứng:** Click vào vị trí sai

**Giải pháp:**
- Cải thiện prompt (mô tả chi tiết hơn)
- Thử model khác (gpt-4o → gpt-4-turbo)
- Dùng ảnh template thay vì AI

### Lỗi 3: API timeout

**Triệu chứng:**
```
[AI ERROR] Timeout waiting for response
```

**Giải pháp:**
- Kiểm tra mạng
- Kiểm tra API key còn credit
- Retry

---

## 📝 Maintenance

### Thêm bước RPA mới với AI Fallback:

```python
success = await robust_action_step(
    ctx=ctx,
    step_name="[X/11] Mô tả bước",
    image_name="TenNut.png",          # Ảnh template
    ai_description="mô tả cho AI",     # Mô tả AI
    previous_image_name="NutTruoc.png", # Optional: nút trước
    status_msg=status_msg
)

if not success:
    return  # Bot đã báo lỗi
```

### Thêm ảnh template mới:

1. Chụp ảnh nút trong PIDtoolbox
2. Lưu vào `assets/TenNut.png`
3. Test: `!click_ai nút TenNut`
4. Nếu AI tìm được → Không cần ảnh template
5. Nếu AI không tìm được → Dùng ảnh template

---

## 🚀 Upgrade path

### Từ v2.0.3 → v3.0.0:

1. **Backup file cũ:**
   ```powershell
   Copy-Item bot.py bot_v2.0.3_backup.py
   ```

2. **Cập nhật code:**
   - File mới đã tích hợp sẵn

3. **Test:**
   ```powershell
   python bot.py
   ```

4. **Test lệnh !click_ai:**
   ```
   !click_ai nút Open File
   ```

5. **Test lệnh !tune:**
   ```
   !tune (kèm file .bbl)
   ```

---

## 📚 Tài liệu tham khảo

- [OpenAI Vision API](https://platform.openai.com/docs/guides/vision)
- [pyautogui Documentation](https://pyautogui.readthedocs.io/)
- [CHANGELOG.md](CHANGELOG.md) - Lịch sử thay đổi

---

**Phiên bản:** 3.0.0  
**Ngày phát hành:** 2026-10-27  
**Breaking changes:** YES - Đập đi xây lại toàn bộ logic
