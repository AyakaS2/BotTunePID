import asyncio
import base64
import io
import json
import pyautogui
from PIL import Image

from config import OWNER_ID, PROMPTS_DIR, get_openai_client, load_ai_config
from profile_store import format_quad_profile_text, get_pid_image_bytes, load_quad_profile
from vision import resize_image_for_ai, take_screenshot
from window_utils import (
    find_main_window,
    find_step_response_window,
    maximize_and_focus_window,
)


def load_tune_prompt() -> str:
    """Đọc prompt phân tích PID từ file prompts/tune_pid.txt."""
    prompt_path = PROMPTS_DIR / "tune_pid.txt"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return (
        "Hãy phân tích biểu đồ Step Response (Roll, Pitch, Yaw) trong ảnh "
        "và đề xuất chỉnh sửa P, I, D cụ thể bằng tiếng Việt."
    )


async def analyze_step_response_image(image_bytes: bytes, user_id: int | None = None) -> dict:
    """Gửi ảnh Step Response kèm prompt chuyên gia (+ thông số quad/PID đã lưu) lên AI Vision."""
    try:
        # Giữ độ phân giải đủ cao (tối đa 1600px) để AI đọc rõ số mẫu n=..., P/I/D/Dm/F và các trục
        resized_bytes = await resize_image_for_ai(image_bytes, max_width=1600)
        base64_image = base64.b64encode(resized_bytes).decode("utf-8")
        prompt = load_tune_prompt()

        content_parts: list[dict] = [{"type": "text", "text": prompt}]

        if user_id is not None:
            profile = load_quad_profile(user_id)
            profile_text = format_quad_profile_text(profile)
            if profile_text:
                content_parts.append({
                    "type": "text",
                    "text": f"# THÔNG TIN QUADCOPTER & TUNE HIỆN TẠI CỦA NGƯỜI DÙNG\n{profile_text}",
                })

        content_parts.append({
            "type": "text",
            "text": "Ảnh biểu đồ Step Response từ PIDtoolbox cần phân tích:",
        })
        content_parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{base64_image}"},
        })

        if user_id is not None:
            pid_img_bytes = get_pid_image_bytes(user_id)
            if pid_img_bytes:
                pid_resized = await resize_image_for_ai(pid_img_bytes, max_width=1200)
                pid_b64 = base64.b64encode(pid_resized).decode("utf-8")
                content_parts.append({
                    "type": "text",
                    "text": "Ảnh bảng PID & 8 thanh trượt (PID Tuning Sliders) hiện tại trong Betaflight của người dùng:",
                })
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{pid_b64}"},
                })

        config = load_ai_config()
        client = get_openai_client()

        response = await asyncio.to_thread(
            lambda: client.chat.completions.create(
                model=config["OPENAI_MODEL"],
                messages=[{"role": "user", "content": content_parts}],
                max_tokens=1500,
            )
        )

        analysis = (response.choices[0].message.content or "").strip()
        if not analysis:
            return {"success": False, "message": "AI trả về kết quả rỗng"}
        return {"success": True, "analysis": analysis}
    except Exception as e:
        return {"success": False, "message": str(e)}


async def ask_ai_for_coordinates(description: str, user_id: int) -> dict:
    """AI Vision tìm tọa độ phần trăm của một element trên màn hình và click (dùng cho lệnh /click)."""
    answer = ""
    try:
        def focus_app():
            target = find_step_response_window() or find_main_window()
            if target:
                maximize_and_focus_window(target, timeout=1.5)
            else:
                print("[FOCUS] WARNING: Không tìm thấy cửa sổ PIDtoolbox nào để focus")

        await asyncio.to_thread(focus_app)

        screenshot_bytes = await take_screenshot(user_id)
        resized_bytes = await resize_image_for_ai(screenshot_bytes, max_width=1024)

        def get_image_size():
            img = Image.open(io.BytesIO(screenshot_bytes))
            return img.width, img.height

        img_width, img_height = await asyncio.to_thread(get_image_size)
        base64_image = base64.b64encode(resized_bytes).decode("utf-8")

        prompt = (
            f"Tìm {description}. TUYỆT ĐỐI KHÔNG click vào nút X (Close) hoặc nút thu nhỏ (Minimize) "
            'ở góc cửa sổ. Chỉ trả về duy nhất chuỗi JSON định dạng: {"x_pct": 0.5, "y_pct": 0.5}. '
            "Tuyệt đối không giải thích, không viết thêm chữ."
        )

        config = load_ai_config()
        client = get_openai_client()

        response = await asyncio.to_thread(
            lambda: client.chat.completions.create(
                model=config["OPENAI_MODEL"],
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                },
                            },
                        ],
                    }
                ],
                max_tokens=150,
            )
        )

        answer = (response.choices[0].message.content or "").strip()
        print(f"[AI] Response: {answer}")

        if "```json" in answer:
            answer = answer.split("```json")[1].split("```")[0].strip()
        elif "```" in answer:
            answer = answer.split("```")[1].split("```")[0].strip()

        data = json.loads(answer)
        if "error" in data:
            return {"success": False, "message": "AI không tìm thấy"}

        x_pct = float(data.get("x_pct", 0))
        y_pct = float(data.get("y_pct", 0))
        if not (0 < x_pct <= 1.0 and 0 < y_pct <= 1.0):
            return {"success": False, "message": f"Tọa độ không hợp lệ: ({x_pct}, {y_pct})"}

        click_x = int(x_pct * img_width)
        click_y = int(y_pct * img_height)

        if user_id != OWNER_ID:
            def get_window_offset():
                target = find_step_response_window() or find_main_window()
                if target:
                    return target.left, target.top
                return 0, 0

            offset_x, offset_y = await asyncio.to_thread(get_window_offset)
            click_x += offset_x
            click_y += offset_y

        await asyncio.to_thread(pyautogui.click, click_x, click_y)
        return {
            "success": True,
            "x": click_x,
            "y": click_y,
            "x_pct": x_pct,
            "y_pct": y_pct,
            "message": f"Clicked ({click_x}, {click_y})",
        }

    except json.JSONDecodeError:
        return {"success": False, "message": f"JSON error: {answer}"}
    except Exception as e:
        return {"success": False, "message": str(e)}
