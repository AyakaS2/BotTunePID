# SỬA LỖI `user_name_normalized` - 2026-10-28

## 🐛 VẤN ĐỀ

Ban đầu bạn sửa từ `name` thành `display_name`:
```python
# CŨ
user_name_normalized = interaction.user.name.lower().replace(" ", "-")

# BẠN SỬA
user_name_normalized = interaction.user.display_name.lower().replace(" ", "-")
```

**Lỗi xảy ra**:
1. ❌ Nếu `display_name` là `None` → Crash
2. ❌ Nếu `display_name` có ký tự đặc biệt (`@#$%`) → Tên kênh không hợp lệ
3. ❌ Nếu `display_name` có ký tự non-ASCII (tiếng Việt, emoji) → Discord từ chối
4. ❌ Nếu `display_name` chỉ toàn khoảng trắng/dấu gạch → Tên kênh rỗng

---

## ✅ GIẢI PHÁP

### Logic mới (2 chỗ cần sửa):

#### 1. Trong lệnh `/get_channel` (Line 591-603)
#### 2. Trong hàm `get_user_tune_channel()` (Line 672-684)

### Code mới:
```python
# Normalize display_name: lowercase, replace spaces with dash, remove special chars
raw_name = interaction.user.display_name or interaction.user.name or "user"
user_name_normalized = "".join(
    c if (c.isalnum() and c.isascii()) or c in " -_" else ""
    for c in raw_name
).lower().replace(" ", "-").strip("-")

# Fallback nếu tên rỗng sau khi normalize
if not user_name_normalized:
    user_name_normalized = f"user-{interaction.user.id}"

user_id_str = str(interaction.user.id)
```

---

## 📋 LOGIC CHI TIẾT

### Bước 1: Lấy tên gốc
```python
raw_name = interaction.user.display_name or interaction.user.name or "user"
```
- Ưu tiên `display_name` (tên hiển thị trong server)
- Fallback về `name` (username gốc)
- Fallback cuối cùng: `"user"`

### Bước 2: Loại bỏ ký tự không hợp lệ
```python
"".join(
    c if (c.isalnum() and c.isascii()) or c in " -_" else ""
    for c in raw_name
)
```
**Chỉ giữ lại**:
- ✅ Chữ cái ASCII (`a-z`, `A-Z`)
- ✅ Số (`0-9`)
- ✅ Khoảng trắng, gạch ngang (`-`), gạch dưới (`_`)

**Loại bỏ**:
- ❌ Ký tự đặc biệt (`@#$%!&*`)
- ❌ Emoji (❤️, 😀)
- ❌ Ký tự non-ASCII (tiếng Việt, Trung, Nhật...)

### Bước 3: Chuẩn hóa
```python
.lower().replace(" ", "-").strip("-")
```
- Chuyển thành lowercase
- Thay khoảng trắng thành gạch ngang
- Xóa gạch ngang ở đầu/cuối

### Bước 4: Fallback nếu rỗng
```python
if not user_name_normalized:
    user_name_normalized = f"user-{interaction.user.id}"
```
Nếu sau khi normalize mà tên rỗng → Dùng `user-<ID>`

---

## 🧪 TEST CASES

| Input Display Name | Normalized Output |
|--------------------|-------------------|
| `"User Name"` | `"user-name"` ✅ |
| `"User-Name"` | `"user-name"` ✅ |
| `"User@Name!"` | `"username"` ✅ |
| `"用户名"` (Tiếng Trung) | `"user-123456"` ✅ |
| `""` (rỗng) | `"user"` ✅ |
| `"---"` (chỉ dấu) | `"user-123456"` ✅ |
| `"John Doe 123"` | `"john-doe-123"` ✅ |

---

## 📝 CÁC CHỖ ĐÃ SỬA

### File: `bot.py`

#### Chỗ 1: Lệnh `/get_channel` (Line ~595)
```python
# TRƯỚC (LỖI):
user_name_normalized = interaction.user.display_name.lower().replace(" ", "-")

# SAU (OK):
raw_name = interaction.user.display_name or interaction.user.name or "user"
user_name_normalized = "".join(
    c if (c.isalnum() and c.isascii()) or c in " -_" else ""
    for c in raw_name
).lower().replace(" ", "-").strip("-")

if not user_name_normalized:
    user_name_normalized = f"user-{interaction.user.id}"
```

#### Chỗ 2: Hàm `get_user_tune_channel()` (Line ~675)
```python
# TRƯỚC (LỖI):
user_name_normalized = user.name.lower().replace(" ", "-")

# SAU (OK):
raw_name = user.display_name or user.name or "user"
user_name_normalized = "".join(
    c if (c.isalnum() and c.isascii()) or c in " -_" else ""
    for c in raw_name
).lower().replace(" ", "-").strip("-")

if not user_name_normalized:
    user_name_normalized = f"user-{user_id}"
```

---

## ✅ KẾT QUẢ

### Trước khi sửa:
- ❌ Crash nếu `display_name` là `None`
- ❌ Tạo kênh thất bại nếu có ký tự đặc biệt
- ❌ Tạo kênh thất bại nếu có emoji/tiếng Việt

### Sau khi sửa:
- ✅ An toàn với mọi `display_name`
- ✅ Luôn tạo được tên kênh hợp lệ
- ✅ Fallback về `user-<ID>` nếu tên không hợp lệ
- ✅ Giữ nguyên `display_name` khi có thể

---

## 🧪 XÁC NHẬN

```bash
# Kiểm tra logic normalize
cd c:\Users\kboys\Documents\BotTunePid
python test_normalize.py
```

**Kết quả mong đợi**: Tất cả test cases pass

---

## 📌 LƯU Ý

### Discord channel name rules:
1. **Length**: 1-100 ký tự
2. **Allowed chars**: `a-z`, `0-9`, `-`, `_`
3. **Not allowed**: Khoảng trắng, ký tự đặc biệt, emoji, non-ASCII

### Logic của chúng ta:
- ✅ Luôn tạo tên hợp lệ theo quy tắc Discord
- ✅ Ưu tiên giữ `display_name` gốc
- ✅ Fallback an toàn về `user-<ID>`
- ✅ Không bao giờ crash

---

## ✅ STATUS: FIXED

**Các lệnh sẽ hoạt động**:
```
/get_channel  → Tạo kênh với tên từ display_name
/tune         → Tự động tìm/tạo kênh với tên từ display_name
```

**Test ngay trong Discord!**
