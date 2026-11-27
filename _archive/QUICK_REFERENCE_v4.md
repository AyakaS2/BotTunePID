# 🚀 Bot v4.0.0 - Quick Reference

## 📝 Slash Commands

### User Commands
```
/tune <file>     # Tải file BBL và chạy RPA
/end             # Xóa kênh tune hiện tại
```

### Owner Commands
```
/screen                    # Chụp toàn màn hình
/click <description>       # AI tìm và click trực tiếp
/set_url <url>            # Set OpenAI Base URL
/set_key <key>            # Set API Key
/set_model <model>        # Set model (vd: gpt-4o)
```

---

## 🎯 Quy trình User

1. Vào `#start-tuning` → Bấm **"Start Tuning"**
2. Bot tạo kênh riêng (vd: `#john-doe`)
3. Upload file `.bbl`
4. `/tune` → Chọn file
5. Chờ 2-3 phút
6. Nhận kết quả
7. `/end` để xóa kênh

---

## ⚙️ Setup

### .env
```bash
DISCORD_TOKEN=your_token
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
OWNER_ID=your_discord_user_id  # ← NEW in v4.0
```

### Channel IDs (trong bot.py)
```python
CHANNEL_START_TUNING = 1561399955493494925      # Kênh có nút Start Tuning
CATEGORY_TUNE_CHANNELS = 1561399892885250098    # Danh mục chứa kênh user
CHANNEL_CONFIG = 1563929904624443442            # Kênh config (chỉ Owner)
```

---

## 🔍 AI Vision - Tối ưu hóa

### Before (v3.x)
- Ảnh: 1920x1080 (~2MB)
- Prompt: Dài, chi tiết
- Output: ~650 tokens
- Thời gian: 8-12 giây

### After (v4.0)
- Ảnh: 1024px width (~300KB) ✅ **Resize trước khi gửi**
- Prompt: Ngắn gọn ✅ **"Tìm X. Chỉ trả JSON."**
- Output: ~20 tokens ✅ **max_tokens=50**
- Thời gian: 3-5 giây ✅ **Giảm 60%**

---

## 📸 Screenshot Logic

```python
if user_id == OWNER_ID:
    # Toàn màn hình desktop
    screenshot = mss.grab(full_screen)
else:
    # Chỉ cửa sổ PIDtoolbox
    screenshot = mss.grab(window_rect)
```

**Owner:** Toàn quyền, xem mọi thứ  
**User:** Chỉ thấy cửa sổ app

---

## 🔄 RPA Workflow Logic

### App chưa chạy:
```
1. Mở PIDtoolbox (8s)
2. Đóng welcome dialog
3. → Steps 2-11
```

### App đang chạy:
```
1. Focus + Maximize (1s)
2. BỎ QUA close dialog
3. → Steps 2-11 (từ Open File)
```

✅ **Tiết kiệm ~10 giây mỗi lần tune**

---

## 🛠️ Troubleshooting

### "Chỉ Owner mới dùng được"
→ Kiểm tra `OWNER_ID` trong `.env`

### "Không tìm thấy danh mục"
→ Kiểm tra `CATEGORY_TUNE_CHANNELS` có đúng ID

### AI không tìm thấy element
→ Thử `/set_model gpt-4o` (Vision model tốt hơn)

### Bot không sync slash commands
→ Đợi 1-2 phút, hoặc kick + invite lại bot

---

## 📊 Performance

| Metric | v3.x | v4.0 | Improvement |
|--------|------|------|-------------|
| AI Vision | 8-12s | 3-5s | ⬇️ 60% |
| Token usage | ~650 | ~20 | ⬇️ 97% |
| App launch | Every time | Once | ⬇️ 10s/tune |
| Image size | 2MB | 300KB | ⬇️ 85% |

---

## 🔐 Security

✅ **Screenshot phân quyền** - User không thấy desktop Owner  
✅ **Config riêng kênh** - Chỉ Owner set config ở kênh chỉ định  
✅ **Kênh riêng tư** - Mỗi user 1 kênh, @everyone không thấy

---

## 📦 Files

```
BotTunePid/
├── bot.py                      # Main bot v4.0.0
├── bot_v3.0.1_backup.py       # Backup v3.0.1
├── config.json                 # AI config (auto-generated)
├── .env                        # Discord + OpenAI credentials
├── requirements.txt            # Dependencies
├── assets/                     # Ảnh cho image recognition
│   ├── open_file.png
│   ├── filename_textbox.png
│   └── ...
└── C:\rea_logs\               # Nơi lưu file BBL
```

---

## 🚀 Quick Start

```bash
# 1. Thêm OWNER_ID
echo "OWNER_ID=123456789012345678" >> .env

# 2. Chạy bot
python bot.py

# 3. Vào Discord
# Gõ / để xem 7 slash commands

# 4. Test
# Bấm nút "Start Tuning" → Tạo kênh
# /tune → Upload file → Chờ kết quả
```

---

**Version:** 4.0.0  
**Updated:** 2024-10-27
