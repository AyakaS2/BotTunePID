# Discord Bot - PIDtoolbox RPA Automation

Bot Discord tự động hóa quy trình xử lý file log `.bbl` với PIDtoolbox, sử dụng **Image Recognition** và **AI Vision Fallback System** để điều khiển ứng dụng cực kỳ robust.

**Phiên bản:** 3.0.1 - AI Vision với tọa độ % (đã fix lỗi resize - xem [V3_FIX_PERCENTAGE_COORDS.md](V3_FIX_PERCENTAGE_COORDS.md))

## Tính năng

- ✅ Nhận file `.bbl` hoặc `.BBL` từ Discord (không phân biệt hoa thường)
- 🤖 RPA (Robotic Process Automation) với 12 bước tự động
- 🔍 Image Recognition để tìm và click nút bấm
- 👁️ AI Vision để kiểm tra trạng thái màn hình trước mỗi bước
- 📊 Tự động mở Step Response Tool, chọn file, bật Y Corr
- 📸 Chụp ảnh kết quả và gửi lại Discord
- 🧹 Tự động dọn dẹp file

## Yêu cầu hệ thống

- Windows 10/11
- Python 3.8+
- PIDtoolbox Pro đã cài đặt tại `C:\Program Files\PIDToolboxPro\application\PIDtoolboxPro.exe`
- OpenAI API key (hoặc API tương thích OpenAI như Gemini, Claude, v.v.)

## Cài đặt

### 1. Tạo môi trường ảo (venv)

```powershell
cd C:\Users\kboys\Documents\BotTunePid
python -m venv venv
.\venv\Scripts\Activate
```

### 2. Cài đặt thư viện

```powershell
pip install -r requirements.txt
```

### 3. Cấu hình biến môi trường

```powershell
Copy-Item .env.example .env
notepad .env
```

Điền các thông tin:

```env
DISCORD_TOKEN=your_discord_token_here
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
```

### 4. Chuẩn bị ảnh Template (CỰC KỲ QUAN TRỌNG)

Bot sử dụng **Image Recognition** để tìm và click các nút trong PIDtoolbox. Bạn cần chụp ảnh các nút này và lưu vào thư mục `assets/`:

#### Danh sách ảnh cần thiết:

| File | Mô tả | Cách chụp |
|------|-------|-----------|
| `OpenFile.png` | Nút "Open File" trên thanh công cụ | Chụp chỉ biểu tượng nút (không chụp cả thanh) |
| `SelectAll.png` | Nút "Select All" trong hộp thoại chọn file | Chụp chỉ nút đó |
| `Ok.png` | Nút "OK" trong hộp thoại | Chụp nút OK |
| `StepRespTool.png` | Nút "Step Response Tool" | Chụp biểu tượng hoặc tên công cụ |
| `Y corr d.png` | Checkbox "Y corr d" (Y correction) | Chụp checkbox và text |

#### Hướng dẫn chụp ảnh:

1. Mở PIDtoolbox
2. Dùng công cụ **Snipping Tool** (Windows Key + Shift + S)
3. Chụp **chỉ phần nút/checkbox**, không chụp toàn màn hình
4. Lưu ảnh vào thư mục `assets/` với đúng tên file như bảng trên
5. Định dạng: PNG hoặc JPG

#### Lưu ý khi chụp:

- ✅ Chụp sắc nét, rõ ràng
- ✅ Chụp đủ sáng (không quá tối hoặc quá sáng)
- ✅ Chỉ chụp phần nút/checkbox, không chụp thừa
- ❌ Không chụp khi con trỏ chuột đang hover
- ❌ Không chụp khi nút đang được focus (viền xanh)

#### Ví dụ cấu trúc thư mục:

```
BotTunePid/
├── assets/
│   ├── OpenFile.png
│   ├── SelectAll.png
│   ├── Ok.png
│   ├── StepRespTool.png
│   └── Y corr d.png
├── venv/
├── bot.py
├── requirements.txt
├── .env
└── README.md
```

### 5. Lấy Discord Token

1. Truy cập [Discord Developer Portal](https://discord.com/developers/applications)
2. Tạo **New Application**
3. Vào tab **Bot** → **Reset Token** → Copy token
4. Bật **MESSAGE CONTENT INTENT**
5. Vào **OAuth2 > URL Generator**:
   - Scope: `bot`
   - Permissions: `Send Messages`, `Read Message History`, `Attach Files`
6. Copy URL và mời bot vào server

## Cách sử dụng

### Khởi động bot:

```powershell
.\venv\Scripts\Activate
python bot.py
```

### Trong Discord:

```
!tune
```

Kèm file `.bbl` hoặc `.BBL` đính kèm.

### Quy trình RPA (12 bước):

Bot sẽ tự động thực hiện:

1. 📥 **[1/12]** Tải file xuống
2. 🚀 **[2/12]** Mở PIDtoolbox
3. ⏳ **[3/12]** Chờ app load (AI Vision kiểm tra)
4. 📂 **[4/12]** Click nút Open File
5. ⌨️ **[5/12]** Nhập đường dẫn file
6. ⏳ **[6/12]** Chờ danh sách file (AI Vision)
7. ☑️ **[7/12]** Click Select All → OK
8. 🔧 **[8/12]** Click Step Response Tool
9. ⏳ **[9/12]** Chờ cửa sổ mới mở (AI Vision)
10. 🖥️ **[10/12]** Phóng to cửa sổ
11. 📋 **[10.5/12]** Chọn file trong danh sách (Ctrl+A)
12. 🎛️ **[11/12]** Bật Y Corr (nếu chưa bật)
13. ⏳ **[12/12]** Chờ biểu đồ vẽ xong (AI Vision)
14. 📸 Chụp ảnh và gửi lại Discord

### Theo dõi tiến trình:

Bot sẽ cập nhật trạng thái từng bước ngay trên Discord, bạn có thể theo dõi real-time.

## Xử lý lỗi

### ❌ "Không tìm thấy file ảnh template"

**Nguyên nhân:** Thiếu ảnh trong thư mục `assets/`

**Giải pháp:**
1. Kiểm tra lại thư mục `assets/`
2. Chụp lại các ảnh nút theo hướng dẫn ở trên
3. Đảm bảo tên file chính xác (phân biệt hoa thường)

### ⚠️ "Không tìm thấy nút X trên màn hình"

**Nguyên nhân:** 
- Ảnh template không khớp với giao diện thực tế
- Độ phân giải màn hình khác khi chụp và khi chạy
- PIDtoolbox có giao diện khác (theme, zoom, v.v.)

**Giải pháp:**
1. Chụp lại ảnh template trên chính máy đang chạy bot
2. Giảm `confidence` xuống 0.7 trong code (dòng `wait_and_click`)
3. Đảm bảo PIDtoolbox không bị che khuất bởi cửa sổ khác

### ⚠️ "AI không thể xác nhận trạng thái"

**Nguyên nhân:**
- API key hết credit
- Base URL sai
- Model không hỗ trợ Vision

**Giải pháp:**
1. Kiểm tra API key còn hoạt động
2. Thử đổi model: `gpt-4o`, `gpt-4-turbo`, `gemini-1.5-flash`
3. Bot vẫn tiếp tục chạy dù AI không xác nhận được

### ❌ "Timeout"

**Nguyên nhân:** App load quá chậm hoặc bị treo

**Giải pháp:**
1. Đóng các ứng dụng khác để giải phóng RAM
2. Tăng giá trị `timeout` trong code (mặc định 30s)
3. Khởi động lại PIDtoolbox

## Tùy chỉnh

### Thay đổi độ tin cậy Image Recognition:

Trong file `bot.py`, tìm các dòng:

```python
found = await wait_and_click("OpenFile.png", timeout=20, confidence=0.8)
```

Giảm `confidence` từ `0.8` xuống `0.7` hoặc `0.6` nếu không tìm thấy ảnh.

### Thay đổi thời gian chờ:

```python
is_ready = await wait_for_screen_state("...", timeout=30)
```

Tăng `timeout` lên 60 hoặc 90 giây nếu máy chậm.

### Vị trí danh sách file:

Trong hàm `select_files_in_step_resp()`:

```python
x = int(screen_width * 0.8)  # 80% từ trái
y = int(screen_height * 0.15)  # 15% từ trên
```

Điều chỉnh tỷ lệ nếu vị trí không khớp.

## Test ảnh Template

### Sử dụng script test tự động:

```powershell
python test_templates.py
```

Script này sẽ:
- ✅ Kiểm tra tất cả 5 ảnh template
- 📍 Báo vị trí tìm thấy trên màn hình
- ⚠️ Cảnh báo ảnh nào thiếu hoặc không tìm thấy
- 💡 Đề xuất giải pháp (giảm confidence, chụp lại, v.v.)

### Kiểm tra thủ công từng ảnh:

```python
import pyautogui

location = pyautogui.locateOnScreen("assets/OpenFile.png", confidence=0.8)
print(location)  # None nếu không tìm thấy
```

### Test AI Vision:

```python
from openai import OpenAI
import base64

client = OpenAI(api_key="...", base_url="...")

with open("screenshot.png", "rb") as f:
    base64_image = base64.b64encode(f.read()).decode()

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{
        "role": "user",
        "content": [
            {"type": "text", "text": "Mô tả màn hình này"},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
        ]
    }]
)

print(response.choices[0].message.content)
```

## Công nghệ sử dụng

- **discord.py** - Tương tác với Discord
- **pywinauto** - Điều khiển cửa sổ Windows
- **pyautogui** - Image Recognition và điều khiển chuột/bàn phím
- **mss** - Chụp màn hình nhanh
- **OpenAI API** - AI Vision để kiểm tra trạng thái màn hình
- **asyncio** - Xử lý bất đồng bộ, không block bot

## Lưu ý

- 🚫 Không di chuyển chuột trong khi bot đang chạy
- 🚫 Không che khuất cửa sổ PIDtoolbox
- ✅ Bot chạy tốt nhất trên màn hình chính (primary monitor)
- ✅ File `.bbl` tự động xóa sau khi xử lý xong
- ✅ AI Vision chỉ là lớp kiểm tra phụ, bot vẫn chạy nếu AI lỗi

## License

MIT License
