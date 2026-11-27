"""
NEW WORKFLOW - CHÍNH XÁC, KHÔNG AI FALLBACK TRONG /TUNE
"""

new_workflow = '''async def run_rpa_workflow(interaction, log_file_path: Path) -> bool:
    """
    Quy trình /tune CHÍNH XÁC - CHỈ DÙNG IMAGE RECOGNITION

    AI CHỈ DÙNG 1 CHỖ: Click vào file list để chọn tất cả file

    Workflow:
    1. Mở app (nếu chưa mở) -> Chờ 5s
    2. Click open_file.png
    3. Paste đường dẫn .bbl -> Enter
    4. Tìm select_all.png (timeout 5s):
       - Nếu thấy: Click -> Click ok.png
       - Nếu không: Bỏ qua (file 1 session)
    5. Click step_resp_tool.png
    6. [AI] Tìm ô file list -> Click -> Ctrl+A
    7. Click y_corr_d.png (nếu có, không có thì bỏ qua)
    8. Chờ 5s để biểu đồ load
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

        # ==== BƯỚC 1: OPEN FILE ====
        await interaction.edit_original_response(content="📂 Bước 1/7: Mở file...")
        success = await wait_and_click("open_file.png", timeout=5, confidence=0.8)
        if not success:
            await interaction.followup.send("❌ KHÔNG TÌM THẤY nút Open File. Kiểm tra lại file assets/open_file.png!")
            return False

        await asyncio.sleep(1.5)

        # ==== BƯỚC 2: PASTE FILE PATH ====
        await interaction.edit_original_response(content="📋 Bước 2/7: Nhập đường dẫn file...")

        def paste_path():
            import time
            pyperclip.copy(str(log_file_path))
            time.sleep(0.3)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(0.5)
            pyautogui.press('enter')
            time.sleep(2)

        await asyncio.to_thread(paste_path)

        # ==== BƯỚC 3: SELECT ALL (OPTIONAL) ====
        await interaction.edit_original_response(content="🔍 Bước 3/7: Kiểm tra select_all...")

        select_all_found = await wait_and_click("select_all.png", timeout=5, confidence=0.8)

        if select_all_found:
            print("[WORKFLOW] Found select_all.png - Multiple sessions")
            await asyncio.sleep(0.5)

            # Click OK
            ok_found = await wait_and_click("ok.png", timeout=3, confidence=0.8)
            if not ok_found:
                await interaction.followup.send("❌ KHÔNG TÌM THẤY nút OK sau select_all!")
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

        # ==== BƯỚC 5: [AI] CLICK VÀO FILE LIST -> CTRL+A ====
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

print("Generated new workflow function")
print("=" * 60)
print(new_workflow)
