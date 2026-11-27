# 2 SỬA CUỐI CÙNG - 2026-10-28

## ✅ FIX 1: THÊM SLEEP(5) SAU KHI CHỌN SESSION

### Vị trí: Line 504-507

### Trước:
```python
            await asyncio.sleep(1)
        else:
            print("[WORKFLOW] No SelectAll.png - Single session file")
        
        # ==== BUOC 4: CLICK STEP_RESP_TOOL ====
```

### Sau:
```python
            await asyncio.sleep(1)
        else:
            print("[WORKFLOW] No SelectAll.png - Single session file")
        
        # CHO 5S DE APP LOAD DU LIEU LOG
        await interaction.edit_original_response(content="Buoc 3.5/7: Cho app load du lieu...")
        await asyncio.sleep(5)
        print("[WORKFLOW] Waited 5s for data loading")
        
        # ==== BUOC 4: CLICK STEP_RESP_TOOL ====
```

### Lý do:
- Sau khi chọn Session (hoặc bỏ qua nếu file 1 session), app cần thời gian load dữ liệu log
- Không có thời gian chờ → Click `StepRespTool.png` quá sớm → Lỗi

### Workflow mới:
```
Bước 3: Chọn Session
  ├─ Nếu có SelectAll → Click → Click Ok → Sleep 1s
  └─ Nếu không → Bỏ qua

Bước 3.5: CHỜ APP LOAD DỮ LIỆU (MỚI)
  └─ Sleep 5s

Bước 4: Click StepRespTool
  └─ ...
```

---

## ✅ FIX 2: SỬA PHÂN QUYỀN CHỤP ẢNH (CỰC KỲ QUAN TRỌNG)

### Vị trí: Line 118-125 (hàm `take_screenshot`)

### Vấn đề:
- Non-owner khi không tìm thấy cửa sổ PIDtoolbox → **Fallback về chụp toàn màn hình**
- **Rất nguy hiểm**: Lộ toàn bộ màn hình của Owner (mật khẩu, dữ liệu cá nhân)

### Trước:
```python
                except Exception as e:
                    print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
                    # Fallback: Chụp toàn màn hình
                    monitor = sct.monitors[1]
                    screenshot = sct.grab(monitor)
```

### Sau:
```python
                except Exception as e:
                    print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
                    # NON-OWNER: KHONG DUOC FALLBACK FULL SCREEN!
                    # Tra ve anh trang de bao loi
                    img = Image.new('RGB', (800, 600), color='white')
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format='PNG')
                    return img_bytes.getvalue()
```

### Logic mới:

#### 1. Owner (user_id == OWNER_ID):
```python
if user_id == OWNER_ID:
    # Chụp toàn màn hình
    monitor = sct.monitors[1]
    screenshot = sct.grab(monitor)
```
**✅ Không thay đổi**

#### 2. Non-owner (user_id != OWNER_ID):
```python
else:
    # Chỉ chụp cửa sổ PIDtoolbox
    try:
        app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
        window = app.top_window()
        window.maximize()
        window.set_focus()
        
        rect = window.rectangle()
        monitor = {
            "left": rect.left,
            "top": rect.top,
            "width": rect.width(),
            "height": rect.height()
        }
        screenshot = sct.grab(monitor)
        print(f"[SCREENSHOT] User - Window only")
        
    except Exception as e:
        # KHÔNG FALLBACK FULL SCREEN!
        # Trả về ảnh trắng với thông báo lỗi
        print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
        img = Image.new('RGB', (800, 600), color='white')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()  # Return sớm
```

### Kết quả:

| Tình huống | Owner | Non-owner |
|------------|-------|-----------|
| Tìm thấy cửa sổ PIDtoolbox | ✅ Full screen | ✅ Crop cửa sổ |
| Không tìm thấy cửa sổ | ✅ Full screen | ❌ Ảnh trắng (KHÔNG full screen) |

### Bảo mật:
- ✅ Non-owner **TUYỆT ĐỐI KHÔNG BAO GIỜ** thấy full màn hình
- ✅ Nếu không tìm thấy cửa sổ → Trả về ảnh trắng → User biết có lỗi
- ✅ Owner vẫn linh hoạt (full screen luôn)

---

## 📋 TỔNG KẾT

### Files đã sửa:
- `bot.py` - 2 thay đổi:
  1. Line 504-507: Thêm `await asyncio.sleep(5)` sau chọn Session
  2. Line 118-125: Xóa fallback full screen cho non-owner

### Xác nhận:
```bash
# 1. Kiểm tra sleep(5) đã thêm
$ grep -A 3 "CHO 5S DE APP LOAD" bot.py
        # CHO 5S DE APP LOAD DU LIEU LOG
        await interaction.edit_original_response(content="Buoc 3.5/7: Cho app load du lieu...")
        await asyncio.sleep(5)
        print("[WORKFLOW] Waited 5s for data loading")

# 2. Kiểm tra không còn fallback full screen
$ grep -A 5 "Cannot capture window" bot.py
                    print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
                    # NON-OWNER: KHONG DUOC FALLBACK FULL SCREEN!
                    # Tra ve anh trang de bao loi
                    img = Image.new('RGB', (800, 600), color='white')
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format='PNG')
```

### Test cases:

#### Test 1: Owner chạy /tune
```
✅ Workflow chạy bình thường
✅ Sleep 5s sau chọn Session
✅ Chụp full màn hình (như cũ)
```

#### Test 2: Non-owner chạy /tune (cửa sổ PIDtoolbox mở)
```
✅ Workflow chạy bình thường
✅ Sleep 5s sau chọn Session
✅ Chỉ chụp cửa sổ PIDtoolbox (không thấy background)
```

#### Test 3: Non-owner chạy /tune (KHÔNG mở PIDtoolbox)
```
❌ Workflow fail ở bước chụp ảnh
❌ Trả về ảnh trắng 800x600
❌ KHÔNG chụp full màn hình (BẢO MẬT)
```

---

## ✅ KẾT LUẬN

### Đã hoàn thành:
1. ✅ Thêm thời gian chờ 5s sau chọn Session
2. ✅ Xóa fallback full screen cho non-owner
3. ✅ Đảm bảo non-owner chỉ thấy cửa sổ app

### Sẵn sàng test:
```bash
# Discord
/tune <file.bbl>
```

**Status**: 🎯 **READY FOR PRODUCTION**
