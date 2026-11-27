# 📋 Tóm tắt Dự án - Project Summary

## 🎯 Tên dự án
**Discord Bot - PIDtoolbox RPA Automation**

## 📝 Mô tả
Bot Discord tự động hóa quy trình xử lý file log `.bbl` với ứng dụng PIDtoolbox trên Windows. Bot kết hợp **Image Recognition** (pyautogui) để tìm và click nút, và **AI Vision** (OpenAI API) để kiểm tra trạng thái màn hình trước mỗi bước.

---

## 🏗️ Kiến trúc

### Công nghệ sử dụng:

| Thư viện | Vai trò |
|----------|---------|
| **discord.py** | Giao tiếp với Discord API |
| **pywinauto** | Điều khiển cửa sổ Windows (UIA backend) |
| **pyautogui** | Image Recognition + điều khiển chuột/bàn phím |
| **mss** | Chụp màn hình nhanh |
| **Pillow** | Xử lý ảnh |
| **OpenAI** | AI Vision để kiểm tra trạng thái màn hình |
| **python-dotenv** | Quản lý biến môi trường |
| **asyncio** | Xử lý bất đồng bộ (không block Discord event loop) |

### Luồng hoạt động:

```
Discord User
    ↓
!tune + file.bbl
    ↓
Bot tải file
    ↓
Mở PIDtoolbox (pywinauto)
    ↓
Chờ App Load (AI Vision) ←─────────────┐
    ↓                                   │
Click Open File (Image Recognition) ───┤ 
    ↓                                   │
Nhập đường dẫn (pyautogui)             │ RPA Loop
    ↓                                   │ 12 bước
Chờ danh sách file (AI Vision) ────────┤
    ↓                                   │
Click Select All + OK (Image Recog) ───┤
    ↓                                   │
Click Step Response Tool (Image Recog) ┤
    ↓                                   │
Chờ cửa sổ mới (AI Vision) ────────────┤
    ↓                                   │
Phóng to cửa sổ (pywinauto) ───────────┤
    ↓                                   │
Chọn file Ctrl+A (pyautogui) ──────────┤
    ↓                                   │
Bật Y Corr (Image Recognition) ────────┤
    ↓                                   │
Chờ biểu đồ vẽ xong (AI Vision) ───────┘
    ↓
Chụp ảnh (mss)
    ↓
Gửi lại Discord
    ↓
Dọn dẹp file
```

---

## 📂 Cấu trúc thư mục

```
BotTunePid/
├── assets/                      # Ảnh template cho Image Recognition
│   ├── README.md               # Hướng dẫn về thư mục assets
│   ├── OpenFile.png            # ✅ Đã có
│   ├── SelectAll.png           # ✅ Đã có
│   ├── Ok.png                  # ✅ Đã có
│   ├── StepRespTool.png        # ✅ Đã có
│   ├── Y corr d.png            # ✅ Đã có
│   └── [Các ảnh khác...]       # Ảnh dự phòng
│
├── venv/                        # Môi trường ảo Python
│
├── bot.py                       # ⭐ Code chính của bot (18KB)
├── test_templates.py            # Script test ảnh template
│
├── requirements.txt             # Danh sách thư viện
├── .env                         # Biến môi trường (secret)
├── .env.example                # Mẫu file .env
├── .gitignore                  # Loại trừ file nhạy cảm khỏi git
│
├── README.md                    # Hướng dẫn đầy đủ (8.6KB)
├── QUICKSTART.md               # Hướng dẫn nhanh để bắt đầu
├── TEMPLATE_GUIDE.md           # Hướng dẫn chụp ảnh template (5.6KB)
├── CHANGELOG.md                # Lịch sử thay đổi (6.7KB)
└── PROJECT_SUMMARY.md          # File này
```

**Tổng số dòng code:** ~600 dòng (bot.py + test_templates.py)

---

## 🔧 Các hàm chính trong bot.py

### Helper Functions:

| Hàm | Mô tả | Công nghệ |
|-----|-------|-----------|
| `wait_and_click()` | Tìm ảnh trên màn hình và click | pyautogui |
| `wait_for_screen_state()` | Kiểm tra trạng thái màn hình bằng AI | OpenAI Vision + mss |
| `open_pidtoolbox()` | Mở hoặc kết nối PIDtoolbox | pywinauto |
| `capture_full_screenshot()` | Chụp toàn màn hình | mss |
| `maximize_step_resp_window()` | Phóng to cửa sổ Step Response | pywinauto |
| `select_files_in_step_resp()` | Click vào danh sách file và Ctrl+A | pyautogui |

### Bot Commands:

| Lệnh | Mô tả |
|------|-------|
| `!tune` | Xử lý file .bbl với RPA 12 bước |

### Bot Events:

| Event | Mô tả |
|-------|-------|
| `on_ready()` | Khi bot đã đăng nhập thành công |

---

## 🔑 Biến môi trường (.env)

| Biến | Mô tả | Giá trị mặc định |
|------|-------|------------------|
| `DISCORD_TOKEN` | Token của Discord bot | (bắt buộc) |
| `OPENAI_API_KEY` | API key của OpenAI hoặc bên thứ 3 | (bắt buộc) |
| `OPENAI_BASE_URL` | Base URL của API | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | Model Vision | `gpt-4o` |

---

## 🚀 Quy trình RPA (12 bước)

| Bước | Tên | Công nghệ | Timeout |
|------|-----|-----------|---------|
| 1 | Tải file xuống | discord.py | - |
| 2 | Mở PIDtoolbox | pywinauto | 30s |
| 3 | Chờ app load | AI Vision | 30s |
| 4 | Click Open File | Image Recognition | 20s |
| 5 | Nhập đường dẫn | pyautogui | - |
| 6 | Chờ danh sách file | AI Vision | 30s |
| 7 | Click Select All + OK | Image Recognition | 10s + 10s |
| 8 | Click Step Response Tool | Image Recognition | 20s |
| 9 | Chờ cửa sổ mới | AI Vision | 30s |
| 10 | Phóng to cửa sổ | pywinauto | 10s |
| 10.5 | Chọn file (Ctrl+A) | pyautogui | - |
| 11 | Bật Y Corr | Image Recognition | 5s |
| 12 | Chờ biểu đồ vẽ xong | AI Vision | 30s |

**Tổng thời gian ước tính:** 3-5 phút (tùy tốc độ máy)

---

## 🎯 Tính năng nổi bật

### 1. Image Recognition thông minh
- Tự động tìm nút trên màn hình (không cần tọa độ cố định)
- Hỗ trợ `confidence` tùy chỉnh (0.6 - 1.0)
- Timeout linh hoạt cho từng nút

### 2. AI Vision verification
- Kiểm tra trạng thái màn hình trước mỗi bước quan trọng
- Tránh click sai hoặc quá sớm
- Hỗ trợ nhiều model (GPT-4o, Gemini, v.v.)

### 3. Xử lý lỗi toàn cục
- Try/except bao quanh toàn bộ flow
- Thông báo lỗi chi tiết lên Discord
- Finally block để dọn dẹp file trong mọi trường hợp

### 4. Thông báo real-time
- Cập nhật trạng thái từng bước trên Discord
- User có thể theo dõi tiến trình
- Emoji rõ ràng (📥, ✅, ⏳, ❌)

### 5. Hỗ trợ file .BBL
- Không phân biệt hoa thường
- `.lower().endswith('.bbl')`

### 6. Asyncio không block
- Tất cả tác vụ blocking đều wrap trong `asyncio.to_thread()`
- Discord event loop không bị treo
- Bot vẫn phản hồi lệnh khác trong khi xử lý

---

## 🧪 Testing

### Script test tự động:
```powershell
python test_templates.py
```

Kiểm tra:
- ✅ Ảnh nào tìm thấy trên màn hình
- ⚠️ Ảnh nào không tìm thấy
- ❌ Ảnh nào chưa có file
- 💡 Đề xuất giảm confidence nếu cần

---

## 📊 Hiệu suất

| Metric | Giá trị |
|--------|---------|
| RAM sử dụng | ~100-200 MB |
| CPU usage | Thấp (chủ yếu chờ I/O) |
| Thời gian xử lý | 3-5 phút/file |
| Số lần gọi AI API | ~4-6 lần/file |
| Token tiêu thụ | ~1000-2000 tokens/file (tùy model) |

---

## 🔐 Bảo mật

### File bảo mật (.gitignore):
- `.env` - Chứa token và API key
- `venv/` - Môi trường ảo
- `__pycache__/` - Python cache
- `*.log` - Log files

### Quyền Discord bot:
- `Send Messages`
- `Read Message History`
- `Attach Files`

**KHÔNG cần:**
- Administrator
- Manage Server
- Manage Messages

---

## 🐛 Các lỗi phổ biến

| Lỗi | Nguyên nhân | Giải pháp |
|-----|-------------|-----------|
| Không tìm thấy ảnh template | Ảnh không khớp với giao diện | Chụp lại ảnh |
| AI không xác nhận trạng thái | API key hết credit | Kiểm tra API key |
| Timeout khi mở app | App quá chậm | Tăng timeout |
| Bot không phản hồi | Token sai | Kiểm tra `.env` |
| File không được xóa | Permission denied | Chạy bot với quyền admin |

---

## 🚀 Cải tiến trong tương lai

### Có thể thêm:

1. **Multi-file processing:**
   - Xử lý nhiều file .bbl cùng lúc
   - Queue system

2. **OCR thay vì Image Recognition:**
   - Sử dụng Tesseract hoặc EasyOCR
   - Không cần ảnh template

3. **Machine Learning:**
   - Tự động phát hiện nút bằng object detection
   - YOLO hoặc Faster R-CNN

4. **Logging nâng cao:**
   - Ghi log ra file
   - Structured logging (JSON)

5. **Webhook notification:**
   - Thông báo vào Slack/Telegram
   - Email khi xong

6. **Dashboard web:**
   - Flask hoặc FastAPI
   - Giám sát bot real-time

7. **Database:**
   - Lưu lịch sử xử lý
   - SQLite hoặc PostgreSQL

8. **Retry logic thông minh:**
   - Exponential backoff
   - Tự động thử lại khi lỗi tạm thời

---

## 📚 Tài liệu

### Tài liệu trong dự án:
- `README.md` - Hướng dẫn đầy đủ
- `QUICKSTART.md` - Hướng dẫn nhanh
- `TEMPLATE_GUIDE.md` - Cách chụp ảnh
- `CHANGELOG.md` - Lịch sử thay đổi
- `PROJECT_SUMMARY.md` - File này

### Tài liệu tham khảo:
- [discord.py Documentation](https://discordpy.readthedocs.io/)
- [pyautogui Documentation](https://pyautogui.readthedocs.io/)
- [pywinauto Documentation](https://pywinauto.readthedocs.io/)
- [OpenAI Vision API](https://platform.openai.com/docs/guides/vision)
- [mss Documentation](https://python-mss.readthedocs.io/)

---

## 👨‍💻 Tác giả

- **Claude Opus 5.5** - AI Assistant
- **Người dùng** - Yêu cầu và test

---

## 📄 License

MIT License

---

## 📞 Hỗ trợ

Nếu gặp vấn đề:

1. Đọc `README.md` phần **Xử lý lỗi**
2. Chạy `python test_templates.py` để kiểm tra
3. Kiểm tra `.env` đã điền đầy đủ chưa
4. Đọc `TEMPLATE_GUIDE.md` nếu lỗi Image Recognition

---

**Phiên bản:** 2.0.0  
**Ngày tạo:** 2026-10-27  
**Trạng thái:** ✅ Sẵn sàng sử dụng
