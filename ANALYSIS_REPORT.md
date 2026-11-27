# BÁO CÁO PHÂN TÍCH DỰ ÁN BotTunePid

> **Ngày tạo:** 2026-10-29  
> **Phiên bản phân tích:** bot.py v4.0.0  
> **Mục đích:** Tài liệu chi tiết để AI không có quyền truy cập codebase hiểu được cách hoạt động

---

## MỤC LỤC

1. [Tổng quan](#1-tổng-quan)
2. [Hằng số & Config](#2-hằng-số--config)
3. [Luồng User (end-to-end)](#3-luồng-user-end-to-end)
4. [Luồng RPA (từng bước)](#4-luồng-rpa-từng-bước)
5. [AI Vision Layer](#5-ai-vision-layer)
6. [Image Recognition Layer](#6-image-recognition-layer)
7. [Quản lý State](#7-quản-lý-state)
8. [Slash Commands](#8-slash-commands)
9. [Config Management](#9-config-management)
10. [Error Handling & Logging](#10-error-handling--logging)
11. [Dependencies](#11-dependencies)
12. [Sơ đồ Luồng](#12-sơ-đồ-luồng)
13. [Phát Hiện](#13-phát-hiện)
14. [Checklist Điểm Chưa Chắc Chắn](#14-checklist-điểm-chưa-chắc-chắn)

---

## 📂 BƯỚC 1 — CÂY THƯ MỤC

```
BotTunePid/
├── bot.py                          # Entry point chính - Discord bot + RPA workflow
├── config.json                     # Cấu hình AI (API key, base URL, model)
├── requirements.txt                # Dependencies Python
├── .env                            # Biến môi trường (DISCORD_TOKEN, OWNER_ID, etc.)
├── .env.example                    # Template cho .env
├── .gitignore                      # Git ignore rules
├── 5.9.0                           # File text (6 dòng, chưa rõ mục đích)
├── README.md                       # Hướng dẫn sử dụng (phiên bản cũ v3.0.1)
├── assets/                         # Thư mục chứa ảnh template cho Image Recognition
│   ├── Cancel.png
│   ├── Ok.png
│   ├── OpenFile.png
│   ├── README.md                   # Hướng dẫn chụp ảnh template
│   ├── Reset.png
│   ├── ResetSRT.png
│   ├── Run.png
│   ├── SelectAll.png
│   ├── StepRespTool.png
│   ├── Y corr d.png
│   ├── Y corr e.png
│   └── YesRessetapp.png
├── [BACKUP FILES - KHÔNG ĐỌC]      # Các file *_backup.py, *v2*, *v3*, CHANGELOG, BUGFIX docs
└── [TEST FILES]                     # test_*.py - Không phải production code
```

**Entry Point:** `bot.py` - Chạy bằng `python bot.py`

**File quan trọng:**
- `bot.py` (959 dòng) - Toàn bộ logic bot, RPA, AI Vision
- `config.json` - Cấu hình AI runtime (có thể thay đổi qua slash commands)
- `.env` - Biến môi trường nhạy cảm (token, owner ID)
- `assets/*.png` - Template ảnh cho image recognition

**Assets (12 file PNG):**
- Cancel.png, Ok.png, OpenFile.png, Reset.png, ResetSRT.png, Run.png
- SelectAll.png, StepRespTool.png, Y corr d.png, Y corr e.png, YesRessetapp.png
- README.md (hướng dẫn)

---

## 1. TỔNG QUAN

### 1.1. Entry Point

**File:** `bot.py:948-958`

```python
if __name__ == "__main__":
    print("🚀 Đang khởi động Discord Bot v4.0.0...")
    print(f"📁 LOG_DIR: {LOG_DIR}")
    print(f"📂 ASSETS_DIR: {ASSETS_DIR}")
    print(f"⚙️  CONFIG_FILE: {CONFIG_FILE}")
    
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        print(f"❌ Lỗi khởi động bot: {e}")
```

Bot khởi động bằng `bot.run(DISCORD_TOKEN)`, load token từ `.env`.

### 1.2. Cách Bot Khởi Động

1. **Load environment** (`bot.py:22`) - `load_dotenv()` từ `.env`
2. **Đọc config** (`bot.py:25-32`) - Channel IDs, Owner ID, paths
3. **Tạo thư mục LOG_DIR** (`bot.py:39`) - `C:/rea_logs/` (nếu chưa có)
4. **Khởi tạo Discord Bot** (`bot.py:71-74`) - intents: message_content, members
5. **Event `on_ready`** (`bot.py:887-934`) - Sync slash commands, setup nút "Start Tuning"
6. **Lắng nghe interactions** - Button clicks, slash commands

### 1.3. Danh Sách Slash Commands

| Command | Mô tả | Phân Quyền | Params | Kênh Giới Hạn |
|---------|-------|------------|--------|---------------|
| `/tune` | Tải file BBL và chạy RPA | Tất cả users | `file: discord.Attachment` | Kênh tune riêng |
| `/end` | Xóa kênh tune hiện tại | Owner hoặc chủ kênh | Không | Trong CATEGORY_TUNE_CHANNELS |
| `/screen` | Chụp toàn màn hình | **Chỉ Owner** | Không | Bất kỳ |
| `/click` | AI tìm và click ngay | **Chỉ Owner** | `description: str` | Bất kỳ |
| `/set_url` | Set OpenAI Base URL | **Chỉ Owner** | `url: str` | CHANNEL_CONFIG (1563929904624443442) |
| `/set_key` | Set OpenAI API Key | **Chỉ Owner** | `key: str` | CHANNEL_CONFIG |
| `/set_model` | Set OpenAI Model | **Chỉ Owner** | `model: str` | CHANNEL_CONFIG |

**Button UI:**
- **Start Tuning Button** (`bot.py:571-660`) - Tạo kênh tune riêng cho user

### 1.4. Biến Môi Trường (.env)

**Tên biến (chỉ tên, không in giá trị):**

| Biến | Ý Nghĩa | Bắt Buộc | Đọc Từ |
|------|---------|----------|--------|
| `DISCORD_TOKEN` | Token bot Discord | ✅ Có | `.env` → `bot.py:25` |
| `OWNER_ID` | Discord User ID của owner | ✅ Có (default 0) | `.env` → `bot.py:32` |
| `OPENAI_API_KEY` | API key cho AI Vision | ❌ Không (fallback từ config.json) | `.env` → `config.json` |
| `OPENAI_BASE_URL` | Base URL cho API | ❌ Không (default OpenAI) | `.env` → `config.json` |
| `OPENAI_MODEL` | Model AI dùng cho Vision | ❌ Không (default gpt-4o) | `.env` → `config.json` |

**Ưu tiên config:** `config.json` > `.env` (AI config được đọc từ `config.json` trước, nếu không có mới fallback `.env`)

---

## 2. HẰNG SỐ & CONFIG

### 2.1. Bảng Tất Cả Hằng Số

| Tên | Giá Trị | File:Line | Dùng Ở Đâu | Ý Nghĩa |
|-----|---------|-----------|------------|---------|
| `CHANNEL_START_TUNING` | `1561399955493494925` | `bot.py:29` | `on_ready()` | Kênh gửi nút "Start Tuning" |
| `CATEGORY_TUNE_CHANNELS` | `1561399892885250098` | `bot.py:30` | Tạo/tìm kênh tune | Category chứa kênh tune của users |
| `CHANNEL_CONFIG` | `1563929904624443442` | `bot.py:31` | `/set_*` commands | Kênh duy nhất được dùng `/set_url`, `/set_key`, `/set_model` |
| `OWNER_ID` | `int(os.getenv("OWNER_ID", "0"))` | `bot.py:32` | Screenshot, `/screen`, `/click` | ID Discord của owner (full quyền) |
| `LOG_DIR` | `Path("C:/rea_logs")` | `bot.py:35` | Save file `.bbl` | Thư mục lưu file tải xuống |
| `PIDTOOLBOX_PATH` | `r"C:\Program Files\PIDToolboxPro\application\PIDtoolboxPro.exe"` | `bot.py:36` | `launch_pidtoolbox()` | Đường dẫn exe của PIDtoolbox |
| `ASSETS_DIR` | `Path("assets")` | `bot.py:37` | `wait_and_click()` | Thư mục chứa ảnh template |
| `CONFIG_FILE` | `Path("config.json")` | `bot.py:26` | Load/save AI config | File cấu hình AI |
| `max_width` (resize) | `1024` | `bot.py:135` (param default) | `resize_image_for_ai()` | Chiều rộng tối đa ảnh gửi AI |
| `timeout` (wait_and_click) | `15` | `bot.py:299` (param default) | Image recognition | Thời gian chờ tìm ảnh (giây) |
| `confidence` (wait_and_click) | `0.8` | `bot.py:299` (param default) | Image recognition | Độ tin cậy khớp ảnh (0.0-1.0) |
| `max_tokens` (AI) | `50` | `bot.py:226` | `ask_ai_for_coordinates()` | Token tối đa cho AI response |
| `sleep` (after click) | `0.3` | `bot.py:279` | AI click | Delay sau khi click (giây) |
| `sleep` (focus wait) | `0.5` | `bot.py:106`, `178`, `390` | Focus window | Chờ cửa sổ ổn định |
| `sleep` (splash screen) | `5` | `bot.py:382` | `launch_pidtoolbox()` | Chờ splash screen biến mất |
| `sleep` (data loading) | `5` | `bot.py:506` | RPA workflow | Chờ app load dữ liệu log |
| `sleep` (chart loading) | `5` | `bot.py:560` | RPA workflow | Chờ biểu đồ vẽ xong |
| `sleep` (paste delay) | `0.3`, `0.5`, `2` | `bot.py:472-480` | Paste file path | Delay clipboard operations |
| `sleep` (retry interval) | `0.5` | `bot.py:331` | `wait_and_click()` | Delay giữa các lần thử |

### 2.2. Tọa Độ & Magic Numbers

**KHÔNG CÓ** tọa độ cứng trong code hiện tại. Tất cả tọa độ được tính động qua:
- **Image Recognition** (pyautogui.locateOnScreen)
- **AI Vision** (tọa độ % → pixel)

### 2.3. Cờ Boolean & Điều Kiện

| Cờ/Logic | File:Line | Ý Nghĩa |
|----------|-----------|---------|
| `is_pidtoolbox_running()` | `bot.py:400-406` | Kiểm tra app đã chạy chưa |
| `user_id == OWNER_ID` | `bot.py:91`, `256` | Phân quyền screenshot (Owner: full screen, User: window only) |
| `select_all_found` | `bot.py:488-502` | Optional: chỉ click nếu có nhiều session trong file |
| `y_corr_found` | `bot.py:551-556` | Optional: chỉ click nếu checkbox chưa được tick |

---

## 3. LUỒNG USER (END-TO-END)

### Trace: Bấm "Start Tuning" → Upload File → `/tune` → RPA → Kết Quả → `/end`

#### **BƯỚC 1: User bấm nút "Start Tuning"**

- **Event:** Button click `custom_id="start_tuning_btn"`
- **Callback:** `StartTuningButton.start_tuning_callback()` (`bot.py:578-659`)
- **Logic:**
  1. Defer response (ephemeral)
  2. Normalize tên user: lowercase, remove special chars, replace spaces with `-` (`bot.py:594-601`)
  3. Tìm kênh tune cũ trong `CATEGORY_TUNE_CHANNELS` (`bot.py:606-616`)
     - Nếu có: trả link kênh cũ
     - Nếu không: tạo kênh mới
  4. Tạo kênh mới với overwrites (`bot.py:627-638`):
     - `guild.default_role`: read_messages=False (ẩn với mọi người)
     - `interaction.user`: read_messages=True, send_messages=True
     - `guild.me` (bot): read_messages=True, send_messages=True
  5. Gửi welcome message vào kênh (`bot.py:647-653`)
- **State:** Không lưu state, chỉ tạo kênh Discord
- **Async:** Dùng `await guild.create_text_channel()`

#### **BƯỚC 2: User upload file .bbl và gõ `/tune`**

- **Event:** Slash command `/tune file:attachment`
- **Handler:** `tune_command()` (`bot.py:701-739`)
- **Logic:**
  1. Defer response
  2. Validate extension `.bbl` (`bot.py:709-711`)
  3. Download file về `LOG_DIR / file.filename` (`bot.py:717`)
  4. Gọi `run_rpa_workflow()` (`bot.py:723`)
  5. Nếu thành công: chụp screenshot và gửi (`bot.py:726-736`)
- **State:** File lưu tại `C:/rea_logs/{filename}.bbl`
- **Async:** `await file.save()`, `await run_rpa_workflow()`

#### **BƯỚC 3: RPA Workflow chạy**

- **Function:** `run_rpa_workflow()` (`bot.py:410-567`)
- **Chi tiết:** Xem phần 4

#### **BƯỚC 4: Trả kết quả**

- **Screenshot:** `take_screenshot()` (`bot.py:81-132`)
  - Owner: full screen (monitor 1)
  - User: chỉ cửa sổ PIDtoolbox
- **Send:** `interaction.followup.send()` với Discord.File
- **Filename:** `result_{timestamp}.png`

#### **BƯỚC 5: User gõ `/end`**

- **Handler:** `end_command()` (`bot.py:797-825`)
- **Logic:**
  1. Kiểm tra kênh thuộc `CATEGORY_TUNE_CHANNELS` (`bot.py:804-808`)
  2. Kiểm tra quyền (Owner hoặc chủ kênh) (`bot.py:811-816`)
  3. Xóa kênh sau 2s (`bot.py:822`)
- **State cleanup:** Không có (Discord tự xóa kênh)

---

## 4. LUỒNG RPA (TỪNG BƯỚC)

### Function: `run_rpa_workflow(interaction, log_file_path)`
**Signature:** `async def run_rpa_workflow(interaction, log_file_path: Path) -> bool`  
**File:** `bot.py:410-567`

---

### **BƯỚC 0: Kiểm tra & Mở App**

**Mục tiêu:** Đảm bảo PIDtoolbox đang chạy và focused

**Logic:**
```python
# bot.py:433-454
app_running = await asyncio.to_thread(is_pidtoolbox_running)

if not app_running:
    current_app = await launch_pidtoolbox()  # Mở app mới
else:
    # Focus app cũ
    await asyncio.to_thread(focus)
```

**Sub-functions:**
- `is_pidtoolbox_running()` (`bot.py:400-406`)
  - Dùng `pywinauto.Application.connect(title_re=".*PIDtoolbox.*", timeout=2)`
  - Return `True` nếu tìm thấy, `False` nếu exception
- `launch_pidtoolbox()` (`bot.py:339-397`)
  - Kill process cũ bằng `psutil` (`bot.py:354-365`)
  - Kill window bằng `pywinauto` (`bot.py:368-374`)
  - Launch: `subprocess.Popen([PIDTOOLBOX_PATH])` (`bot.py:378`)
  - **Sleep 5s** cho splash screen biến mất (`bot.py:382`)
  - Focus và maximize (`bot.py:385-391`)

**Xử lý lỗi:**
- Nếu không mở được app: `return False` → followup "Khong mo duoc PIDtoolbox!"

**Status update:** `await interaction.edit_original_response(content="Dang mo PIDtoolbox...")`

---

### **BƯỚC 1: Click "Open File"**

**Mục tiêu:** Click nút "Open File" trên toolbar

**Function:** `wait_and_click("OpenFile.png", timeout=5, confidence=0.8)` (`bot.py:458`)

**Logic Image Recognition:**
- Template: `assets/OpenFile.png`
- Confidence: `0.8`
- Timeout: `5` giây
- Nếu không tìm thấy: `return False`

**Xử lý lỗi:**
- `bot.py:459-461`: followup "KHONG TIM THAY OpenFile.png..."
- `return False` → dừng workflow

**Status:** "Buoc 1/7: Mo file..."

**Sleep:** `await asyncio.sleep(1)` sau khi click (chờ dialog hiện)

---

### **BƯỚC 2: Paste File Path**

**Mục tiêu:** Nhập đường dẫn file vào dialog (KHÔNG dùng Image Recognition, chỉ dùng phím tắt)

**Function:** `paste_and_enter()` (`bot.py:468-481`)

**Logic:**
```python
# bot.py:471-479
pyperclip.copy(str(log_file_path))  # Copy đường dẫn vào clipboard
time.sleep(0.3)
pyautogui.hotkey('ctrl', 'v')       # Paste
time.sleep(0.5)
pyautogui.press('enter')            # Enter để xác nhận
time.sleep(2)                        # Chờ file load
```

**Tham số:**
- Path: `log_file_path` (Path object)
- Sleep: 0.3s (sau copy), 0.5s (sau paste), 2s (sau enter)

**Sub-functions:**
- `pyperclip.copy()` - Copy vào clipboard
- `pyautogui.hotkey()` - Giả lập phím tắt
- `pyautogui.press()` - Nhấn phím đơn

**Xử lý lỗi:** KHÔNG CÓ (giả định paste luôn thành công)

**Status:** "Buoc 2/7: Nhap duong dan file..."

---

### **BƯỚC 3: Select All (Optional)**

**Mục tiêu:** Nếu file có nhiều session, click "Select All" → "OK"

**Logic:**
```python
# bot.py:487-502
select_all_found = await wait_and_click("SelectAll.png", timeout=5, confidence=0.8)

if select_all_found:
    await asyncio.sleep(0.5)
    ok_found = await wait_and_click("Ok.png", timeout=3, confidence=0.8)
    if not ok_found:
        # FAIL - return False
    await asyncio.sleep(1)
else:
    # SKIP - single session file
```

**Điều kiện rẽ nhánh:**
- **Có SelectAll.png:** File nhiều session → Click SelectAll → Click OK
- **Không có:** File đơn session → Bỏ qua

**Xử lý lỗi:**
- Nếu tìm thấy SelectAll nhưng KHÔNG tìm thấy OK: `return False`

**Status:** "Buoc 3/7: Kiem tra select_all..."

**Sleep bổ sung:** `await asyncio.sleep(5)` sau bước này (`bot.py:506`) - Chờ app load dữ liệu log

---

### **BƯỚC 4: Click "Step Response Tool"**

**Mục tiêu:** Mở công cụ Step Response Tool

**Function:** `wait_and_click("StepRespTool.png", timeout=5, confidence=0.8)` (`bot.py:512`)

**Logic Image Recognition:**
- Template: `assets/StepRespTool.png`
- Confidence: `0.8`
- Timeout: `5` giây

**Xử lý lỗi:**
- Không tìm thấy: followup "KHONG TIM THAY StepRespTool.png!" → `return False`

**Status:** "Buoc 4/7: Mo Step Response Tool..."

**Sleep:** `await asyncio.sleep(2)` sau khi click

---

### **BƯỚC 5: [AI] Click File List → Ctrl+A**

**Mục tiêu:** Dùng AI Vision tìm danh sách file, click vào đó, rồi Ctrl+A để chọn tất cả

**Function:** `ask_ai_for_coordinates()` (`bot.py:523-526`)

**Tham số:**
- `description`: `"O danh sach chua ten cac file ben duoi dong chu 'select files (max 10)'"`
- `user_id`: `interaction.user.id`

**Logic:**
```python
# bot.py:522-544
coords = await ask_ai_for_coordinates(description, interaction.user.id)

if coords and coords.get('x') and coords.get('y'):
    # Click vào file list
    pyautogui.click(coords['x'], coords['y'])
    time.sleep(0.5)
    # Select all
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.5)
else:
    # AI không tìm thấy → FAIL
```

**AI Vision Details:** Xem phần 5

**Xử lý lỗi:**
- AI không trả tọa độ hợp lệ: followup "AI khong tim thay o file list!" → `return False`
- Exception trong AI: followup "Loi AI: {e}" → `return False`

**Status:** "Buoc 5/7: AI chon tat ca file..."

---

### **BƯỚC 6: Click "Y corr d" (Optional)**

**Mục tiêu:** Bật checkbox Y correction (nếu checkbox xuất hiện)

**Function:** `wait_and_click("Y corr d.png", timeout=3, confidence=0.8)` (`bot.py:551`)

**Logic:**
```python
# bot.py:551-556
y_corr_found = await wait_and_click("Y corr d.png", timeout=3, confidence=0.8)
if y_corr_found:
    print("[WORKFLOW] Clicked Y corr d.png")
    await asyncio.sleep(1)
else:
    print("[WORKFLOW] No Y corr d.png - Skipping")
```

**Điều kiện:** Optional - không fail nếu không tìm thấy

**Status:** "Buoc 6/7: Kiem tra y_corr_d..."

---

### **BƯỚC 7: Chờ Biểu Đồ Load**

**Mục tiêu:** Chờ app vẽ biểu đồ xong

**Logic:**
```python
# bot.py:559-560
await interaction.edit_original_response(content="Buoc 7/7: Cho bieu do load...")
await asyncio.sleep(5)
```

**Tham số:**
- Sleep: `5` giây (hard-coded)

**Xử lý lỗi:** KHÔNG CÓ (giả định 5s đủ)

**Status:** "Buoc 7/7: Cho bieu do load..." → "Hoan thanh quy trinh RPA!"

**Return:** `True` (thành công)

---

### **Tổng Quan Retry & Timeout**

| Bước | Timeout | Retry | Fail Behavior |
|------|---------|-------|---------------|
| 1. Open File | 5s | 0.5s interval (trong `wait_and_click`) | Return False |
| 2. Paste Path | N/A | Không retry | Không có error handling |
| 3. Select All | 5s (SelectAll), 3s (OK) | 0.5s interval | Return False nếu có SelectAll nhưng không có OK |
| 4. Step Resp Tool | 5s | 0.5s interval | Return False |
| 5. AI File List | N/A (AI timeout không rõ) | Không retry | Return False |
| 6. Y corr d | 3s | 0.5s interval | SKIP (không fail) |
| 7. Wait Chart | 5s sleep | Không | Không có validation |

---

## 5. AI VISION LAYER

### Function: `ask_ai_for_coordinates(description, user_id)`
**Signature:** `async def ask_ai_for_coordinates(description: str, user_id: int) -> dict`  
**File:** `bot.py:157-295`  
**Return:** `{"success": bool, "x": int, "y": int, "x_pct": float, "y_pct": float, "message": str}`

---

### **5.1. Luồng Xử Lý**

#### **Bước 1: Focus App** (`bot.py:171-183`)
```python
def focus_app():
    app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
    window = app.top_window()
    window.maximize()
    window.set_focus()
    time.sleep(0.5)  # Chờ cửa sổ ổn định

await asyncio.to_thread(focus_app)
```

**Lý do:** Đảm bảo chụp đúng cửa sổ app, không lộ Discord hay app khác

#### **Bước 2: Chụp Màn Hình** (`bot.py:186`)
```python
screenshot_bytes = await take_screenshot(user_id)
```

**Phân quyền:**
- `user_id == OWNER_ID`: Chụp toàn màn hình (monitor 1)
- User thường: Chỉ chụp cửa sổ PIDtoolbox

**Function:** `take_screenshot()` - Xem phần 5.3

#### **Bước 3: Resize Ảnh** (`bot.py:189`)
```python
resized_bytes = await resize_image_for_ai(screenshot_bytes, max_width=1024)
```

**Logic:**
- Nếu `img.width <= 1024`: giữ nguyên
- Nếu lớn hơn: resize về `1024px` width, giữ tỷ lệ
- Dùng `Image.Resampling.LANCZOS` (chất lượng cao)

**Cache:** KHÔNG CÓ (mỗi lần gọi AI đều resize lại)

#### **Bước 4: Lấy Kích Thước Ảnh Gốc** (`bot.py:192-197`)
```python
def get_image_size():
    img = Image.open(io.BytesIO(screenshot_bytes))  # Dùng ảnh GỐC, không phải resized
    return img.width, img.height

img_width, img_height = await asyncio.to_thread(get_image_size)
```

**Quan trọng:** Dùng ảnh GỐC để tính tọa độ pixel chính xác

#### **Bước 5: Encode Base64** (`bot.py:200`)
```python
base64_image = base64.b64encode(resized_bytes).decode('utf-8')
```

#### **Bước 6: Tạo Prompt** (`bot.py:203`)
```python
prompt = f"""Tìm {description}. TUYỆT ĐỐI KHÔNG click vào nút X (Close) hoặc nút thu nhỏ (Minimize) ở góc cửa sổ. Chỉ trả về duy nhất chuỗi JSON định dạng: {{"x_pct": 0.5, "y_pct": 0.5}}. Tuyệt đối không giải thích, không viết thêm chữ."""
```

**Prompt Template:**
- Ngắn gọn (giảm token)
- Yêu cầu JSON thuần túy (không markdown, không giải thích)
- Cảnh báo KHÔNG click nút X/Minimize

#### **Bước 7: Gọi AI** (`bot.py:206-228`)
```python
config = load_ai_config()
client = get_openai_client()

response = await asyncio.to_thread(
    lambda: client.chat.completions.create(
        model=config["OPENAI_MODEL"],
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        max_tokens=50
    )
)
```

**Tham số AI:**
- `model`: Đọc từ `config.json` (mặc định `"gemini-3.8-flash"` trong ví dụ)
- `max_tokens`: `50` (rất ít - chỉ đủ cho JSON tọa độ)
- `temperature`: KHÔNG SET (mặc định API, thường 1.0)
- `response_format`: KHÔNG SET (không dùng JSON mode)

**Đọc config từ đâu:**
```python
# bot.py:206-207
config = load_ai_config()  # Đọc config.json
client = get_openai_client()  # Tạo OpenAI client với config
```

**Ưu tiên:** `config.json` > `.env` (xem phần 9)

#### **Bước 8: Parse JSON** (`bot.py:231-248`)
```python
answer = response.choices[0].message.content.strip()
print(f"[AI] Response: {answer}")

# Strip markdown code fence nếu có
if "```json" in answer:
    answer = answer.split("```json")[1].split("```")[0].strip()
elif "```" in answer:
    answer = answer.split("```")[1].split("```")[0].strip()

data = json.loads(answer)

if "error" in data:
    return {"success": False, "message": "AI không tìm thấy"}

x_pct = float(data.get("x_pct", 0))
y_pct = float(data.get("y_pct", 0))

if x_pct == 0 or y_pct == 0:
    return {"success": False, "message": "Tọa độ không hợp lệ"}
```

**Format Response Yêu Cầu:**
```json
{"x_pct": 0.5, "y_pct": 0.5}
```

**Fallback:**
- Nếu AI lỗi (JSON không parse được): `return {"success": False, "message": "JSON error: ..."}`
- Nếu AI trả `{"error": "..."}`: `return {"success": False, "message": "AI không tìm thấy"}`
- Nếu tọa độ = 0: `return {"success": False, "message": "Tọa độ không hợp lệ"}`

**Bot có tiếp tục khi AI lỗi:** KHÔNG - RPA workflow return False ngay

#### **Bước 9: Scale Tọa Độ %** (`bot.py:251-253`)
```python
# Scale lên kích thước ảnh THỰC TẾ (cửa sổ app, không phải màn hình)
click_x = int(x_pct * img_width)
click_y = int(y_pct * img_height)
```

#### **Bước 10: Cộng Offset (User Only)** (`bot.py:256-270`)
```python
if user_id != OWNER_ID:
    def get_window_offset():
        app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
        window = app.top_window()
        rect = window.rectangle()
        return rect.left, rect.top
    
    offset_x, offset_y = await asyncio.to_thread(get_window_offset)
    click_x += offset_x
    click_y += offset_y
```

**Phân biệt Owner vs User:**
- **Owner:** Chụp full screen → tọa độ % * screen_size = tọa độ màn hình tuyệt đối → KHÔNG cần offset
- **User:** Chụp window → tọa độ % * window_size = tọa độ TRONG window → CẦN cộng window offset để ra tọa độ màn hình

**Code ở đâu:** `bot.py:256-270`

#### **Bước 11: Click** (`bot.py:276-281`)
```python
def _click():
    import time
    pyautogui.click(click_x, click_y)
    time.sleep(0.3)

await asyncio.to_thread(_click)
```

**Sleep:** `0.3s` sau khi click

#### **Bước 12: Return** (`bot.py:283-290`)
```python
return {
    "success": True,
    "x": click_x,
    "y": click_y,
    "x_pct": x_pct,
    "y_pct": y_pct,
    "message": f"Clicked ({click_x}, {click_y})"
}
```

---

### **5.2. Xử Lý Lỗi**

```python
# bot.py:292-295
except json.JSONDecodeError as e:
    return {"success": False, "message": f"JSON error: {answer}"}
except Exception as e:
    return {"success": False, "message": str(e)}
```

**Các loại lỗi:**
- `json.JSONDecodeError`: AI không trả JSON hợp lệ
- Exception khác: Network, API key sai, timeout, etc.

**Log:** Print ra console (`print(f"[AI] Response: {answer}")`)

---

### **5.3. Function: `take_screenshot(user_id)`**

**Signature:** `async def take_screenshot(user_id: int) -> bytes`  
**File:** `bot.py:81-132`

#### **Logic Phân Quyền:**

```python
# bot.py:91-125
with mss.MSS() as sct:
    if user_id == OWNER_ID:
        # Owner: Chụp toàn màn hình
        monitor = sct.monitors[1]  # Monitor 1 (primary)
        screenshot = sct.grab(monitor)
    else:
        # User: Chỉ chụp cửa sổ PIDtoolbox
        try:
            app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
            window = app.top_window()
            
            window.maximize()
            window.set_focus()
            time.sleep(0.5)
            
            rect = window.rectangle()
            
            monitor = {
                "left": rect.left,
                "top": rect.top,
                "width": rect.width(),
                "height": rect.height()
            }
            screenshot = sct.grab(monitor)
        except Exception as e:
            # NON-OWNER: KHÔNG ĐƯỢC FALLBACK FULL SCREEN!
            # Trả về ảnh trắng để báo lỗi
            img = Image.new('RGB', (800, 600), color='white')
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            return img_bytes.getvalue()
```

**Quan trọng:**
- User bình thường KHÔNG BAO GIỜ được xem full screen (bảo mật)
- Nếu không capture được window: trả ảnh trắng 800x600 (KHÔNG raise exception)

#### **Thư viện:** `mss` (MSS(), không phải mss() deprecated)

---

### **5.4. Function: `resize_image_for_ai(image_bytes, max_width)`**

**Signature:** `async def resize_image_for_ai(image_bytes: bytes, max_width: int = 1024) -> bytes`  
**File:** `bot.py:135-153`

```python
def _resize():
    img = Image.open(io.BytesIO(image_bytes))
    
    if img.width <= max_width:
        return image_bytes  # Không resize
    
    ratio = max_width / img.width
    new_height = int(img.height * ratio)
    
    img_resized = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
    
    output = io.BytesIO()
    img_resized.save(output, format='PNG')
    return output.getvalue()
```

**Tham số:**
- `max_width`: `1024` (mặc định)
- Thư viện: `PIL.Image`
- Resampling: `LANCZOS` (chất lượng cao)

**Cache:** KHÔNG CÓ

---

## 6. IMAGE RECOGNITION LAYER

### Function: `wait_and_click(image_name, timeout, confidence)`
**Signature:** `async def wait_and_click(image_name: str, timeout: int = 15, confidence: float = 0.8) -> bool`  
**File:** `bot.py:299-336`

---

### **6.1. Logic**

```python
def _find_and_click():
    import time
    
    image_path = ASSETS_DIR / image_name
    if not image_path.exists():
        print(f"[WARNING] Template không tồn tại: {image_path}")
        return False
    
    time.sleep(1.5)  # Delay ban đầu
    end_time = time.time() + timeout
    
    while time.time() < end_time:
        try:
            location = pyautogui.locateOnScreen(str(image_path), confidence=confidence)
            
            if location:
                center = pyautogui.center(location)
                pyautogui.click(center)
                print(f"[SUCCESS] Clicked {image_name} at {center}")
                return True
        
        except Exception as e:
            if "could not be found" not in str(e).lower():
                print(f"[WARNING] Error during image search: {e}")
        
        time.sleep(0.5)  # Retry interval
    
    print(f"[FAIL] Không tìm thấy {image_name}")
    return False

return await asyncio.to_thread(_find_and_click)
```

---

### **6.2. Tham Số**

| Tham Số | Mặc Định | Ý Nghĩa |
|---------|----------|---------|
| `image_name` | Bắt buộc | Tên file trong `assets/` (vd: `"OpenFile.png"`) |
| `timeout` | `15` | Thời gian tối đa tìm ảnh (giây) |
| `confidence` | `0.8` | Độ tin cậy khớp ảnh (0.0 - 1.0), 0.8 = 80% giống |

**Ảnh Template Dùng Ở Bước Nào:**

| Bước RPA | Template | Confidence | Timeout | Bắt Buộc |
|----------|----------|------------|---------|----------|
| Bước 1 | `OpenFile.png` | 0.8 | 5s | ✅ Có |
| Bước 3 | `SelectAll.png` | 0.8 | 5s | ❌ Không (optional) |
| Bước 3 | `Ok.png` | 0.8 | 3s | ✅ Có (nếu có SelectAll) |
| Bước 4 | `StepRespTool.png` | 0.8 | 5s | ✅ Có |
| Bước 6 | `Y corr d.png` | 0.8 | 3s | ❌ Không (optional) |

**Ảnh Không Dùng (Nằm trong assets nhưng không xuất hiện trong code):**
- `Cancel.png`, `Reset.png`, `ResetSRT.png`, `Run.png`, `Y corr e.png`, `YesRessetapp.png`

---

### **6.3. Retry Logic**

**Initial delay:** `time.sleep(1.5)` trước khi bắt đầu tìm (`bot.py:313`)

**Loop:**
```python
while time.time() < end_time:
    # Try locate
    # ...
    time.sleep(0.5)  # Retry interval
```

**Tổng số lần thử:** `timeout / 0.5` lần (vd: timeout=15s → 30 lần thử)

**Giữa các lần thử:** Sleep `0.5s`

---

### **6.4. Multi-Monitor & Region**

**Multi-monitor:** KHÔNG XỬ LÝ  
**Region:** KHÔNG XỬ LÝ (tìm trên toàn màn hình)

`pyautogui.locateOnScreen()` mặc định tìm trên tất cả màn hình

---

### **6.5. Không Tìm Thấy Ảnh**

**Return:** `False` (KHÔNG raise exception)

**AI Fallback:** KHÔNG CÓ  
Image Recognition và AI Vision là 2 lớp độc lập:
- Image Recognition: Tìm nút cố định (OpenFile, StepRespTool, OK)
- AI Vision: Tìm element động (file list) - CHỈ dùng ở bước 5

**Exception handling:**
```python
except Exception as e:
    if "could not be found" not in str(e).lower():
        print(f"[WARNING] Error during image search: {e}")
```

Chỉ log exception KHÔNG phải "could not be found" (đó là lỗi bình thường khi ảnh chưa xuất hiện)

---

## 7. QUẢN LÝ STATE

### **7.1. State Per-User/Channel**

**Lưu ở đâu:** KHÔNG LƯU STATE TRONG BOT

Bot hoàn toàn **stateless** về mặt user session. Mọi state được quản lý bởi Discord:
- **Kênh Discord** = session container
- **File .bbl** lưu tại `C:/rea_logs/` = state file
- **Global app reference** (`current_app`) = state app hiện tại (xem 7.2)

### **7.2. Global State**

**Biến global:**
```python
# bot.py:77
current_app = None
```

**Sử dụng:**
```python
# bot.py:429, 437
global current_app

if not app_running:
    current_app = await launch_pidtoolbox()
```

**Mục đích:** Lưu reference tới `pywinauto.Application` object

**Vấn đề:** Nếu có 2 users cùng gọi `/tune` đồng thời, `current_app` sẽ bị ghi đè

---

### **7.3. Race Condition**

**Có race condition không:** ✅ CÓ

**Kịch bản:**
1. User A gọi `/tune` → `current_app = app_A`
2. User B gọi `/tune` → `current_app = app_B` (ghi đè)
3. User A tiếp tục workflow → app có thể không đúng

**Có lock không:** ❌ KHÔNG

**Giải pháp hiện tại:** Không có (code giả định chỉ 1 user chạy tại 1 thời điểm)

---

### **7.4. Tạo/Xóa State**

**Tạo:**
- Kênh: Khi user bấm "Start Tuning" (`StartTuningButton.start_tuning_callback`)
- File `.bbl`: Khi user gọi `/tune` (`tune_command`)
- `current_app`: Khi `launch_pidtoolbox()` thành công

**Xóa:**
- Kênh: Khi user gọi `/end` hoặc owner xóa thủ công
- File `.bbl`: KHÔNG TỰ ĐỘNG XÓA (nằm lại trong `C:/rea_logs/`)
- `current_app`: KHÔNG XÓA (vẫn giữ reference cũ)

**Cleanup:**
```python
# KHÔNG TÌM THẤY code cleanup file .bbl
# Bot KHÔNG tự động xóa file sau khi xử lý xong
```

---

### **7.5. Bot Restart**

**Khi bot restart:**
- `current_app = None` (reset về None)
- File `.bbl` vẫn nằm trong `C:/rea_logs/` (không bị xóa)
- Kênh Discord vẫn tồn tại (Discord quản lý)
- PIDtoolbox app VẪN CHẠY (không bị đóng)

**Khôi phục state:** KHÔNG CÓ  
Bot không có persistence layer, không load lại state cũ

---

## 8. SLASH COMMANDS

### **8.1. Command: `/tune`**

**Signature:**
```python
@bot.tree.command(name="tune", description="Tải file BBL và chạy quy trình RPA")
@app_commands.describe(file="File .bbl cần xử lý")
async def tune_command(interaction: discord.Interaction, file: discord.Attachment):
```

**File:** `bot.py:701-739`

**Params:**
- `file`: `discord.Attachment` (type hint)

**Decorator:**
- KHÔNG có `owner_only`
- KHÔNG có `guild_only`
- KHÔNG check kênh hiện tại

**Logic:**
1. Defer response (`await interaction.response.defer()`)
2. Validate extension: `if not file.filename.endswith('.bbl'): return`
3. Download file: `await file.save(log_file_path)`
4. Run RPA: `success = await run_rpa_workflow(interaction, log_file_path)`
5. Chụp ảnh kết quả: `screenshot = await take_screenshot(interaction.user.id)`
6. Send file: `await interaction.followup.send(file=discord.File(...))`

**Response:**
- Trả về Discord.File với screenshot (PNG)
- Filename: `result_{timestamp}.png`

**Side Effects:**
- Tạo file `.bbl` trong `C:/rea_logs/`
- Launch/focus PIDtoolbox app
- Ghi đè `current_app` global

---

### **8.2. Command: `/end`**

**Signature:**
```python
@bot.tree.command(name="end", description="Xóa kênh tune hiện tại")
async def end_command(interaction: discord.Interaction):
```

**File:** `bot.py:797-825`

**Params:** Không

**Decorator:** Không (check quyền trong code)

**Logic:**
1. Defer ephemeral
2. Check kênh thuộc `CATEGORY_TUNE_CHANNELS`: `if interaction.channel.category_id != CATEGORY_TUNE_CHANNELS: return`
3. Check quyền:
   - `is_owner = interaction.user.id == OWNER_ID`
   - `is_channel_owner = interaction.channel.permissions_for(interaction.user).read_messages`
   - Phải là 1 trong 2
4. Xóa kênh: `await interaction.channel.delete()`

**Response:**
- Ephemeral message: "Đang xóa kênh..."
- Sleep 2s trước khi xóa

**Side Effects:**
- Xóa kênh Discord
- KHÔNG xóa file `.bbl`
- KHÔNG đóng PIDtoolbox app

---

### **8.3. Command: `/screen`**

**Signature:**
```python
@bot.tree.command(name="screen", description="[Owner] Chụp toàn màn hình")
async def screen_command(interaction: discord.Interaction):
```

**File:** `bot.py:742-761`

**Params:** Không

**Decorator:** Không (check owner trong code)

**Logic:**
1. Check owner: `if interaction.user.id != OWNER_ID: return`
2. Defer
3. Chụp ảnh: `screenshot = await take_screenshot(interaction.user.id)`
4. Send: `await interaction.followup.send(file=discord.File(...))`

**Response:**
- Discord.File với screenshot
- Filename: `screen_{timestamp}.png`

**Side Effects:** Không

---

### **8.4. Command: `/click`**

**Signature:**
```python
@bot.tree.command(name="click", description="[Owner] Dùng AI tìm và click ngay")
@app_commands.describe(description="Mô tả element cần click")
async def click_command(interaction: discord.Interaction, description: str):
```

**File:** `bot.py:764-794`

**Params:**
- `description`: `str` - Mô tả element cần AI tìm

**Decorator:** Không (check owner trong code)

**Logic:**
1. Check owner
2. Defer
3. Gọi AI: `result = await ask_ai_for_coordinates(description, interaction.user.id)`
4. Nếu thành công: chụp ảnh xác nhận và gửi
5. Nếu thất bại: gửi message lỗi

**Response:**
- Thành công: File ảnh + message tọa độ
- Thất bại: Message lỗi

**Side Effects:**
- Click chuột vào vị trí AI tìm được

---

### **8.5. Command: `/set_url`**

**Signature:**
```python
@bot.tree.command(name="set_url", description="[Owner] Set OpenAI Base URL")
@app_commands.describe(url="Base URL của OpenAI API")
async def set_url_command(interaction: discord.Interaction, url: str):
```

**File:** `bot.py:828-844`

**Params:**
- `url`: `str`

**Decorator:** Không (check owner + channel trong code)

**Logic:**
1. Check owner: `if interaction.user.id != OWNER_ID: return`
2. Check channel: `if interaction.channel_id != CHANNEL_CONFIG: return`
3. Load config: `config = load_ai_config()`
4. Update: `config["OPENAI_BASE_URL"] = url`
5. Save: `save_ai_config(config)`

**Response:**
- Ephemeral: "✅ Đã set Base URL: `{url}`"

**Side Effects:**
- Ghi file `config.json`
- KHÔNG validate URL

---

### **8.6. Command: `/set_key`**

**Signature:**
```python
@bot.tree.command(name="set_key", description="[Owner] Set OpenAI API Key")
@app_commands.describe(key="API Key")
async def set_key_command(interaction: discord.Interaction, key: str):
```

**File:** `bot.py:847-863`

**Params:**
- `key`: `str`

**Decorator:** Không (check owner + channel)

**Logic:** Tương tự `/set_url`

**Response:**
- Ephemeral: "✅ Đã set API Key: `{key[:8]}...`" (mask phần còn lại)

**Side Effects:**
- Ghi file `config.json`
- KHÔNG validate key

⚠️ **RỦI RO BẢO MẬT:** Bất kỳ ai ở kênh CONFIG đều thấy được 8 ký tự đầu của key

---

### **8.7. Command: `/set_model`**

**Signature:**
```python
@bot.tree.command(name="set_model", description="[Owner] Set OpenAI Model")
@app_commands.describe(model="Tên model (vd: gpt-4o)")
async def set_model_command(interaction: discord.Interaction, model: str):
```

**File:** `bot.py:866-882`

**Params:**
- `model`: `str`

**Decorator:** Không

**Logic:** Tương tự `/set_url`, `/set_key`

**Response:**
- Ephemeral: "✅ Đã set Model: `{model}`"

**Side Effects:**
- Ghi file `config.json`
- KHÔNG validate model name

---

## 9. CONFIG MANAGEMENT

### **9.1. File: `config.json`**

**Schema:**
```json
{
  "OPENAI_API_KEY": "string",
  "OPENAI_BASE_URL": "string",
  "OPENAI_MODEL": "string"
}
```

**Ví dụ thực tế:**
```json
{
  "OPENAI_API_KEY": "sk-llmgate-***",
  "OPENAI_BASE_URL": "https://llmgate.app/v1",
  "OPENAI_MODEL": "gemini-3.8-flash"
}
```

**Keys:**
- `OPENAI_API_KEY`: API key (string, không validate)
- `OPENAI_BASE_URL`: Base URL (string, không validate URL format)
- `OPENAI_MODEL`: Model name (string, không validate model tồn tại)

**Kiểu dữ liệu:** Tất cả là `str`

---

### **9.2. Function: `load_ai_config()`**

**Signature:** `def load_ai_config() -> dict`  
**File:** `bot.py:43-55`

```python
def load_ai_config():
    """Load cấu hình AI từ file config.json"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    else:
        config = {
            "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),
            "OPENAI_BASE_URL": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            "OPENAI_MODEL": os.getenv("OPENAI_MODEL", "gpt-4o")
        }
        save_ai_config(config)
        return config
```

**Try/Except:** ❌ KHÔNG CÓ  
Nếu file tồn tại nhưng JSON invalid → bot crash

**Khi ghi lại:**
- Nếu file không tồn tại: Tạo mới từ `.env` (hoặc default)
- Nếu file tồn tại: Đọc và return (KHÔNG ghi lại)

**Validate input:** ❌ KHÔNG CÓ

**Nếu file không tồn tại lúc khởi động:**
- Tạo `config.json` mới với giá trị từ `.env`
- Nếu `.env` cũng không có: dùng default (empty string cho key, OpenAI URL cho base_url, gpt-4o cho model)

---

### **9.3. Function: `save_ai_config(config)`**

**Signature:** `def save_ai_config(config: dict) -> None`  
**File:** `bot.py:57-60`

```python
def save_ai_config(config):
    """Lưu cấu hình AI vào file"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)
```

**Try/Except:** ❌ KHÔNG CÓ  
Nếu không có quyền ghi file → bot crash

**Validate input:** ❌ KHÔNG CÓ  
Có thể ghi bất kỳ dict nào, không check schema

---

### **9.4. Function: `get_openai_client()`**

**Signature:** `def get_openai_client() -> OpenAI`  
**File:** `bot.py:62-68`

```python
def get_openai_client():
    """Lấy OpenAI client với config mới nhất"""
    config = load_ai_config()
    return OpenAI(
        api_key=config["OPENAI_API_KEY"],
        base_url=config["OPENAI_BASE_URL"]
    )
```

**Gọi mỗi lần:** ✅ CÓ - Mỗi lần gọi AI đều load config mới (không cache client)

**Lợi ích:** Cho phép thay đổi config runtime qua `/set_*` commands

---

## 10. ERROR HANDLING & LOGGING

### **10.1. Logging Chuẩn**

**Có dùng `logging` module:** ❌ KHÔNG  
Bot chỉ dùng `print()` để log

**Ví dụ:**
```python
print(f"[SCREENSHOT] Owner - Full screen")
print(f"[AI] Response: {answer}")
print(f"[WORKFLOW] Pasted file path: {log_file_path}")
print(f"[SUCCESS] Clicked {image_name} at {center}")
print(f"[FAIL] Không tìm thấy {image_name}")
```

**Format log:** `[TAG] Message`

**Tags sử dụng:**
- `[SCREENSHOT]`, `[RESIZE]`, `[AI]`, `[WORKFLOW]`, `[SUCCESS]`, `[FAIL]`, `[WARNING]`, `[APP]`, `[FOCUS]`

**Output:** Console only (không ghi file)

---

### **10.2. Try/Except Quan Trọng**

#### **A. Screenshot User (Window Capture)**

**File:** `bot.py:98-125`

```python
try:
    app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
    window = app.top_window()
    # ... chụp window
except Exception as e:
    print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
    # Trả về ảnh trắng (KHÔNG raise exception)
    img = Image.new('RGB', (800, 600), color='white')
    # ...
    return img_bytes.getvalue()
```

**Fallback:** Ảnh trắng 800x600  
**Không crash bot:** ✅

---

#### **B. AI Vision JSON Parse**

**File:** `bot.py:292-295`

```python
except json.JSONDecodeError as e:
    return {"success": False, "message": f"JSON error: {answer}"}
except Exception as e:
    return {"success": False, "message": str(e)}
```

**Fallback:** Return dict với `success=False`  
**Bot tiếp tục:** ❌ (RPA workflow return False)

---

#### **C. Image Recognition**

**File:** `bot.py:326-329`

```python
except Exception as e:
    if "could not be found" not in str(e).lower():
        print(f"[WARNING] Error during image search: {e}")
```

**Fallback:** Continue loop (retry)  
**Không crash:** ✅

---

#### **D. Main Bot Run**

**File:** `bot.py:954-957`

```python
try:
    bot.run(DISCORD_TOKEN)
except Exception as e:
    print(f"❌ Lỗi khởi động bot: {e}")
```

**Fallback:** Print lỗi và exit  
**Không retry:** ❌

---

### **10.3. Khi RPA Lỗi Giữa Chừng**

**Cleanup file `.bbl`:** ❌ KHÔNG  
File vẫn nằm trong `C:/rea_logs/`

**Báo user:** ✅ CÓ  
```python
# bot.py:566-567
except Exception as e:
    await interaction.followup.send(f"Loi RPA: {e}")
    return False
```

**Có timeout tổng (watchdog):** ❌ KHÔNG  
Chỉ có timeout riêng cho từng bước (image recognition, AI call)

---

### **10.4. Các Lỗi Không Có Try/Except**

| Function | Lỗi Tiềm Ẩn | Hậu Quả |
|----------|-------------|---------|
| `load_ai_config()` | `json.JSONDecodeError` nếu `config.json` invalid | Bot crash |
| `save_ai_config()` | `PermissionError` nếu không ghi được file | Bot crash |
| `paste_and_enter()` | `pyperclip` fail (clipboard locked) | RPA fail im lặng |
| `launch_pidtoolbox()` | `subprocess.Popen()` fail | Return `None`, bot báo lỗi |
| `get_openai_client()` | Invalid API key/URL | Exception khi gọi API |

---

## 11. DEPENDENCIES

### **11.1. Bảng Dependencies**

| Package | Version | Import Trong File | Vai Trò |
|---------|---------|-------------------|---------|
| `discord.py` | `>=2.3.2` | `bot.py:1-3` | Discord bot framework (commands, events, UI) |
| `pywinauto` | `>=0.6.8` | `bot.py:13-14` | Điều khiển cửa sổ Windows (connect, focus, maximize) |
| `pyautogui` | `>=0.9.54` | `bot.py:15` | Image recognition (`locateOnScreen`) + điều khiển chuột/phím |
| `mss` | `>=9.0.1` | `bot.py:17` | Chụp màn hình nhanh (hỗ trợ multi-monitor) |
| `Pillow` | `>=10.0.0` | `bot.py:18` | Xử lý ảnh (resize, crop, save) |
| `openai` | `>=1.12.0` | `bot.py:12` | OpenAI API client (AI Vision) |
| `python-dotenv` | `>=1.0.0` | `bot.py:11` | Load biến môi trường từ `.env` |
| `pyperclip` | `>=1.8.2` | `bot.py:16` | Copy/paste clipboard (dán file path) |
| `opencv-python` | (không có version) | **KHÔNG IMPORT** | ❌ Thừa trong `requirements.txt` |
| `psutil` | `>=5.9.0` | `bot.py:19` | Quản lý process (kill PIDtoolbox cũ) |

**Package thừa:** `opencv-python` - Có trong `requirements.txt` nhưng KHÔNG được import

**Package thiếu:** KHÔNG CÓ - Tất cả import đều có trong requirements

---

### **11.2. Kiểm Tra Khớp**

✅ **Khớp:**
- `discord` → `discord.py>=2.3.2`
- `pywinauto` → `pywinauto>=0.6.8`
- `pyautogui` → `pyautogui>=0.9.54`
- `mss` → `mss>=9.0.1`
- `PIL` (Pillow) → `Pillow>=10.0.0`
- `openai` → `openai>=1.12.0`
- `dotenv` → `python-dotenv>=1.0.0`
- `pyperclip` → `pyperclip>=1.8.2`
- `psutil` → `psutil>=5.9.0`

❌ **Thừa:**
- `opencv-python` - Không được dùng

---

### **11.3. Thư Viện Stdlib (Không Cần Cài)**

- `os`, `asyncio`, `base64`, `io`, `json`, `pathlib`, `datetime`, `subprocess`, `time`

---

## 12. SƠ ĐỒ LUỒNG

### **12.1. Luồng User Tổng Quát**

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER BƯỚC VÀO #start-tuning                   │
│                    Nhìn thấy embed + nút "Start Tuning"          │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
                    ┌───────────────┐
                    │ Bấm nút       │
                    └───────┬───────┘
                            │
                            ▼
                  ┌─────────────────────┐
                  │ Bot normalize tên   │
                  │ (remove special)    │
                  └──────────┬──────────┘
                            │
                            ▼
                   ┌────────────────────┐
                   │ Tìm kênh cũ?       │
                   └────┬───────────┬───┘
                        │           │
                    CÓ │           │ KHÔNG
                        │           │
                        ▼           ▼
                 ┌──────────┐  ┌─────────────┐
                 │ Trả link │  │ Tạo kênh mới│
                 │ kênh cũ  │  │ với perms   │
                 └──────────┘  └──────┬──────┘
                                      │
                                      ▼
                             ┌────────────────┐
                             │ Gửi welcome msg│
                             │ vào kênh       │
                             └────────┬───────┘
                                      │
┌─────────────────────────────────────▼───────────────────────────┐
│                    USER VÀO KÊNH RIÊNG                           │
│                    Upload file .bbl                              │
│                    Gõ /tune file:<attachment>                    │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
                  ┌──────────────────┐
                  │ Bot validate .bbl│
                  └─────────┬────────┘
                            │
                            ▼
                  ┌──────────────────┐
                  │ Download file    │
                  │ → C:/rea_logs/   │
                  └─────────┬────────┘
                            │
                            ▼
               ┌────────────────────────┐
               │ run_rpa_workflow()     │
               │ (xem sơ đồ 12.2)       │
               └──────────┬─────────────┘
                          │
                   ┌──────┴──────┐
                   │             │
              SUCCESS         FAIL
                   │             │
                   ▼             ▼
         ┌─────────────┐  ┌──────────┐
         │ Chụp ảnh    │  │ Send lỗi │
         │ kết quả     │  └──────────┘
         └──────┬──────┘
                │
                ▼
         ┌─────────────┐
         │ Gửi file PNG│
         │ vào Discord │
         └──────┬──────┘
                │
┌───────────────▼──────────────────────────────────────────────────┐
│              USER NHẬN KẾT QUẢ                                   │
│              Gõ /end để xóa kênh                                 │
└───────────────┬──────────────────────────────────────────────────┘
                │
                ▼
        ┌────────────────┐
        │ Bot xóa kênh   │
        │ (sau 2s)       │
        └────────────────┘
```

---

### **12.2. Luồng RPA Từng Bước (Có Nhánh)**

```
                        ┌─────────────────┐
                        │ START RPA       │
                        └────────┬────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │ App đã chạy?    │
                        └────┬───────┬────┘
                             │       │
                         CHẠY│       │CHƯA
                             │       │
                             ▼       ▼
                    ┌────────────┐ ┌──────────────┐
                    │ Focus app  │ │ Kill old app │
                    └──────┬─────┘ │ Launch new   │
                           │       │ Sleep 5s     │
                           │       └──────┬───────┘
                           │              │
                           └──────┬───────┘
                                  │
                                  ▼
                         ┌────────────────┐
                         │ BƯỚC 1         │
                         │ Click OpenFile │
                         └────┬───────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │ Tìm thấy?       │
                    └────┬───────┬────┘
                         │       │
                      YES│       │NO
                         │       │
                         ▼       ▼
                  ┌──────────┐ ┌──────────┐
                  │ Click    │ │ FAIL     │
                  │ Sleep 1s │ │ Return   │
                  └────┬─────┘ └──────────┘
                       │
                       ▼
                ┌──────────────┐
                │ BƯỚC 2       │
                │ Paste Ctrl+V │
                │ Enter        │
                │ Sleep 2s     │
                └───────┬──────┘
                        │
                        ▼
               ┌────────────────┐
               │ BƯỚC 3         │
               │ Tìm SelectAll? │
               └────┬──────┬────┘
                    │      │
                 TÌM│      │KHÔNG
                    │      │
                    ▼      │
          ┌─────────────┐  │
          │ Click       │  │
          │ SelectAll   │  │
          └──────┬──────┘  │
                 │         │
                 ▼         │
          ┌─────────────┐  │
          │ Tìm OK?     │  │
          └──┬──────┬───┘  │
             │      │      │
          YES│      │NO    │
             │      │      │
             ▼      ▼      │
      ┌─────────┐ ┌────┐  │
      │ Click OK│ │FAIL│  │
      └────┬────┘ └────┘  │
           │              │
           └──────┬───────┘
                  │
                  ▼
           ┌──────────────┐
           │ Sleep 5s     │
           │ (Load data)  │
           └───────┬──────┘
                   │
                   ▼
          ┌────────────────┐
          │ BƯỚC 4         │
          │ Click StepResp │
          └────┬───────────┘
               │
               ▼
        ┌──────────────┐
        │ Tìm thấy?    │
        └───┬──────┬───┘
            │      │
         YES│      │NO
            │      │
            ▼      ▼
      ┌─────────┐ ┌────┐
      │ Click   │ │FAIL│
      │ Sleep 2s│ └────┘
      └────┬────┘
           │
           ▼
    ┌──────────────────┐
    │ BƯỚC 5 [AI]      │
    │ ask_ai_for_coords│
    │ "file list"      │
    └─────┬────────────┘
          │
          ▼
    ┌─────────────┐
    │ AI success? │
    └───┬─────┬───┘
        │     │
     YES│     │NO
        │     │
        ▼     ▼
  ┌─────────┐ ┌────┐
  │Click    │ │FAIL│
  │Ctrl+A   │ └────┘
  │Sleep 0.5│
  └────┬────┘
       │
       ▼
  ┌────────────────┐
  │ BƯỚC 6 (opt)   │
  │ Tìm Y corr d?  │
  └────┬──────┬────┘
       │      │
    TÌM│      │KHÔNG
       │      │
       ▼      │
  ┌─────────┐ │
  │ Click   │ │
  │ Sleep 1s│ │
  └────┬────┘ │
       │      │
       └──┬───┘
          │
          ▼
    ┌─────────────┐
    │ BƯỚC 7      │
    │ Sleep 5s    │
    │ (Chart load)│
    └──────┬──────┘
           │
           ▼
    ┌──────────────┐
    │ SUCCESS      │
    │ Return True  │
    └──────────────┘
```

---

### **12.3. Luồng AI Vision (Ảnh → Resize → API → Parse → Click)**

```
┌────────────────────────────────────────────┐
│ ask_ai_for_coordinates(desc, user_id)      │
└───────────────────┬────────────────────────┘
                    │
                    ▼
           ┌────────────────┐
           │ 1. Focus app   │
           │ maximize()     │
           │ set_focus()    │
           │ sleep(0.5)     │
           └────────┬───────┘
                    │
                    ▼
           ┌────────────────────┐
           │ 2. take_screenshot │
           └─────┬──────────┬───┘
                 │          │
          OWNER │          │ USER
                 │          │
                 ▼          ▼
         ┌──────────┐  ┌──────────┐
         │Full screen│ │Window only│
         │(monitor 1)│ │+ offset  │
         └─────┬────┘  └────┬─────┘
               │            │
               └──────┬─────┘
                      │
                      ▼
            ┌─────────────────┐
            │ 3. resize_image │
            │ max_width=1024  │
            │ LANCZOS         │
            └────────┬────────┘
                     │
                     ▼
            ┌────────────────┐
            │ 4. get_size()  │
            │ (ảnh GỐC)      │
            │ img_w, img_h   │
            └────────┬───────┘
                     │
                     ▼
            ┌─────────────────┐
            │ 5. base64 encode│
            │ (ảnh RESIZED)   │
            └────────┬────────┘
                     │
                     ▼
            ┌──────────────────┐
            │ 6. Prompt AI     │
            │ "Tìm {desc}..."  │
            │ + ảnh base64     │
            └────────┬─────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │ 7. OpenAI API call   │
          │ model: config.MODEL  │
          │ max_tokens: 50       │
          └─────────┬────────────┘
                    │
                    ▼
          ┌────────────────┐
          │ 8. Parse JSON  │
          │ strip ```json  │
          │ json.loads()   │
          └────┬───────────┘
               │
               ▼
        ┌──────────────┐
        │ Valid JSON?  │
        └───┬──────┬───┘
            │      │
         YES│      │NO
            │      │
            ▼      ▼
    ┌───────────┐ ┌─────────────┐
    │Extract    │ │Return error │
    │x_pct,y_pct│ └─────────────┘
    └──────┬────┘
           │
           ▼
    ┌──────────────┐
    │ 9. Scale to  │
    │ pixel        │
    │ x = x_pct *  │
    │     img_w    │
    └───────┬──────┘
            │
            ▼
       ┌─────────────┐
       │ User?       │
       └───┬─────┬───┘
           │     │
       USER│     │OWNER
           │     │
           ▼     │
    ┌──────────┐ │
    │10. + offset│ │
    │(window pos)│ │
    └──────┬───┘ │
           │     │
           └──┬──┘
              │
              ▼
       ┌──────────────┐
       │11. Click     │
       │pyautogui.    │
       │  click(x,y)  │
       │Sleep 0.3s    │
       └──────┬───────┘
              │
              ▼
       ┌──────────────┐
       │12. Return    │
       │{success:True}│
       └──────────────┘
```

---

## 13. PHÁT HIỆN

### **13.1. 🐛 Bug Tiềm Ẩn**

#### **A. Race Condition - Global `current_app`**

**File:** `bot.py:77`, `bot.py:429`

**Vấn đề:**
```python
global current_app
current_app = await launch_pidtoolbox()
```

Nếu 2 users cùng gọi `/tune` đồng thời, `current_app` bị ghi đè.

**Hậu quả:** User A có thể thao tác trên app của User B

**Mức độ:** 🔴 Critical (nếu có nhiều users đồng thời)

---

#### **B. File `.bbl` Không Được Xóa**

**Vấn đề:** Sau khi RPA hoàn thành, file vẫn nằm trong `C:/rea_logs/`

**Hậu quả:**
- Disk đầy theo thời gian
- Rò rỉ dữ liệu user (file chứa log bay)

**Mức độ:** 🟠 Medium

---

#### **C. JSON Parse Không Try/Catch (Config)**

**File:** `bot.py:46-47`

```python
with open(CONFIG_FILE, 'r') as f:
    return json.load(f)  # Không có try/except
```

**Hậu quả:** Nếu `config.json` bị corrupt → bot crash khi khởi động

**Mức độ:** 🟠 Medium

---

#### **D. Clipboard Fail Không Được Xử Lý**

**File:** `bot.py:471-479`

```python
pyperclip.copy(str(log_file_path))  # Không try/except
```

**Hậu quả:** Nếu clipboard bị lock bởi app khác → exception → RPA fail

**Mức độ:** 🟡 Low (hiếm gặp)

---

#### **E. Path Cứng Windows**

**File:** `bot.py:36`

```python
PIDTOOLBOX_PATH = r"C:\Program Files\PIDToolboxPro\application\PIDtoolboxPro.exe"
```

**Vấn đề:** Không hoạt động nếu PIDtoolbox cài ở drive khác hoặc path khác

**Mức độ:** 🟠 Medium

---

#### **F. Không Validate Model/URL/Key**

**File:** `bot.py:828-882` (các command `/set_*`)

**Vấn đề:** Owner có thể set model/URL không tồn tại → AI sẽ fail khi gọi

**Mức độ:** 🟡 Low (chỉ ảnh hưởng owner)

---

### **13.2. ⚠️ Code Smell**

#### **A. Magic Numbers**

| Number | Location | Ý Nghĩa | Nên Làm Gì |
|--------|----------|---------|------------|
| `1.5` | `bot.py:313` | Initial delay trước khi tìm ảnh | Đưa thành constant `INITIAL_DELAY` |
| `0.5` | `bot.py:331` | Retry interval image recognition | `RETRY_INTERVAL` |
| `0.8` | Multiple | Confidence mặc định | `DEFAULT_CONFIDENCE` |
| `5` | Multiple | Sleep times | `SPLASH_SCREEN_WAIT`, `DATA_LOAD_WAIT`, `CHART_LOAD_WAIT` |
| `800, 600` | `bot.py:122` | Kích thước ảnh trắng fallback | Không cần constant (fallback size) |

---

#### **B. Function Quá Dài**

**Function:** `run_rpa_workflow()` - 157 dòng (`bot.py:410-567`)

**Vấn đề:** Khó maintain, nhiều nhánh if/else lồng nhau

**Nên:** Tách thành các functions nhỏ:
- `open_file_dialog()`
- `paste_file_path(path)`
- `handle_select_all_dialog()`
- `open_step_response_tool()`
- `select_files_with_ai()`
- `enable_y_correction()`

---

#### **C. Duplicate Code**

**Owner check lặp lại:**
```python
# bot.py:745, 768, 832, 851, 870
if interaction.user.id != OWNER_ID:
    await interaction.response.send_message("❌ Chỉ Owner!", ephemeral=True)
    return
```

**Nên:** Tạo decorator `@owner_only`

**Channel check lặp lại:**
```python
# bot.py:836, 855, 874
if interaction.channel_id != CHANNEL_CONFIG:
    await interaction.response.send_message("❌ Chỉ dùng trong kênh config!", ephemeral=True)
    return
```

**Nên:** Decorator `@config_channel_only`

---

### **13.3. 🔒 Rủi Ro Bảo Mật**

#### **A. API Key Hiển Thị 8 Ký Tự Đầu**

**File:** `bot.py:863`

```python
await interaction.response.send_message(f"✅ Đã set API Key: `{key[:8]}...`", ephemeral=True)
```

**Vấn đề:** Ephemeral message vẫn có thể bị screenshot/log

**Mức độ:** 🟡 Low (chỉ 8 chars, ephemeral)

---

#### **B. Bất Kỳ Owner Nào Cũng Dùng `/set_key`**

**Vấn đề:** Nếu có nhiều owners (qua role Discord), tất cả đều có thể đổi key

**Check hiện tại:** Chỉ check `OWNER_ID` (1 người duy nhất)

**Mức độ:** ✅ OK (chỉ 1 owner)

---

#### **C. Secret Trong `config.json`**

**Vấn đề:** File `config.json` chứa API key plaintext, không encrypted

**Mức độ:** 🟠 Medium (nếu ai đó access được server)

**Khuyến nghị:** Dùng `.env` cho secret, `config.json` chỉ cho non-secret settings

---

#### **D. Owner Có Thể Chụp Full Screen User Khác**

**Vấn đề:** Owner dùng `/screen` → chụp toàn màn hình → có thể thấy Discord, browser, etc.

**Hiện tại:** Chỉ owner được dùng `/screen`, users chỉ chụp window PIDtoolbox

**Mức độ:** ✅ OK (by design)

---

### **13.4. ⚡ Điểm Chậm**

#### **A. Sleep Cứng (Không Backoff)**

**Vấn đề:** Tất cả sleep đều hard-coded, không adaptive

**Ví dụ:**
- `time.sleep(5)` - Chờ splash screen (có thể chỉ cần 2s)
- `time.sleep(5)` - Chờ data load (có thể cần 10s)
- `time.sleep(5)` - Chờ chart (không biết chart đã xong chưa)

**Nên:** Dùng polling với timeout thay vì sleep cứng

---

#### **B. Không Có Retry Cho AI Call**

**Vấn đề:** Nếu AI call fail (network timeout, rate limit), không retry → RPA fail ngay

**Mức độ:** 🟠 Medium

---

#### **C. AI Call Không Cache**

**Vấn đề:** Mỗi lần gọi AI đều tạo client mới

```python
# bot.py:207
client = get_openai_client()  # Mỗi lần đều load config
```

**Ảnh hưởng:** Không đáng kể (load config rất nhanh)

---

#### **D. Screenshot Không Cache**

**Vấn đề:** Mỗi lần AI call đều chụp màn hình mới

**Ảnh hưởng:** Chậm nếu gọi AI nhiều lần liên tiếp (nhưng hiện tại chỉ gọi 1 lần trong workflow)

---

### **13.5. 📌 Điểm Cần Hỏi Tác Giả**

1. **File `5.9.0`**: Đây là file gì? Chứa gì? (6 dòng text ASCII)

2. **Tại sao không xóa file `.bbl` sau khi xử lý?** Có cố ý giữ lại để debug/audit không?

3. **`current_app` global**: Có dự định hỗ trợ multi-user đồng thời không? Nếu có thì cần refactor.

4. **Ảnh template không dùng**: Các file PNG như `Cancel.png`, `Reset.png`, `Run.png` - Có kế hoạch dùng trong tương lai không?

5. **Tại sao dùng `gemini-3.8-flash` trong `config.json`?** Model này có tồn tại không? (Có vẻ là model từ gateway llmgate.app)

6. **Splash screen sleep 5s**: Có cách nào detect splash screen biến mất không, thay vì sleep cứng?

7. **Chart load sleep 5s**: Làm sao biết chart đã vẽ xong? Có cách nào check không?

8. **README nói v3.0.1 nhưng bot.py nói v4.0.0**: Phiên bản thực tế là bao nhiêu?

9. **`opencv-python` trong requirements**: Có kế hoạch dùng OpenCV không? Nếu không thì nên xóa.

10. **Timeout tổng cho RPA**: Có nên thêm watchdog timeout (vd: 5 phút) cho toàn bộ workflow không?

---

### **13.6. ✅ Điểm Mạnh**

1. **Phân quyền screenshot rõ ràng**: Owner vs User được xử lý tốt, bảo mật

2. **AI Vision với tọa độ %**: Giải pháp robust, không phụ thuộc resolution

3. **Async/await đúng cách**: Tất cả blocking I/O đều dùng `asyncio.to_thread()`

4. **Optional steps**: SelectAll và Y corr d là optional, không fail nếu không có

5. **Error messages rõ ràng**: User biết chính xác step nào fail

6. **UI Button persistent**: `timeout=None` cho StartTuningButton → không expire

7. **Normalize username**: Xử lý special characters, tránh tên kênh invalid

8. **Focus app trước khi chụp**: Đảm bảo chụp đúng cửa sổ, không lộ Discord

9. **Kill process cũ trước khi launch**: Tránh multiple instances

10. **Prompt AI ngắn gọn**: Giảm token cost, max_tokens=50

---

## 14. CHECKLIST ĐIỂM CHƯA CHẮC CHẮN

### ❓ Những Điều Cần Verify

1. **File `5.9.0`:** Nội dung là gì? Có phải version file? Dùng để làm gì?

2. **Model `gemini-3.8-flash`:** Đây có phải model thật từ Google Gemini không? Hay là custom model từ llmgate.app gateway?

3. **Phiên bản thực tế:** README nói v3.0.1, bot.py nói v4.0.0 - phiên bản chính xác?

4. **Cleanup file `.bbl`:** Có cố ý giữ lại file để audit không? Hay là bug quên xóa?

5. **Multi-user support:** Bot có được thiết kế để xử lý nhiều users đồng thời không? Nếu có thì `current_app` global là bug.

6. **Splash screen timing:** 5 giây có đủ cho mọi máy không? Có máy nào cần lâu hơn?

7. **Chart rendering time:** 5 giây chờ chart load - có trường hợp nào cần lâu hơn không? Biểu đồ phức tạp?

8. **Window offset calculation:** Logic cộng offset cho User có chính xác 100% trường hợp không? (multi-monitor, DPI scaling, taskbar position)

9. **Template matching reliability:** Confidence 0.8 có đủ cho mọi theme/resolution của PIDtoolbox không?

10. **AI model fallback:** Nếu model hiện tại không khả dụng, có fallback model nào không?

11. **File naming collision:** Nếu 2 users upload cùng tên file `.bbl` → ghi đè nhau? (Không có timestamp trong filename)

12. **pywinauto backend:** Tại sao dùng `backend="uia"` thay vì `"win32"`? PIDtoolbox là WPF/UWP app?

13. **mss monitor index:** `sct.monitors[1]` luôn là primary monitor? Hay có trường hợp khác?

14. **Resize ảnh trước AI:** Có ảnh hưởng đến độ chính xác của AI không? Element nhỏ có bị mất chi tiết?

15. **Prompt AI tiếng Việt:** AI có hiểu tốt tiếng Việt không? Có nên dùng tiếng Anh?

---

## 📚 PHỤ LỤC

### A. Danh Sách File Không Đọc (Theo Yêu Cầu)

**Backup files:**
- `ai_vision_fix.py`, `apply_fix.py`, `new_workflow.py`
- `fix_final_2_bugs.py`, `fix_launch_func.py`, `fix_launch_only.py`
- `fix_splash_screen.py`, `fix_template_names.py`
- `fix_workflow_complete.py`, `replace_launch.py`

**Test files:**
- `test_clipboard.py`, `test_normalize.py`, `test_templates.py`

**Documentation (không phân tích chi tiết):**
- `BUGFIX_*.md`, `CHANGELOG*.md`, `CRITICAL_FIXES_SUMMARY.md`
- `DONE.txt`, `FINAL_2_FIXES.md`, `FIXED_*.txt`, `FIX_*.txt`
- `INDEX.md`, `PROJECT_SUMMARY.md`, `PTBlog.txt`
- `QUICKSTART.md`, `START_HERE.md`, `TEMPLATE_GUIDE.md`
- `UPGRADE_SUMMARY.txt`, `V3_*.md`, `V4.0.0_UPGRADE_GUIDE.md`
- `VERIFICATION_REPORT.md`, `COMMANDS.md`, `CHECKLIST.md`

---

### B. Biến Môi Trường Chi Tiết

**File `.env` (chỉ tên biến):**

```
DISCORD_TOKEN=***
OPENAI_API_KEY=***
OPENAI_BASE_URL=***
OPENAI_MODEL=***
OWNER_ID=***
```

**Mô tả:**
- `DISCORD_TOKEN`: Token bot Discord (bắt buộc)
- `OPENAI_API_KEY`: Fallback nếu `config.json` không có (optional)
- `OPENAI_BASE_URL`: Fallback (optional)
- `OPENAI_MODEL`: Fallback (optional)
- `OWNER_ID`: Discord user ID của owner (bắt buộc)

---

### C. Reference Nhanh - Line Numbers

**Functions quan trọng:**

| Function | Line | Mô tả |
|----------|------|-------|
| `load_ai_config()` | 43-55 | Load config.json |
| `save_ai_config()` | 57-60 | Save config.json |
| `get_openai_client()` | 62-68 | Tạo OpenAI client |
| `take_screenshot()` | 81-132 | Chụp màn hình (phân quyền) |
| `resize_image_for_ai()` | 135-153 | Resize ảnh cho AI |
| `ask_ai_for_coordinates()` | 157-295 | AI Vision tìm element |
| `wait_and_click()` | 299-336 | Image recognition |
| `launch_pidtoolbox()` | 339-397 | Mở app PIDtoolbox |
| `is_pidtoolbox_running()` | 400-406 | Check app running |
| `run_rpa_workflow()` | 410-567 | Workflow chính |
| `StartTuningButton` | 571-660 | UI Button class |
| `get_user_tune_channel()` | 662-697 | Tìm kênh tune của user |
| `/tune` | 701-739 | Command upload file |
| `/screen` | 742-761 | Command screenshot (owner) |
| `/click` | 764-794 | Command AI click (owner) |
| `/end` | 797-825 | Command xóa kênh |
| `/set_url` | 828-844 | Command config URL |
| `/set_key` | 847-863 | Command config key |
| `/set_model` | 866-882 | Command config model |
| `on_ready()` | 887-934 | Bot startup event |

---

## 🎯 TÓM TẮT EXECUTIVE

**Bot Discord này tự động hóa quy trình xử lý file log `.bbl` với app PIDtoolbox bằng RPA.**

**Công nghệ chính:**
- Discord.py (bot framework)
- pywinauto + pyautogui (RPA)
- OpenAI Vision API (AI fallback)
- mss (screenshot)

**Luồng hoạt động:**
1. User bấm "Start Tuning" → Bot tạo kênh riêng
2. User upload `.bbl` → Gõ `/tune`
3. Bot download file, mở PIDtoolbox, tự động điền form qua RPA
4. Bot chụp kết quả, gửi lại Discord
5. User gõ `/end` → Xóa kênh

**Điểm mạnh:**
- Phân quyền screenshot chặt chẽ (Owner vs User)
- AI Vision với tọa độ % (không phụ thuộc resolution)
- Async/await đúng cách

**Rủi ro:**
- Race condition (global `current_app`)
- File `.bbl` không tự động xóa
- Sleep cứng (không adaptive)
- Không hỗ trợ multi-user đồng thời

**Phiên bản:** v4.0.0 (theo `bot.py:949`)

---

**HẾT BÁO CÁO**

*Báo cáo này được tạo bởi AI với READ-ONLY access, không sửa đổi code.*

