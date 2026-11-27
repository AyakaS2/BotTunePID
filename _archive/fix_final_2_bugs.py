#!/usr/bin/env python3
"""
SUA 2 LOI CUOI CUNG:
1. Them sleep(5) sau khi chon Session
2. Sua phan quyen chup anh (non-owner KHONG duoc fallback full screen)
"""
import sys

with open('bot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# ============================================================
# FIX 1: THEM SLEEP(5) SAU KHI CHON SESSION
# ============================================================
# Tim doan code sau khi click Ok.png thanh cong
old_block_1 = '''            await asyncio.sleep(1)
        else:
            print("[WORKFLOW] No SelectAll.png - Single session file")

        # ==== BUOC 4: CLICK STEP_RESP_TOOL ===='''

new_block_1 = '''            await asyncio.sleep(1)
        else:
            print("[WORKFLOW] No SelectAll.png - Single session file")

        # CHO 5S DE APP LOAD DU LIEU LOG
        await interaction.edit_original_response(content="Buoc 3.5/7: Cho app load du lieu...")
        await asyncio.sleep(5)
        print("[WORKFLOW] Waited 5s for data loading")

        # ==== BUOC 4: CLICK STEP_RESP_TOOL ===='''

if old_block_1 in content:
    content = content.replace(old_block_1, new_block_1)
    print('[FIX 1] Them sleep(5) sau khi chon Session: OK')
else:
    print('[FIX 1] ERROR: Khong tim thay block code!')
    sys.exit(1)

# ============================================================
# FIX 2: SUA PHAN QUYEN CHUP ANH
# ============================================================
# Xoa fallback full screen cho non-owner
old_block_2 = '''                except Exception as e:
                    print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
                    # Fallback: Chụp toàn màn hình
                    monitor = sct.monitors[1]
                    screenshot = sct.grab(monitor)'''

new_block_2 = '''                except Exception as e:
                    print(f"[SCREENSHOT] ERROR - Cannot capture window: {e}")
                    # NON-OWNER: KHONG DUOC FALLBACK FULL SCREEN!
                    # Tra ve anh trang de bao loi
                    img = Image.new('RGB', (800, 600), color='white')
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format='PNG')
                    return img_bytes.getvalue()'''

if old_block_2 in content:
    content = content.replace(old_block_2, new_block_2)
    print('[FIX 2] Sua phan quyen chup anh (xoa fallback full screen): OK')
else:
    print('[FIX 2] ERROR: Khong tim thay block code!')
    sys.exit(1)

# Save
with open('bot.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('\nHOAN TAT! Da sua 2 loi:')
print('  1. Them sleep(5) sau khi chon Session')
print('  2. Non-owner khong duoc fallback full screen (tra ve anh trang)')
