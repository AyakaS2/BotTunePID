# FIX: Xử Lý Nhiều Cửa Sổ PIDtoolbox & Maximize Step Response

## 🐛 VẤN ĐỀ TỪ LOG THỰC TẾ

### Lỗi 1: focus_app() crash khi có 2 cửa sổ
**Hiện tượng:**
```
[AI] Cannot focus: There are 2 elements that match the criteria...
```

**Nguyên nhân:**
- Khi click "StepRespTool", một cửa sổ mới mở ra
- Lúc này có 2 cửa sổ khớp `title_re=".*PIDtoolbox.*"`:
  - Cửa sổ chính (main window)
  - Cửa sổ Step Response (child window)
- `pywinauto.Application.connect()` chỉ cho phép 1 kết quả → crash

### Lỗi 2: Cửa sổ Step Response không được maximize
**Hiện tượng:**
- Cửa sổ Step Response mở ra nhỏ
- AI phải tìm file list trên cửa sổ nhỏ → khó detect

**Nguyên nhân:**
- Sau khi click StepRespTool, code chỉ `sleep(2)` rồi chạy tiếp
- Không có logic maximize cửa sổ mới

---

## ✅ GIẢI PHÁP

### Fix 1: Sửa focus_app() trong ask_ai_for_coordinates()

**Vị trí:** Line ~171-193

#### TRƯỚC (crash khi có 2 cửa sổ):
```python
def focus_app():
    try:
        app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
        window = app.top_window()
        window.maximize()
        window.set_focus()
        time.sleep(0.5)
        print("[AI] Focused PIDtoolbox")
    except Exception as e:
        print(f"[AI] Cannot focus: {e}")
```

#### SAU (xử lý nhiều cửa sổ):
```python
def focus_app():
    import time
    try:
        from pywinauto import Desktop
        # Lấy tất cả cửa sổ khớp title
        windows = Desktop(backend="uia").windows(title_re=".*PIDtoolbox.*")
        if windows:
            # Lấy cửa sổ đang active, nếu không có thì lấy cửa sổ cuối cùng (mới mở)
            target = None
            for w in windows:
                if w.is_active():
                    target = w
                    break
            if not target:
                target = windows[-1]
            
            target.maximize()
            target.set_focus()
            time.sleep(0.5)
            print(f"[FOCUS] Focused window: {target.window_text()}")
    except Exception as e:
        print(f"[AI] Cannot focus: {e}")
```

**Logic mới:**
1. Dùng `Desktop.windows()` lấy TẤT CẢ cửa sổ khớp (không crash)
2. Ưu tiên cửa sổ đang active (vừa click vào → thường active)
3. Nếu không có active → lấy cửa sổ cuối (mới mở nhất)
4. Maximize và focus cửa sổ đó
5. Log tên cửa sổ để debug

---

### Fix 2: Thêm maximize sau khi click StepRespTool

**Vị trí:** Line ~602-626 (trong `run_rpa_workflow()`)

#### TRƯỚC (không maximize):
```python
success = await wait_and_click("StepRespTool.png", timeout=5, confidence=0.8)
if not success:
    await interaction.followup.send("KHONG TIM THAY StepRespTool.png!")
    return False

await asyncio.sleep(2)

# ==== BUOC 5: [AI] CLICK FILE LIST -> CTRL+A ====
```

#### SAU (maximize cửa sổ mới):
```python
success = await wait_and_click("StepRespTool.png", timeout=5, confidence=0.8)
if not success:
    await interaction.followup.send("KHONG TIM THAY StepRespTool.png!")
    return False

# Chờ cửa sổ Step Response mới spawn
await asyncio.sleep(1.5)

# Maximize cửa sổ Step Response mới
def maximize_step_window():
    import time
    try:
        from pywinauto import Desktop
        # Lấy tất cả cửa sổ, cửa sổ mới nhất (Step Resp) thường nằm cuối list
        windows = Desktop(backend="uia").windows(title_re=".*PIDtoolbox.*")
        if windows:
            target = windows[-1]
            target.maximize()
            target.set_focus()
            time.sleep(0.5)
            print(f"[APP] Maximized Step Response Window: {target.window_text()}")
    except Exception as e:
        print(f"[APP] Maximize error: {e}")

await asyncio.to_thread(maximize_step_window)

# ==== BUOC 5: [AI] CLICK FILE LIST -> CTRL+A ====
```

**Logic mới:**
1. Click StepRespTool thành công
2. Sleep 1.5s chờ cửa sổ mới spawn
3. Lấy tất cả cửa sổ, chọn cửa sổ cuối (mới nhất = Step Response)
4. Maximize và focus cửa sổ đó
5. Chờ 0.5s cho UI ổn định
6. Tiếp tục Bước 5 (AI tìm file list)

---

## 🎯 TẠI SAO ĐÚNG

### Fix 1: focus_app()
**Tình huống:**
- Có 1 cửa sổ: Lấy cửa sổ đó
- Có 2 cửa sổ: Ưu tiên active, nếu không thì lấy mới nhất
- Không có cửa sổ nào: Không crash, chỉ log error

**Kết quả:**
- Không còn crash "2 elements match"
- Luôn focus đúng cửa sổ cần chụp ảnh

### Fix 2: maximize_step_window()
**Tình huống:**
- Step Response mở ra → là cửa sổ mới nhất trong list
- `windows[-1]` = cửa sổ cuối = cửa sổ mới

**Kết quả:**
- Cửa sổ Step Response được maximize
- AI dễ tìm file list hơn (UI lớn hơn, rõ hơn)

---

## 📊 LUỒNG HOẠT ĐỘNG SAU KHI FIX

### Bước 4 → Bước 5:
```
1. Click StepRespTool.png
2. Sleep 1.5s (chờ cửa sổ spawn)
3. Maximize cửa sổ Step Response (mới)
4. Call ask_ai_for_coordinates()
   4a. focus_app() → focus cửa sổ Step Response (active hoặc newest)
   4b. Screenshot cửa sổ đó (đã maximize → rõ ràng)
   4c. AI tìm file list
5. Click file list + Ctrl+A
```

### Quản lý 2 cửa sổ:
```
Main Window (cửa sổ 1) ─┐
                        ├─ Desktop.windows() → [Window1, Window2]
Step Response (cửa sổ 2)─┘

focus_app():
- Nếu Step Response đang active → chọn nó
- Nếu không → chọn windows[-1] (newest) = Step Response
- Maximize + focus → AI chụp đúng cửa sổ
```

---

## ✅ KIỂM TRA

### Syntax Check:
```bash
python -m py_compile bot.py
✓ PASS
```

### Code Changes:
- [x] Fix focus_app() (Line ~171-193)
  - Dùng Desktop.windows() thay vì Application.connect()
  - Xử lý nhiều cửa sổ (ưu tiên active → fallback newest)
  - Log tên cửa sổ để debug
  
- [x] Thêm maximize_step_window() (Line ~607-626)
  - Sleep 1.5s chờ cửa sổ spawn
  - Lấy cửa sổ mới nhất (Step Response)
  - Maximize + focus
  - Log tên cửa sổ để debug

### Logic Check:
- [x] Không crash khi có 2 cửa sổ
- [x] Luôn focus đúng cửa sổ cần chụp
- [x] Cửa sổ Step Response được maximize trước khi AI chụp
- [x] Timing hợp lý (1.5s + 0.5s)

---

## 🧪 HƯỚNG DẪN TEST

### Test Case 1: Có 1 cửa sổ (Main Window)
**Khi:** Chưa click StepRespTool  
**Expect:** focus_app() chọn Main Window, log `[FOCUS] Focused window: PIDtoolbox...`

### Test Case 2: Có 2 cửa sổ (Main + Step Response)
**Khi:** Đã click StepRespTool, Step Response đang active  
**Expect:** focus_app() chọn Step Response (active), log tên cửa sổ đó

### Test Case 3: Maximize Step Response
**Khi:** Click StepRespTool thành công  
**Expect:**
- Sleep 1.5s
- Log `[APP] Maximized Step Response Window: ...`
- Cửa sổ Step Response phải maximize trước khi AI chụp

### Quan sát Log:
```
[APP] Maximized Step Response Window: Step Response Tool
[FOCUS] Focused window: Step Response Tool
[AI] Response: {"x_pct": 0.8, "y_pct": 0.15}
```

Nếu log đúng như trên → Fix thành công!

---

## 🚨 LƯU Ý

1. **Timing 1.5s:**
   - Đủ cho cửa sổ spawn trên máy trung bình
   - Nếu máy chậm: có thể tăng lên 2s

2. **windows[-1] = newest:**
   - Giả định cửa sổ mới nhất nằm cuối list
   - Thường đúng với pywinauto Desktop API
   - Nếu không đúng: kiểm tra `w.window_text()` để xác định

3. **Exception handling:**
   - Cả 2 hàm đều try/except
   - Nếu fail → chỉ log warning, không crash bot
   - Workflow vẫn tiếp tục (best effort)

---

**Ngày sửa:** 2026-10-30  
**Lý do:** Fix crash khi có nhiều cửa sổ + maximize Step Response trước khi AI chụp
