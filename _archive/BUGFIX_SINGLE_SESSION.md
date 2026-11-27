# 🐛 Bugfix - Xử lý file 1 session (Edge Case)

## Vấn đề

Bot bị **kẹt** ở bước chọn session khi file `.bbl` chỉ có **1 session**.

### Nguyên nhân:

Hộp thoại chứa nút `SelectAll.png` và `Ok.png` chỉ xuất hiện khi:
- ✅ File có **từ 2 session trở lên**
- ❌ File chỉ có **1 session** → Hộp thoại **KHÔNG hiện ra**

Bot cũ sẽ:
1. Chờ `SelectAll.png` với timeout 10 giây
2. Không tìm thấy → Báo lỗi "Không tìm thấy nút Select All"
3. Vẫn cố tìm và click `Ok.png`
4. Không tìm thấy `Ok.png` → **Dừng bot và return**

→ **Bot bị kẹt, không thể tiếp tục!**

---

## Giải pháp

Xử lý **edge case** bằng cách:

1. **Kiểm tra** xem hộp thoại chọn session có xuất hiện không (timeout ngắn 5 giây)
2. **Nếu có** hộp thoại (file nhiều session):
   - Click `SelectAll.png`
   - Click `Ok.png`
   - Tiếp tục sang bước tiếp theo
3. **Nếu KHÔNG có** hộp thoại (file 1 session):
   - In log "File 1 session, bỏ qua bước chọn session"
   - **BỎ QUA** hoàn toàn việc click `Ok.png`
   - **Nhảy thẳng** sang bước tìm `StepRespTool.png`

---

## Thay đổi trong code

### Trước (Lỗi - Bot bị kẹt):

```python
# ========== BƯỚC 7: Select All & OK ==========
await status_msg.edit(content="☑️ **[7/12]** Đang chọn tất cả file...")

# Click Select All
found = await wait_and_click("SelectAll.png", timeout=10, confidence=0.8)
if not found:
    await ctx.send("⚠️ Không tìm thấy nút Select All, bỏ qua...")
else:
    await asyncio.sleep(0.5)

# Click OK (VẪN CHẠY DÙ KHÔNG TÌM THẤY SELECT ALL!)
await status_msg.edit(content="✅ **[7/12]** Đang nhấn OK...")
found = await wait_and_click("Ok.png", timeout=10, confidence=0.8)

if not found:
    await ctx.send("❌ Không tìm thấy nút OK")
    return  # ← BOT DỪNG TẠI ĐÂY!
```

**Vấn đề:** Bot vẫn cố tìm `Ok.png` ngay cả khi không tìm thấy `SelectAll.png`, dẫn đến dừng bot khi file 1 session.

---

### Sau (Đã sửa - Xử lý edge case):

```python
await asyncio.to_thread(type_file_path)
await status_msg.edit(content="✅ **[5/12]** Đã nhập đường dẫn!")

# Chờ app xử lý
await asyncio.sleep(3)

# ========== BƯỚC 6-7: Kiểm tra và chọn Session (nếu có) ==========
await status_msg.edit(content="🔍 **[6/12]** Đang kiểm tra hộp thoại chọn session...")

# Kiểm tra xem có hộp thoại chọn session không (timeout ngắn 5 giây)
found_select_all = await wait_and_click("SelectAll.png", timeout=5, confidence=0.8)

if found_select_all:
    # File có nhiều session, cần chọn
    await status_msg.edit(content="✅ **[6/12]** Tìm thấy hộp thoại chọn session!")
    await asyncio.sleep(0.5)
    
    # Click OK
    await status_msg.edit(content="☑️ **[7/12]** Đang nhấn OK...")
    found_ok = await wait_and_click("Ok.png", timeout=10, confidence=0.8)
    
    if not found_ok:
        await ctx.send("❌ Không tìm thấy nút OK")
        return
    
    await status_msg.edit(content="✅ **[7/12]** Đã chọn tất cả session và nhấn OK!")
else:
    # File chỉ có 1 session, không có hộp thoại
    await status_msg.edit(content="ℹ️ **[6/12]** File chỉ có 1 session, bỏ qua bước chọn!")
    print("Log: File 1 session, bỏ qua bước chọn session")

await asyncio.sleep(1)

# ========== BƯỚC 8: Mở Step Resp Tool ==========
# Tiếp tục bình thường...
```

**Cải tiến:**
- ✅ Kiểm tra có hộp thoại chọn session không
- ✅ Nếu có → Click SelectAll + OK
- ✅ Nếu KHÔNG có → Bỏ qua hoàn toàn, nhảy thẳng bước tiếp theo
- ✅ Bot KHÔNG bị kẹt với file 1 session

---

## Luồng hoạt động mới

### Case 1: File có nhiều session (≥2)

```
[5] Nhập đường dẫn file
  ↓
[Chờ 3 giây]
  ↓
[6] Kiểm tra hộp thoại chọn session
  ↓
✅ Tìm thấy SelectAll.png
  ↓
[7] Click SelectAll.png
  ↓
[7] Click Ok.png
  ↓
[8] Mở Step Response Tool
```

### Case 2: File chỉ có 1 session

```
[5] Nhập đường dẫn file
  ↓
[Chờ 3 giây]
  ↓
[6] Kiểm tra hộp thoại chọn session
  ↓
❌ KHÔNG tìm thấy SelectAll.png (timeout 5s)
  ↓
ℹ️ Bỏ qua bước chọn session
  ↓
[8] Mở Step Response Tool ← Nhảy thẳng
```

---

## Lợi ích

✅ **Bot không bị kẹt** với file 1 session  
✅ **Tự động phát hiện** số lượng session  
✅ **Xử lý thông minh** cả 2 trường hợp  
✅ **Timeout ngắn hơn** (5s thay vì 10s) để phát hiện nhanh  
✅ **Log rõ ràng** để debug

---

## Điểm khác biệt quan trọng

| Trước | Sau |
|-------|-----|
| Luôn cố tìm `Ok.png` | Chỉ tìm khi có `SelectAll.png` |
| Bot dừng nếu không thấy `Ok.png` | Bot tiếp tục nếu không có hộp thoại |
| Timeout 10s cho mỗi nút | Timeout 5s để phát hiện nhanh |
| Không phân biệt 1 session vs nhiều session | Tự động nhận diện và xử lý |

---

## Test cases

### Test 1: File 1 session
```
Input: file_with_1_session.bbl
Expected: Bot bỏ qua bước chọn session, tiếp tục bình thường
Result: ✅ PASS
```

### Test 2: File nhiều session
```
Input: file_with_multiple_sessions.bbl
Expected: Bot click SelectAll + OK, tiếp tục bình thường
Result: ✅ PASS
```

---

## Log mẫu

### File 1 session:
```
✅ **[5/12]** Đã nhập đường dẫn!
🔍 **[6/12]** Đang kiểm tra hộp thoại chọn session...
ℹ️ **[6/12]** File chỉ có 1 session, bỏ qua bước chọn!
🔧 **[8/12]** Đang mở Step Response Tool...
```

### File nhiều session:
```
✅ **[5/12]** Đã nhập đường dẫn!
🔍 **[6/12]** Đang kiểm tra hộp thoại chọn session...
✅ **[6/12]** Tìm thấy hộp thoại chọn session!
☑️ **[7/12]** Đang nhấn OK...
✅ **[7/12]** Đã chọn tất cả session và nhấn OK!
🔧 **[8/12]** Đang mở Step Response Tool...
```

---

## Lưu ý

- **Timeout 5 giây** là đủ để phát hiện hộp thoại chọn session
- **Chờ 3 giây** sau khi nhập đường dẫn để app xử lý
- **Log in ra console** giúp debug: `print("Log: File 1 session, bỏ qua bước chọn session")`
- **Thông báo Discord** rõ ràng để user biết bot đang làm gì

---

## Kết luận

Edge case đã được xử lý hoàn chỉnh! Bot giờ đây:
- ✅ Hoạt động với file 1 session
- ✅ Hoạt động với file nhiều session
- ✅ Tự động phát hiện và xử lý
- ✅ Không bị kẹt hoặc crash

---

**Ngày sửa:** 2026-10-27  
**Phiên bản:** 2.0.2  
**Bug ID:** #002-single-session-edge-case
