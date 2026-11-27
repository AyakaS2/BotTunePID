#!/usr/bin/env python3
"""
FIX WORKFLOW HOÀN TOÀN - XÓA AI FALLBACK, CHỈ DÙNG PHÍM TẮT
"""

with open('bot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# =====================================================
# BƯỚC 1: XÓA HÀM robust_action_step (AI FALLBACK)
# =====================================================
print("[1/2] Xóa hàm robust_action_step...")

# Tìm vị trí bắt đầu và kết thúc của hàm
start_marker = 'async def robust_action_step('
end_marker = '\n\nasync def launch_pidtoolbox():'

start_pos = content.find(start_marker)
end_pos = content.find(end_marker, start_pos)

if start_pos == -1 or end_pos == -1:
    print("ERROR: Không tìm thấy hàm robust_action_step")
    exit(1)

# Xóa hàm (giữ lại newline để không dính hàm sau)
content = content[:start_pos] + content[end_pos+2:]  # +2 để bỏ 2 dòng trắng
print("   OK - Da xoa robust_action_step")

# =====================================================
# BƯỚC 2: THAY THẾ WORKFLOW - CHỈ DÙNG IMAGE + PHÍM TẮT
# =====================================================
print("[2/2] Thay thế workflow...")

old_workflow_start = 'async def run_rpa_workflow(interaction, log_file_path: Path) -> bool:'
old_workflow_end = '\n# ==================== DISCORD UI COMPONENTS ===================='

workflow_start_pos = content.find(old_workflow_start)
workflow_end_pos = content.find(old_workflow_end, workflow_start_pos)

if workflow_start_pos == -1 or workflow_end_pos == -1:
    print("ERROR: Không tìm thấy hàm run_rpa_workflow")
    exit(1)

# NEW WORKFLOW - CHÍNH XÁC, CHỈ DÙNG IMAGE + PHÍM TẮT
new_workflow = '''async def run_rpa_workflow(interaction, log_file_path: Path) -> bool:
    """
    Quy trình /tune CHÍNH XÁC - CHỈ DÙNG IMAGE RECOGNITION + PHÍM TẮT

    KHÔNG CÓ AI FALLBACK!
    AI CHỈ DÙNG 1 CHỖ: Click vào file list (bước 5)

    Workflow:
    1. Mở app (nếu chưa mở)
    2. Click open_file.png
    3. Paste đường dẫn (PHÍM TẮT: Ctrl+V -> Enter)
    4. Tìm select_all.png (optional):
       - Có: Click -> Click ok.png
       - Không: Bỏ qua
    5. Click step_resp_tool.png
    6. [AI] Click vào file list -> Ctrl+A
    7. Click y_corr_d.png (optional)
    8. Chờ biểu đồ load
    """
    global current_app

    try:
        # ==== MỞ APP ====
        app_running = await asyncio.to_thread(is_pidtoolbox_running)

        if not app_running:
            await interaction.edit_original_response(content="🚀 Đang mở PIDtoolbox...")
            current_app = await launch_pidtoolbox()
            if not current_app:
                await interaction.followup.send("❌ Không mở được PIDtoolbox!")
                return False
            await asyncio.sleep(1)
        else:
            await interaction.edit_original_response(content="🔍 Đang focus PIDtoolbox...")
            def focus():
                import time
                try:
                    app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
                    window = app.top_window()
                    window.set_focus()
                    window.maximize()
                    time.sleep(1)
                except Exception as e:
                    print(f"[FOCUS] Lỗi: {e}")
            await asyncio.to_thread(focus)

        # ==== BƯỚC 1: CLICK OPEN FILE ====
        await interaction.edit_original_response(content="📂 Bước 1/7: Mở file...")
        success = await wait_and_click("open_file.png", timeout=5, confidence=0.8)
        if not success:
            await interaction.followup.send("❌ KHÔNG TÌM THẤY open_file.png. Kiểm tra file assets/open_file.png!")
            return False

        await asyncio.sleep(1)  # Chờ dialog hiện ra

        # ==== BƯỚC 2: PASTE FILE PATH (CHỈ DÙNG PHÍM TẮT) ====
        await interaction.edit_original_response(content="📋 Bước 2/7: Nhập đường dẫn file...")

        def paste_and_enter():
            import time
            # Copy đường dẫn
            pyperclip.copy(str(log_file_path))
            time.sleep(0.3)

            # Paste (Ctrl+V)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(0.5)

            # Enter để xác nhận
            pyautogui.press('enter')
            time.sleep(2)  # Chờ file load

        await asyncio.to_thread(paste_and_enter)
        print(f"[WORKFLOW] Pasted file path: {log_file_path}")

        # ==== BƯỚC 3: SELECT ALL (OPTIONAL - CHỈ KHI CÓ NHIỀU SESSION) ====
        await interaction.edit_original_response(content="🔍 Bước 3/7: Kiểm tra select_all...")

        select_all_found = await wait_and_click("select_all.png", timeout=5, confidence=0.8)

        if select_all_found:
            print("[WORKFLOW] Found select_all.png - Multiple sessions")
            await asyncio.sleep(0.5)

            # Click OK
            ok_found = await wait_and_click("ok.png", timeout=3, confidence=0.8)
            if not ok_found:
                await interaction.followup.send("❌ KHÔNG TÌM THẤY ok.png sau select_all!")
                return False

            await asyncio.sleep(1)
        else:
            print("[WORKFLOW] No select_all.png - Single session file")

        # ==== BƯỚC 4: CLICK STEP_RESP_TOOL ====
        await interaction.edit_original_response(content="🛠️ Bước 4/7: Mở Step Response Tool...")

        success = await wait_and_click("step_resp_tool.png", timeout=5, confidence=0.8)
        if not success:
            await interaction.followup.send("❌ KHÔNG TÌM THẤY step_resp_tool.png!")
            return False

        await asyncio.sleep(2)

        # ==== BƯỚC 5: [AI] CLICK FILE LIST -> CTRL+A ====
        await interaction.edit_original_response(content="🤖 Bước 5/7: AI chọn tất cả file...")

        try:
            coords = await ask_ai_for_coordinates(
                "Ô danh sách chứa tên các file bên dưới dòng chữ 'select files (max 10)'",
                interaction.user.id
            )

            if coords and coords.get('x') and coords.get('y'):
                def click_and_select_all():
                    import time
                    pyautogui.click(coords['x'], coords['y'])
                    time.sleep(0.5)
                    pyautogui.hotkey('ctrl', 'a')
                    time.sleep(0.5)

                await asyncio.to_thread(click_and_select_all)
                print(f"[WORKFLOW] AI clicked file list at ({coords['x']}, {coords['y']}) and selected all")
            else:
                await interaction.followup.send("❌ AI không tìm thấy ô file list!")
                return False

        except Exception as e:
            await interaction.followup.send(f"❌ Lỗi AI: {e}")
            return False

        await asyncio.sleep(1)

        # ==== BƯỚC 6: CLICK Y_CORR_D (OPTIONAL) ====
        await interaction.edit_original_response(content="📊 Bước 6/7: Kiểm tra y_corr_d...")

        y_corr_found = await wait_and_click("y_corr_d.png", timeout=3, confidence=0.8)
        if y_corr_found:
            print("[WORKFLOW] Clicked y_corr_d.png")
            await asyncio.sleep(1)
        else:
            print("[WORKFLOW] No y_corr_d.png - Skipping")

        # ==== BƯỚC 7: CHỜ BIỂU ĐỒ LOAD ====
        await interaction.edit_original_response(content="⏳ Bước 7/7: Chờ biểu đồ load...")
        await asyncio.sleep(5)

        await interaction.edit_original_response(content="✅ Hoàn thành quy trình RPA!")
        return True

    except Exception as e:
        await interaction.followup.send(f"❌ Lỗi RPA: {e}")
        return False

'''

# Thay thế
content = content[:workflow_start_pos] + new_workflow + content[workflow_end_pos+1:]
print("   OK - Da thay workflow")

# =====================================================
# LƯU FILE
# =====================================================
with open('bot.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("\n" + "="*60)
print("HOAN TAT!")
print("="*60)
print("\nDa sua:")
print("1. XOA ham robust_action_step (AI fallback)")
print("2. Workflow moi:")
print("   - Buoc mo file: CHI DUNG PHIM TAT (Ctrl+V -> Enter)")
print("   - KHONG tim filename_textbox.png")
print("   - KHONG tim ok.png trong dialog mo file")
print("   - AI chi dung 1 cho: Click vao file list")
print("\nTest lai voi /tune!")
