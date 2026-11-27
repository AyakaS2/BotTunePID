# 🚀 Hướng dẫn nhanh - Quick Start

## ✅ Checklist trước khi chạy

- [x] ~~Cài đặt Python 3.8+~~
- [x] ~~Tạo venv~~
- [x] ~~Cài đặt thư viện~~
- [x] ~~Chụp ảnh template~~ (Đã có sẵn!)
- [ ] Cấu hình file .env
- [ ] Test ảnh template
- [ ] Chạy bot

---

## 🎯 Bước 1: Cấu hình file .env

Mở file `.env` và điền các thông tin sau:

```env
DISCORD_TOKEN=your_discord_bot_token_here
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
```

### Lấy Discord Token:

1. Vào [Discord Developer Portal](https://discord.com/developers/applications)
2. Tạo **New Application**
3. Vào tab **Bot** → **Reset Token** → Copy
4. Bật **MESSAGE CONTENT INTENT**
5. Vào **OAuth2 > URL Generator**:
   - Scope: `bot`
   - Permissions: `Send Messages`, `Read Message History`, `Attach Files`
6. Copy URL và mời bot vào server

### Lấy OpenAI API Key:

- **OpenAI:** https://platform.openai.com/api-keys
- **Hoặc dùng bên thứ 3 tương thích OpenAI** (Gemini, Claude via proxy, v.v.)

---

## 🧪 Bước 2: Test ảnh Template

Mở PIDtoolbox, sau đó chạy:

```powershell
.\venv\Scripts\Activate
python test_templates.py
```

Nếu tất cả đều ✅, bạn đã sẵn sàng!

Nếu có ảnh ⚠️ hoặc ❌:
1. Đọc `TEMPLATE_GUIDE.md`
2. Chụp lại ảnh đó
3. Lưu vào thư mục `assets/`
4. Test lại

---

## 🤖 Bước 3: Chạy Bot

```powershell
.\venv\Scripts\Activate
python bot.py
```

Nếu thành công, bạn sẽ thấy:

```
🤖 Đang khởi động bot...
📁 Thư mục assets: C:\Users\kboys\Documents\BotTunePid\assets
📁 Thư mục logs: C:\rea_logs
Bot đã đăng nhập với tên: YourBotName
Bot ID: 123456789
------
```

---

## 🎮 Bước 4: Sử dụng trên Discord

1. Vào kênh Discord nơi bot đã được mời
2. Gửi tin nhắn:

```
!tune
```

3. **Đính kèm file .bbl hoặc .BBL**
4. Chờ bot xử lý (12 bước tự động)
5. Nhận ảnh kết quả

---

## 📊 Theo dõi tiến trình

Bot sẽ cập nhật trạng thái trên Discord:

```
📥 [1/12] Đang tải file xuống...
✅ [1/12] Đã tải file xong!
🚀 [2/12] Đang mở PIDtoolbox...
✅ [2/12] Đã mở PIDtoolbox!
...
✨ Hoàn tất toàn bộ quá trình RPA!
```

---

## ⚠️ Lưu ý quan trọng

### Trong khi bot đang chạy:

- ❌ **KHÔNG di chuyển chuột**
- ❌ **KHÔNG click vào bất kỳ đâu**
- ❌ **KHÔNG che khuất cửa sổ PIDtoolbox**
- ✅ Để bot hoạt động tự do

### Nếu gặp lỗi:

1. Đọc thông báo lỗi trên Discord
2. Xem phần **Xử lý lỗi** trong `README.md`
3. Chạy lại lệnh `!tune`

---

## 🛠️ Debug

### Test từng bước:

#### Test Image Recognition:

```python
import pyautogui
location = pyautogui.locateOnScreen("assets/OpenFile.png", confidence=0.8)
print(location)
```

#### Test AI Vision:

```python
from openai import OpenAI
import base64

client = OpenAI(api_key="...", base_url="...")

# Chụp màn hình và test
with open("screenshot.png", "rb") as f:
    base64_image = base64.b64encode(f.read()).decode()

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{
        "role": "user",
        "content": [
            {"type": "text", "text": "Màn hình này có hiển thị gì?"},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
        ]
    }]
)

print(response.choices[0].message.content)
```

---

## 📚 Tài liệu chi tiết

- **README.md** - Hướng dẫn đầy đủ
- **TEMPLATE_GUIDE.md** - Cách chụp ảnh template
- **CHANGELOG.md** - Các thay đổi và cải tiến
- **test_templates.py** - Script test tự động

---

## 🎉 Hoàn tất!

Nếu mọi thứ chạy tốt, bạn đã có một bot Discord RPA hoàn chỉnh!

**Chúc vui vẻ! 🚀**

---

## 📞 Hỗ trợ

Nếu gặp vấn đề, hãy kiểm tra:

1. ✅ File `.env` đã điền đầy đủ chưa?
2. ✅ PIDtoolbox đã cài đặt đúng đường dẫn chưa?
3. ✅ Các ảnh template đã test thành công chưa?
4. ✅ Discord bot đã được mời vào server chưa?
5. ✅ OpenAI API key còn credit chưa?

Nếu vẫn không được, đọc kỹ phần **Xử lý lỗi** trong `README.md`.
