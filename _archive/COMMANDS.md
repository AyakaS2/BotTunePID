# 📟 Danh sách lệnh hữu ích - Useful Commands

## 🔧 Cài đặt (Installation)

### Tạo môi trường ảo:
```powershell
python -m venv venv
```

### Kích hoạt venv:
```powershell
.\venv\Scripts\Activate
```

### Tắt venv:
```powershell
deactivate
```

### Cài đặt thư viện:
```powershell
pip install -r requirements.txt
```

### Nâng cấp pip:
```powershell
python -m pip install --upgrade pip
```

---

## 🤖 Chạy Bot (Run Bot)

### Chạy bot bình thường:
```powershell
python bot.py
```

### Chạy bot với venv:
```powershell
.\venv\Scripts\Activate
python bot.py
```

### Chạy bot trong nền (background):
```powershell
Start-Process python -ArgumentList "bot.py" -WindowStyle Hidden
```

### Dừng bot:
```
Ctrl + C
```

---

## 🧪 Testing

### Test ảnh template:
```powershell
python test_templates.py
```

### Test clipboard (pyperclip):
```powershell
python test_clipboard.py
```

### Test import thư viện:
```powershell
python -c "import discord; import pyautogui; import mss; from openai import OpenAI; print('OK')"
```

### Test pyautogui tìm ảnh:
```powershell
python -c "import pyautogui; print(pyautogui.locateOnScreen('assets/OpenFile.png', confidence=0.8))"
```

### Test OpenAI API:
```powershell
python -c "from openai import OpenAI; c = OpenAI(); print(c.models.list().data[0])"
```

---

## 📂 Quản lý File

### Liệt kê file trong thư mục:
```powershell
Get-ChildItem
```

### Liệt kê file ảnh trong assets:
```powershell
Get-ChildItem -Path "assets" -Filter "*.png"
```

### Xem nội dung file .env:
```powershell
Get-Content .env
```

### Copy file .env.example thành .env:
```powershell
Copy-Item .env.example .env
```

### Mở file với Notepad:
```powershell
notepad .env
```

### Xóa tất cả file __pycache__:
```powershell
Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force
```

---

## 🔍 Kiểm tra (Debug)

### Xem phiên bản Python:
```powershell
python --version
```

### Xem danh sách thư viện đã cài:
```powershell
pip list
```

### Xem thông tin một thư viện:
```powershell
pip show discord.py
```

### Kiểm tra biến môi trường:
```powershell
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('DISCORD_TOKEN:', os.getenv('DISCORD_TOKEN')[:10] if os.getenv('DISCORD_TOKEN') else 'NOT SET')"
```

### Xem log của bot (nếu có):
```powershell
Get-Content bot.log -Tail 50
```

### Chụp màn hình để test:
```powershell
python -c "import mss; with mss.mss() as sct: sct.shot(output='test_screenshot.png'); print('Screenshot saved')"
```

---

## 🔧 Bảo trì (Maintenance)

### Cập nhật tất cả thư viện:
```powershell
pip install --upgrade -r requirements.txt
```

### Xuất danh sách thư viện:
```powershell
pip freeze > requirements.txt
```

### Kiểm tra thư viện lỗi thời:
```powershell
pip list --outdated
```

### Dọn dẹp cache của pip:
```powershell
pip cache purge
```

### Kiểm tra kích thước thư mục venv:
```powershell
(Get-ChildItem -Path venv -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
```

---

## 📊 Giám sát (Monitoring)

### Xem tiến trình Python đang chạy:
```powershell
Get-Process python
```

### Xem RAM sử dụng của bot:
```powershell
Get-Process python | Select-Object ProcessName, @{Name='RAM (MB)';Expression={[math]::Round($_.WorkingSet/1MB, 2)}}
```

### Xem CPU usage:
```powershell
Get-Process python | Select-Object ProcessName, CPU
```

### Kill tiến trình bot (nếu bị treo):
```powershell
Get-Process python | Stop-Process -Force
```

---

## 🧹 Dọn dẹp (Clean Up)

### Xóa file log trong C:\rea_logs:
```powershell
Remove-Item "C:\rea_logs\*" -Force
```

### Xóa thư mục venv:
```powershell
Remove-Item -Recurse -Force venv
```

### Xóa tất cả file .pyc:
```powershell
Get-ChildItem -Recurse -Filter "*.pyc" | Remove-Item -Force
```

### Xóa screenshot test:
```powershell
Remove-Item test_screenshot.png -ErrorAction SilentlyContinue
```

---

## 🔄 Git (nếu dùng)

### Khởi tạo Git:
```powershell
git init
```

### Thêm file vào Git:
```powershell
git add .
```

### Commit:
```powershell
git commit -m "Initial commit"
```

### Xem trạng thái:
```powershell
git status
```

### Xem log:
```powershell
git log --oneline
```

---

## 🎮 Discord Bot

### Lệnh trong Discord:
```
!tune
```
(kèm file .bbl)

### Xem danh sách lệnh (nếu có):
```
!help
```

---

## 🚀 Nâng cao (Advanced)

### Chạy bot với log chi tiết:
```powershell
python bot.py > bot.log 2>&1
```

### Chạy bot với debug mode (nếu thêm):
```powershell
$env:DEBUG="true"; python bot.py
```

### Profile performance:
```powershell
python -m cProfile -o bot.profile bot.py
```

### Xem profile:
```powershell
python -c "import pstats; p = pstats.Stats('bot.profile'); p.sort_stats('cumulative').print_stats(20)"
```

---

## 📦 Export/Import

### Tạo file zip dự án (không bao gồm venv):
```powershell
Compress-Archive -Path *.py,*.md,*.txt,.env.example,requirements.txt,assets -DestinationPath BotTunePid_backup.zip
```

### Giải nén:
```powershell
Expand-Archive -Path BotTunePid_backup.zip -DestinationPath BotTunePid_restored
```

---

## 🔑 Bảo mật (Security)

### Kiểm tra file .env có bị commit nhầm không:
```powershell
git ls-files | Select-String ".env$"
```
(Nếu có kết quả → NGUY HIỂM!)

### Tạo token ngẫu nhiên (nếu cần):
```powershell
[Convert]::ToBase64String((1..32 | ForEach-Object {Get-Random -Minimum 0 -Maximum 256}))
```

---

## 📝 Ghi chú

- Luôn **kích hoạt venv** trước khi chạy bot: `.\venv\Scripts\Activate`
- Không commit file `.env` lên Git
- Backup file `.env` trước khi cập nhật
- Test ảnh template sau khi thay đổi giao diện PIDtoolbox

---

## 🆘 Khẩn cấp (Emergency)

### Bot bị treo, kill ngay:
```powershell
Get-Process python | Stop-Process -Force
```

### Xóa tất cả, cài lại từ đầu:
```powershell
Remove-Item -Recurse -Force venv
python -m venv venv
.\venv\Scripts\Activate
pip install -r requirements.txt
```

### Reset file .env:
```powershell
Copy-Item .env.example .env -Force
notepad .env
```

---

**Lưu file này để tham khảo nhanh! 📌**
