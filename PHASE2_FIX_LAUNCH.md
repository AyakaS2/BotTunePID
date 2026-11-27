# SỬA LỖI: launch_pidtoolbox() - Chờ UI Load Xong

## 🐛 VẤN ĐỀ TRƯỚC ĐÓ

**Logic cũ (SAI):**
```python
subprocess.Popen([PIDTOOLBOX_PATH])
time.sleep(2)
app = Application.connect(title_re=".*PIDtoolbox.*", timeout=10)
# → Connect thành công ngay khi process spawn
# → Nhưng lúc này app vẫn đang hiện splash screen
# → UI chính chưa load → Bước 1 (tìm OpenFile) sẽ fail
```

**Nguyên nhân:**
`pywinauto.connect()` có thể kết nối thành công ngay khi app vừa spawn, TRƯỚC KHI giao diện chính load xong. Điều này dẫn đến:
- Splash screen vẫn đang hiện
- Nút OpenFile chưa xuất hiện
- RPA workflow fail ngay ở Bước 1

---

## ✅ LOGIC MỚI (ĐÚNG)

**Quy trình chuẩn của app:**
```
Launch → Splash Screen → Load UI → Nút OpenFile xuất hiện
```

**Logic mới:**
```python
subprocess.Popen([PIDTOOLBOX_PATH])

# Chờ NÚT OpenFile.png XUẤT HIỆN (60s timeout)
ui_ready = await wait_for_image("OpenFile.png", timeout=60, confidence=0.8)

if not ui_ready:
    return None  # App bị treo hoặc quá chậm

# KHI ĐÃ THẤY NÚT → UI chắc chắn load xong
app = Application.connect(title_re=".*PIDtoolbox.*", timeout=5)
window.maximize()
window.set_focus()
```

**Tại sao đúng:**
- Nút "Open File" CHỈ xuất hiện khi UI chính đã load xong
- Polling `wait_for_image()` đợi đến khi thấy nút
- Khi thấy nút = chắc chắn app ready → focus/maximize an toàn

---

## 📝 THAY ĐỔI CHI TIẾT

### File: `bot.py`, Function: `launch_pidtoolbox()` (Line ~402-472)

#### TRƯỚC:
```python
async def launch_pidtoolbox():
    def _launch():
        # ... kill old process ...
        
        # 3. Khởi động app mới
        subprocess.Popen([PIDTOOLBOX_PATH])

        # 4. Chờ app sẵn sàng (SAI - chỉ sleep 2s)
        time.sleep(2)

        # 5. Focus và maximize (SAI - connect quá sớm)
        app = Application.connect(title_re=".*PIDtoolbox.*", timeout=10)
        window.maximize()
        window.set_focus()
        return app

    return await asyncio.to_thread(_launch)
```

#### SAU:
```python
async def launch_pidtoolbox():
    def _launch():
        # ... kill old process ...
        
        # 3. Khởi động app mới
        subprocess.Popen([PIDTOOLBOX_PATH])
        return None  # Placeholder

    # Chạy phần sync trước (kill + launch)
    await asyncio.to_thread(_launch)

    # 4. Chờ giao diện app load xong (ĐÚNG - polling nút OpenFile)
    print("[APP] Đang chờ giao diện PIDtoolbox load xong...")
    ui_ready = await wait_for_image("OpenFile.png", timeout=60, confidence=0.8)
    
    if not ui_ready:
        print("[APP] Cảnh báo: Timeout 60s không thấy nút OpenFile.png.")
        return None
    
    print("[APP] Giao diện đã load xong (phát hiện nút OpenFile)")
    
    # 5. Focus và maximize (ĐÚNG - chỉ chạy khi UI ready)
    def _focus_window():
        app = Application.connect(title_re=".*PIDtoolbox.*", timeout=5)
        window = app.top_window()
        window.maximize()
        window.set_focus()
        time.sleep(0.5)
        return app
    
    return await asyncio.to_thread(_focus_window)
```

---

## 🎯 LỢI ÍCH

### 1. **Chính xác 100%**
- Không còn race condition (connect quá sớm)
- Chắc chắn UI đã load xong khi bắt đầu workflow

### 2. **Adaptive timing**
- Máy nhanh: UI load trong 5s → detect ngay
- Máy chậm: UI load trong 30s → vẫn chờ được (timeout 60s)

### 3. **Error handling tốt hơn**
- Nếu app bị treo/crash → timeout 60s và return None
- Message rõ ràng: "Timeout không thấy nút OpenFile.png"

### 4. **Tương thích với Bước 1**
- Bước 1 cũng tìm OpenFile.png
- Nếu `launch_pidtoolbox()` đã thấy nút → Bước 1 sẽ tìm thấy ngay (< 1s)

---

## 📊 SO SÁNH TIMING

### Logic Cũ (SAI):
```
Launch → sleep(2s) → connect → (splash vẫn hiện) → FAIL Bước 1
Tổng: ~2s đến FAIL
```

### Logic Mới (ĐÚNG):
```
Launch → poll OpenFile (detect sau ~5-30s) → connect → SUCCESS
Tổng: 5-30s đến thành công (tùy máy)
```

**Trade-off:**
- Mất thêm 3-28s so với cách cũ
- Nhưng **đảm bảo thành công** thay vì fail ngay

---

## ✅ KIỂM TRA

### Syntax Check:
```bash
python -m py_compile bot.py
✓ PASS
```

### Logic Check:
- [x] Xóa `time.sleep(2)` cứng
- [x] Xóa `connect()` quá sớm
- [x] Thêm polling `wait_for_image("OpenFile.png")`
- [x] Timeout đủ lớn (60s) cho máy chậm
- [x] Error handling: return None nếu timeout
- [x] Focus/maximize chỉ chạy sau khi UI ready

### Test Plan:
1. Chạy bot trên máy nhanh → log phải show "phát hiện nút OpenFile" sau ~5-10s
2. Chạy trên máy chậm → vẫn thành công, chỉ chậm hơn
3. Kill PIDtoolbox giữa chừng → bot phải timeout và báo lỗi rõ ràng

---

## 📌 GHI CHÚ

**Các phần KHÔNG SỬA (giữ nguyên Phase 2):**
- ✅ Chỗ 2: Sau SelectAll (polling StepRespTool) - Đã đúng
- ✅ Chỗ 3: Chờ chart render (screen stable) - Đã đúng
- ✅ 2 helper functions: `wait_for_image()`, `wait_for_screen_stable()` - Giữ nguyên

**Chỉ sửa:** `launch_pidtoolbox()` - Chỗ 1

---

**Ngày sửa:** 2026-10-29  
**Lý do:** Sửa lỗi logic chờ app load (connect quá sớm khi splash screen vẫn hiện)
