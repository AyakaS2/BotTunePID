# Changelog - BotTunePID

All notable changes to this project will be documented in this file.

---

## [4.0.0-hotfix1] - 2024-10-28

### 🐛 Bugfix - Start Tuning Button Logic

#### Fixed
- **Start Tuning Button** không kiểm tra đúng danh mục kênh tune
  - **Issue:** Bot trả về kênh config (1563929904624443442) thay vì kiểm tra/tạo kênh trong danh mục tune
  - **Root cause:** Logic cũ chỉ kiểm tra quyền → Lấy nhầm kênh đầu tiên mà user có quyền đọc
  - **Solution:** Kiểm tra **tên kênh** (chứa tên user hoặc user ID) trước, sau đó mới kiểm tra quyền

#### Changed
- `StartTuningButton.start_tuning_callback()`:
  - Kiểm tra tên kênh chứa `user_name` HOẶC `user_id`
  - Sau đó mới kiểm tra quyền `read_messages`
  - Đảm bảo tìm đúng kênh trong danh mục `CATEGORY_TUNE_CHANNELS`
  
- `get_user_tune_channel()`:
  - Sử dụng logic tìm kiếm tương tự (tên + quyền)
  - Không còn lấy nhầm kênh

- **Channel naming:**
  - Before: `john-doe`
  - After: `tune-john-doe` (dễ nhận diện)

#### Testing
- ✅ User chưa có kênh → Tạo kênh mới trong danh mục đúng
- ✅ User đã có kênh → Trả về kênh cũ (không phải kênh config)
- ✅ Nhiều user → Mỗi user 1 kênh riêng, không lẫn lộn

---

## [4.0.0] - 2024-10-27

### 🎉 Major Release - Complete Rewrite

#### ✨ Added
- **Slash Commands** (`/`) thay thế Prefix Commands (`!`)
  - `/tune <file>` - Tải file và chạy RPA
  - `/screen` - [Owner] Chụp màn hình
  - `/click <description>` - [Owner] AI click trực tiếp
  - `/end` - Xóa kênh tune
  - `/set_url`, `/set_key`, `/set_model` - [Owner] Config AI

- **Automatic Channel Management**
  - Nút "Start Tuning" tự động tạo kênh riêng cho mỗi user
  - Permissions: @everyone không thấy, chỉ user + bot
  - Auto-cleanup với `/end`

- **AI Vision Optimization**
  - Resize ảnh xuống 1024px trước khi gửi (giảm 85% kích thước)
  - Prompt ngắn gọn (giảm token từ ~650 → ~20)
  - max_tokens=50 thay vì 100
  - **Performance:** Giảm 60% thời gian (8-12s → 3-5s)

- **Screenshot Permissions**
  - Owner: Toàn màn hình desktop
  - User: Chỉ cửa sổ PIDtoolbox
  - Tăng bảo mật, giảm kích thước file

- **Dynamic AI Configuration**
  - File `config.json` tự động tạo
  - Thay đổi config qua slash commands
  - Không cần restart bot khi đổi API key/model

- **Smart App Handling**
  - Kiểm tra app đang chạy hay chưa
  - Nếu chạy rồi: Focus + bỏ qua step mở app (tiết kiệm ~10s)
  - Nếu chưa chạy: Mở app + chạy full workflow

#### 🔄 Changed
- **Discord.py** → Sử dụng `app_commands` (Slash Commands)
- **RPA Workflow** → Tối ưu logic, bỏ qua bước không cần thiết
- **Function signatures** → `ctx` → `interaction` (tất cả slash commands)
- **Error handling** → `interaction.followup.send()` thay vì `ctx.send()`

#### 🗑️ Removed
- Prefix commands (`!tune`, `!screen`...)
- Global screenshot function (thay bằng phân quyền)
- Static OpenAI client (thay bằng dynamic config)

#### 📝 Documentation
- `V4.0.0_UPGRADE_GUIDE.md` - Hướng dẫn nâng cấp đầy đủ
- `QUICK_REFERENCE_v4.md` - Tài liệu tham khảo nhanh
- Inline comments trong code

#### 🐛 Bug Fixes
- Fixed: App luôn mở lại mỗi lần tune (giờ focus nếu đang chạy)
- Fixed: Ảnh quá lớn làm chậm AI Vision
- Fixed: AI trả về text dài không cần thiết

#### ⚠️ Breaking Changes
- **Không tương thích ngược với v3.x**
- Lệnh `!` không còn hoạt động
- Cần thêm `OWNER_ID` vào `.env`
- Cần setup kênh "Start Tuning" + Category mới

---

## [3.0.1] - 2024-10-27

### 🐛 Bug Fixes
- Fixed AI Vision coordinates (tọa độ %)
- Fixed screenshot encoding

---

## [3.0.0] - 2024-10-26

### 🎉 Initial Release

#### ✨ Features
- Discord bot với prefix commands (`!`)
- RPA workflow 11 bước tự động
- AI Vision với OpenAI GPT-4 Vision
- Image recognition fallback
- 5-step robust action system

#### 📦 Dependencies
- discord.py >= 2.3.2
- pywinauto >= 0.6.8
- pyautogui >= 0.9.54
- mss >= 9.0.1
- Pillow >= 10.0.0
- openai >= 1.12.0
- python-dotenv >= 1.0.0
- pyperclip >= 1.8.2
- opencv-python

---

## Version Format

- **Major (X.0.0):** Breaking changes, complete rewrite
- **Minor (0.X.0):** New features, backward compatible
- **Patch (0.0.X):** Bug fixes, small improvements

---

## Links

- **Documentation:** See `V4.0.0_UPGRADE_GUIDE.md`
- **Quick Reference:** See `QUICK_REFERENCE_v4.md`
- **Backup:** `bot_v3.0.1_backup.py`

---

**Latest Version:** 4.0.0  
**Last Updated:** 2024-10-27
