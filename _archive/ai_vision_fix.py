async def ask_ai_for_coordinates(description: str) -> dict:
    """
    Sử dụng AI Vision để tìm và click vào element trên màn hình.
    Dùng tọa độ phần trăm (%) để tránh lỗi resize của OpenAI API.

    Args:
        description: Mô tả element cần tìm

    Returns:
        {"success": True/False, "x": int, "y": int, "message": str}
    """
    try:
        # BƯỚC 1: Focus và maximize cửa sổ app
        def focus_app():
            import time
            try:
                # Tìm cửa sổ PIDtoolbox
                app = Application(backend="uia").connect(title_re=".*PIDtoolbox.*", timeout=5)
                window = app.top_window()
                window.maximize()
                window.set_focus()
                time.sleep(1)  # Chờ giao diện ổn định
                print("[AI] Đã focus cửa sổ PIDtoolbox")
            except Exception as e:
                print(f"[AI] Không tìm thấy cửa sổ PIDtoolbox: {e}")
                # Không crash, tiếp tục

        await asyncio.to_thread(focus_app)

        # BƯỚC 2: Chụp màn hình
        screenshot_bytes = await capture_screenshot()

        # BƯỚC 3: Lấy kích thước màn hình thực tế
        screen_width, screen_height = pyautogui.size()
        print(f"[AI] Kích thước màn hình: {screen_width}x{screen_height}")

        # BƯỚC 4: Encode ảnh sang base64
        base64_image = base64.b64encode(screenshot_bytes).decode('utf-8')

        # BƯỚC 5: Tạo prompt với tọa độ phần trăm
        prompt = f"""Tìm {description} trên màn hình này.

Hãy trả về tọa độ tâm của nó dưới dạng tỷ lệ phần trăm so với kích thước bức ảnh (từ 0.0 đến 1.0).

Định dạng JSON:
{{"x_pct": 0.85, "y_pct": 0.12}}

Ví dụ:
- x_pct = 0.5 nghĩa là ở giữa theo chiều ngang
- y_pct = 0.1 nghĩa là ở 10% từ trên xuống

Nếu không thấy, trả về:
{{"error": "not_found"}}

CHỈ trả về JSON, không thêm text khác."""

        # BƯỚC 6: Gọi AI
        response = await asyncio.to_thread(
            lambda: openai_client.chat.completions.create(
                model=OPENAI_MODEL,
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
                max_tokens=100
            )
        )

        # BƯỚC 7: Parse JSON từ response
        answer = response.choices[0].message.content.strip()
        print(f"[AI] Response: {answer}")

        # Tìm JSON trong response (có thể có markdown ```json)
        if "```json" in answer:
            answer = answer.split("```json")[1].split("```")[0].strip()
        elif "```" in answer:
            answer = answer.split("```")[1].split("```")[0].strip()

        data = json.loads(answer)

        if "error" in data:
            print(f"[AI] Không tìm thấy: {description}")
            return {"success": False, "message": "AI không tìm thấy element"}

        # BƯỚC 8: Lấy tọa độ phần trăm
        x_pct = float(data.get("x_pct", 0))
        y_pct = float(data.get("y_pct", 0))

        if x_pct == 0 or y_pct == 0:
            return {"success": False, "message": "Tọa độ không hợp lệ"}

        # BƯỚC 9: Tính tọa độ thực tế
        click_x = int(x_pct * screen_width)
        click_y = int(y_pct * screen_height)

        print(f"[AI] Tọa độ %: ({x_pct:.2f}, {y_pct:.2f})")
        print(f"[AI] Tọa độ pixel: ({click_x}, {click_y})")

        # BƯỚC 10: Click vào tọa độ
        def _click():
            import time
            pyautogui.click(click_x, click_y)
            time.sleep(0.3)

        await asyncio.to_thread(_click)

        print(f"[AI SUCCESS] Đã click vào ({click_x}, {click_y})")
        return {
            "success": True,
            "x": click_x,
            "y": click_y,
            "x_pct": x_pct,
            "y_pct": y_pct,
            "message": f"Đã click vào ({click_x}, {click_y})"
        }

    except json.JSONDecodeError as e:
        print(f"[AI ERROR] Không parse được JSON: {e}")
        return {"success": False, "message": f"Lỗi parse JSON: {answer}"}
    except Exception as e:
        print(f"[AI ERROR] {e}")
        return {"success": False, "message": str(e)}
