# Assets - Thư mục chứa ảnh template cho Image Recognition

## ⚠️ QUAN TRỌNG

Thư mục này cần chứa các ảnh template của các nút/checkbox trong PIDtoolbox.

Bot sử dụng **Image Recognition** để tìm và click các nút này.

## Danh sách ảnh cần có:

1. **OpenFile.png** - Nút "Open File" trên thanh công cụ
2. **SelectAll.png** - Nút "Select All" trong hộp thoại chọn file
3. **Ok.png** - Nút "OK" trong hộp thoại
4. **StepRespTool.png** - Nút "Step Response Tool"
5. **Y corr d.png** - Checkbox "Y corr d" (Y correction)

## Cách chụp ảnh:

Xem hướng dẫn chi tiết trong file **TEMPLATE_GUIDE.md** ở thư mục gốc.

## Test ảnh đã chụp:

Sau khi chụp xong, chạy:

```powershell
python test_templates.py
```

Script này sẽ kiểm tra xem các ảnh có tìm được trên màn hình không.

## Lưu ý:

- Chỉ chụp phần nút/checkbox, không chụp toàn màn hình
- Chụp sắc nét, rõ ràng
- Không chụp khi chuột đang hover
- Lưu ở định dạng PNG

---

**Nếu thiếu ảnh nào, bot sẽ báo lỗi khi chạy lệnh !tune**
