# WORKFLOW FIX - CHI TIẾT

## Ngày: 2026-10-28

## Vấn đề ban đầu:
1. **AI Fallback trong /tune đang phá hỏng workflow**: Bot không tìm thấy template images → Tự động gọi AI Vision → Click loạn xạ
2. **Bước mở file sai**: Tìm `filename_textbox.png` thay vì dùng phím tắt Ctrl+V

## Các thay đổi:

### 1. ✅ XÓA HOÀN TOÀN AI FALLBACK trong /tune
- **Xóa hàm**: `robust_action_step()` (dòng 336-391, ~56 dòng code)
- **Lý do**: Hàm này tự động gọi AI Vision khi không tìm thấy ảnh, gây click sai

### 2. ✅ VIẾT LẠI WORKFLOW `/tune` 
**Nguyên tắc mới**:
- ❌ **KHÔNG DÙNG AI fallback** trong workflow
- ✅ **CHỈ DÙNG Image Recognition**: `wait_and_click()`
- ✅ **Nếu không tìm thấy ảnh**: Dừng ngay, báo lỗi, KHÔNG click bừa
- ✅ **Dùng phím tắt** thay vì tìm textbox: Ctrl+V → Enter

**Workflow mới (7 bước)**:

```
1. Mở app (nếu chưa mở)
   └─ Focus + Maximize

2. Click open_file.png
   └─ Nếu FAIL → Báo lỗi & Dừng

3. Paste file path (PHÍM TẮT - KHÔNG tìm ảnh)
   ├─ Copy: pyperclip.copy(file_path)
   ├─ Paste: Ctrl+V
   ├─ Confirm: Enter
   └─ Chờ 2s để file load

4. Tìm select_all.png (optional, timeout 5s)
   ├─ Nếu thấy: Click → Click ok.png
   └─ Nếu không: Bỏ qua (file 1 session)

5. Click step_resp_tool.png
   └─ Nếu FAIL → Báo lỗi & Dừng

6. [AI - CHỈ 1 CHỖ] Click vào file list
   ├─ Gọi: ask_ai_for_coordinates("Ô danh sách file...")
   ├─ Click vào tọa độ
   └─ Nhấn Ctrl+A để chọn tất cả

7. Click y_corr_d.png (optional, timeout 3s)
   ├─ Nếu thấy: Click
   └─ Nếu không: Bỏ qua

8. Chờ 5s để biểu đồ load
```

### 3. ✅ AI CHỈ DÙNG 2 CHỖ DUY NHẤT:
- **Chỗ 1**: Lệnh `/click` (Owner only) - Line 749
- **Chỗ 2**: Bước 6 trong `/tune` - Click vào file list - Line 515

## Xác minh:

```bash
# 1. Hàm robust_action_step đã bị xóa
$ grep "robust_action_step" bot.py
(không có kết quả)

# 2. Không còn tìm filename_textbox.png
$ grep "filename_textbox" bot.py
(không có kết quả)

# 3. AI chỉ dùng 2 chỗ
$ grep -n "ask_ai_for_coordinates" bot.py
154: async def ask_ai_for_coordinates(...)  # Định nghĩa hàm
515: coords = await ask_ai_for_coordinates(...)  # /tune - file list
749: result = await ask_ai_for_coordinates(...)  # /click command
```

## Kết quả:

### ✅ Đã sửa:
1. Xóa AI fallback (hàm `robust_action_step`)
2. Workflow mới: CHỈ dùng Image Recognition
3. Bước mở file: Dùng phím tắt (Ctrl+V → Enter), KHÔNG tìm ảnh
4. Nếu không tìm thấy template: **Dừng ngay & Báo lỗi**

### ⚠️ Yêu cầu:
- Các file template phải tồn tại trong `assets/`:
  - `open_file.png`
  - `select_all.png` (optional)
  - `ok.png` (optional)
  - `step_resp_tool.png`
  - `y_corr_d.png` (optional)

### 🧪 Test:
Chạy lệnh `/tune <file.bbl>` và kiểm tra:
1. Có click loạn xạ không?
2. Có báo lỗi rõ ràng khi thiếu template không?
3. Phím tắt Ctrl+V → Enter có hoạt động không?

---

**File bot.py**: 930 dòng
**Thời gian sửa**: ~5 phút
**Tác giả**: Claude Code
