# ✅ Checklist - Danh sách kiểm tra

## 📋 Trước khi chạy bot lần đầu

### 1. Môi trường Python
- [ ] Python 3.8+ đã được cài đặt
- [ ] Đã tạo môi trường ảo `venv`
- [ ] Đã kích hoạt venv: `.\venv\Scripts\Activate`
- [ ] Đã cài đặt thư viện: `pip install -r requirements.txt`

### 2. Cấu hình
- [ ] Đã copy file `.env.example` thành `.env`
- [ ] Đã điền `DISCORD_TOKEN`
- [ ] Đã điền `OPENAI_API_KEY`
- [ ] Đã điền `OPENAI_BASE_URL` (nếu dùng bên thứ 3)
- [ ] Đã điền `OPENAI_MODEL` (mặc định: `gpt-4o`)

### 3. Discord Bot Setup
- [ ] Đã tạo Application trên Discord Developer Portal
- [ ] Đã tạo Bot và lấy Token
- [ ] Đã bật **MESSAGE CONTENT INTENT**
- [ ] Đã tạo URL mời bot với đúng permissions:
  - Send Messages
  - Read Message History
  - Attach Files
- [ ] Đã mời bot vào server

### 4. PIDtoolbox
- [ ] PIDtoolbox đã được cài đặt
- [ ] Đường dẫn đúng: `C:\Program Files\PIDToolboxPro\application\PIDtoolboxPro.exe`
- [ ] Có thể mở PIDtoolbox thủ công (không bị lỗi)

### 5. Ảnh Template (Image Recognition)
- [ ] Thư mục `assets/` đã tồn tại
- [ ] Đã có file `OpenFile.png` ✅
- [ ] Đã có file `SelectAll.png` ✅
- [ ] Đã có file `Ok.png` ✅
- [ ] Đã có file `StepRespTool.png` ✅
- [ ] Đã có file `Y corr d.png` ✅

### 6. Testing
- [ ] Đã chạy `python test_templates.py`
- [ ] Tất cả ảnh template đều **✅ TÌM THẤY**
- [ ] Không có ảnh nào báo **❌ KHÔNG TÌM THẤY**

---

## 🚀 Mỗi lần chạy bot

### Trước khi chạy:
- [ ] PIDtoolbox **CHƯA** mở (bot sẽ tự mở)
- [ ] Màn hình **KHÔNG** bị che khuất
- [ ] Không có ứng dụng nào khác đang chạy toàn màn hình
- [ ] Đã kích hoạt venv: `.\venv\Scripts\Activate`

### Khi bot đang chạy:
- [ ] **KHÔNG di chuyển chuột**
- [ ] **KHÔNG click vào bất kỳ đâu**
- [ ] **KHÔNG nhấn phím bất kỳ**
- [ ] **KHÔNG che khuất cửa sổ PIDtoolbox**
- [ ] Để bot tự động hoạt động

### Sau khi bot chạy xong:
- [ ] Đã nhận được ảnh kết quả trên Discord
- [ ] File .bbl đã được tự động xóa khỏi `C:\rea_logs\`
- [ ] Bot vẫn đang chạy (không crash)

---

## 🧪 Khi gặp lỗi

### Lỗi "Không tìm thấy nút X":
- [ ] Đã kiểm tra file ảnh template tồn tại trong `assets/`
- [ ] Đã chạy `python test_templates.py` để test lại
- [ ] Đã thử giảm `confidence` xuống 0.7 hoặc 0.6
- [ ] Đã chụp lại ảnh template trên chính máy đang chạy bot
- [ ] Đã đảm bảo PIDtoolbox không bị zoom/scale khác lúc chụp

### Lỗi "AI không thể xác nhận":
- [ ] Đã kiểm tra `OPENAI_API_KEY` còn credit
- [ ] Đã kiểm tra `OPENAI_BASE_URL` đúng
- [ ] Đã thử đổi `OPENAI_MODEL` (ví dụ: `gpt-4o`, `gpt-4-turbo`)
- [ ] Đã kiểm tra kết nối internet

### Lỗi "Timeout":
- [ ] Đã thử tăng giá trị `timeout` trong code
- [ ] Đã đóng các ứng dụng khác để giải phóng RAM
- [ ] Đã khởi động lại PIDtoolbox
- [ ] Đã khởi động lại máy

### Lỗi "DISCORD_TOKEN chưa được thiết lập":
- [ ] Đã kiểm tra file `.env` tồn tại
- [ ] Đã điền đầy đủ token vào `.env`
- [ ] Không có dấu cách thừa trong token
- [ ] Token không bị quotes `" "` bao quanh (trừ khi cần thiết)

---

## 🔄 Bảo trì định kỳ

### Hàng tuần:
- [ ] Kiểm tra OpenAI API credit còn bao nhiêu
- [ ] Dọn dẹp file log trong `C:\rea_logs\` (nếu có file thừa)

### Hàng tháng:
- [ ] Cập nhật thư viện: `pip install --upgrade -r requirements.txt`
- [ ] Kiểm tra Discord bot token còn hiệu lực
- [ ] Backup file `.env`

### Khi PIDtoolbox cập nhật:
- [ ] Kiểm tra đường dẫn còn đúng không
- [ ] Chụp lại tất cả ảnh template (giao diện có thể thay đổi)
- [ ] Chạy `python test_templates.py` để test lại

---

## 📚 Tài liệu đã đọc

- [ ] `README.md` - Hướng dẫn đầy đủ
- [ ] `QUICKSTART.md` - Hướng dẫn nhanh
- [ ] `TEMPLATE_GUIDE.md` - Cách chụp ảnh template
- [ ] `COMMANDS.md` - Danh sách lệnh hữu ích
- [ ] `CHANGELOG.md` - Lịch sử thay đổi
- [ ] `PROJECT_SUMMARY.md` - Tổng quan dự án

---

## 🎯 Mục tiêu đã đạt được

- [ ] Bot chạy được lần đầu tiên
- [ ] Đã xử lý thành công ít nhất 1 file .bbl
- [ ] Đã nhận được ảnh kết quả trên Discord
- [ ] Hiểu cách bot hoạt động (12 bước RPA)
- [ ] Biết cách debug khi gặp lỗi
- [ ] Có thể tự chụp lại ảnh template nếu cần

---

## 🏆 Checklist nâng cao (Tùy chọn)

### Tối ưu hóa:
- [ ] Đã điều chỉnh `confidence` cho phù hợp với màn hình
- [ ] Đã điều chỉnh `timeout` cho phù hợp với tốc độ máy
- [ ] Đã điều chỉnh tọa độ click trong `select_files_in_step_resp()`

### Tùy chỉnh:
- [ ] Đã thêm lệnh Discord khác (nếu cần)
- [ ] Đã thay đổi emoji trong thông báo (nếu thích)
- [ ] Đã thêm log ra file (nếu cần debug chi tiết)

### Backup & Recovery:
- [ ] Đã backup toàn bộ dự án
- [ ] Đã backup file `.env`
- [ ] Đã lưu ảnh template ở nơi an toàn
- [ ] Biết cách restore từ backup

---

## ✅ Checklist hoàn thành

Khi tất cả các mục đã được check ✅, bạn đã sẵn sàng sử dụng bot!

**Chúc may mắn! 🚀**

---

**In file này ra và tick ✅ từng mục khi hoàn thành!**
