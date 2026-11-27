import discord
from discord.ext import commands
import os
import asyncio
import base64
import io
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
import pywinauto
from pywinauto.application import Application
import pyautogui
import pyperclip
import mss
from PIL import Image

# Load environment variables
load_dotenv()

# Configuration
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

LOG_DIR = Path("C:/rea_logs")
PIDTOOLBOX_PATH = r"C:\Program Files\PIDToolboxPro\application\PIDtoolboxPro.exe"
ASSETS_DIR = Path("assets")

# Tạo thư mục lưu log nếu chưa tồn tại
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Khởi tạo OpenAI client
openai_client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

# Khởi tạo Discord bot với intents
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Biến toàn cục để lưu app reference
current_app = None


# ==================== CORE HELPER FUNCTIONS ====================

async def capture_screenshot() -> bytes:
    """Chụp toàn bộ màn hình và trả về bytes."""
    def _capture():
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # Màn hình chính
            screenshot = sct.grab(monitor)

            # Chuyển sang PIL Image
            img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)

            # Chuyển sang bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            return img_bytes.getvalue()

    return await asyncio.to_thread(_capture)


async def wait_and_click(image_name: str, timeout: int = 15, confidence: float = 0.8) -> bool:
    """
    Tìm ảnh trên màn hình và click. Cực kỳ robust, không bao giờ văng Exception.

    Args:
        image_name: Tên file ảnh trong thư mục assets
        timeout: Thời gian chờ tối đa (giây)
        confidence: Độ tin cậy (0.0 - 1.0)

    Returns:
        True nếu tìm thấy và click thành công, False nếu không
    """
    def _find_and_click():
        import time

        image_path = ASSETS_DIR / image_name
        if not image_path.exists():
            print(f"[ERROR] Không tìm thấy file ảnh: {image_path}")
            return False

        # Chờ 1.5 giây đầu tiên
        time.sleep(1.5)

        end_time = time.time() + timeout

        while time.time() < end_time:
            try:
                # Tìm vị trí ảnh trên màn hình
                location = pyautogui.locateOnScreen(
                    str(image_path),
                    confidence=confidence
                )

                if location:
                    # Click vào tâm của vị trí tìm được
                    center = pyautogui.center(location)
                    pyautogui.click(center)
                    print(f"[SUCCESS] Đã click vào {image_name} tại {center}")
                    return True

            except Exception as e:
                # Bắt mọi lỗi, không để crash
                print(f"[DEBUG] Lỗi khi tìm {image_name}: {e}")
                pass

            # Chờ 0.5 giây trước khi thử lại
            time.sleep(0.5)

        print(f"[FAIL] Không tìm thấy {image_name} sau {timeout}s")
        return False

    return await asyncio.to_thread(_find_and_click)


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



async def robust_action_step(
    ctx,
    step_name: str,
    image_name: str,
    ai_description: str,
    previous_image_name: str = None,
    status_msg = None
) -> bool:
    """
    Hàm Fallback cực kỳ robust cho mọi bước tương tác GUI.

    Flow:
    1. Thử wait_and_click(image_name)
    2. Nếu fail và có previous_image_name, click lại nút trước và retry
    3. Nếu vẫn fail, dùng AI Vision
    4. Nếu AI cũng fail, chụp ảnh báo lỗi

    Returns:
        True nếu thành công, False nếu thất bại hoàn toàn
    """
    if status_msg:
        await status_msg.edit(content=f"🔍 **{step_name}** - Đang tìm nút...")

    # Bước 1: Thử click bằng Image Recognition
    print(f"[STEP 1] Tìm {image_name}...")
    found = await wait_and_click(image_name, timeout=15, confidence=0.8)

    if found:
        if status_msg:
            await status_msg.edit(content=f"✅ **{step_name}** - Đã click!")
        return True

    # Bước 2: Nếu có previous_image, click lại nút trước
    if previous_image_name:
        print(f"[STEP 2] Retry - Click lại {previous_image_name}...")
        if status_msg:
            await status_msg.edit(content=f"🔄 **{step_name}** - Đang retry...")

        await wait_and_click(previous_image_name, timeout=10, confidence=0.8)
        await asyncio.sleep(1.5)

        # Bước 3: Thử lại lần nữa
        print(f"[STEP 3] Tìm lại {image_name}...")
        found = await wait_and_click(image_name, timeout=15, confidence=0.8)

        if found:
            if status_msg:
                await status_msg.edit(content=f"✅ **{step_name}** - Đã click sau retry!")
            return True

    # Bước 4: Dùng AI Vision
    print(f"[STEP 4] Dùng AI Vision để tìm: {ai_description}")
    if status_msg:
        await status_msg.edit(content=f"🤖 **{step_name}** - Đang dùng AI Vision...")

    result = await ask_ai_for_coordinates(ai_description)

    if result["success"]:
        if status_msg:
            await status_msg.edit(content=f"✅ **{step_name}** - AI đã tìm thấy và click!")
        return True

    # Bước 5: Thất bại hoàn toàn - Chụp ảnh báo lỗi
    print(f"[STEP 5] Thất bại hoàn toàn ở bước: {step_name}")
    if status_msg:
        await status_msg.edit(content=f"❌ **{step_name}** - Thất bại!")

    screenshot_bytes = await capture_screenshot()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    await ctx.send(
        content=f"❌ **Bot bị kẹt ở bước: {step_name}**\n"
                f"Không tìm thấy: `{image_name}`\n"
                f"AI cũng không tìm thấy: `{ai_description}`\n"
                f"Lý do: {result.get('message', 'Unknown')}",
        file=discord.File(
            fp=io.BytesIO(screenshot_bytes),
            filename=f"error_{step_name}_{timestamp}.png"
        )
    )

    return False


# Placeholder for remaining functions - Will be added in next chunk


async def open_pidtoolbox():
    """Mở ứng dụng PIDtoolbox."""
    def _open():
        try:
            app = Application(backend="uia").connect(path=PIDTOOLBOX_PATH, timeout=2)
            return app
        except Exception:
            app = Application(backend="uia").start(PIDTOOLBOX_PATH)
            return app

    return await asyncio.to_thread(_open)


async def maximize_step_resp_window():
    """Phóng to cửa sổ Step Response Tool."""
    def _maximize():
        import time
        time.sleep(1)

        app = Application(backend="uia").connect(title_re=".*Step.*Response.*", timeout=10)
        window = app.top_window()
        window.set_focus()
        window.maximize()

        time.sleep(0.5)

    await asyncio.to_thread(_maximize)


# ==================== BOT EVENTS & COMMANDS ====================

@bot.event
async def on_ready():
    """Event khi bot đã sẵn sàng."""
    print(f'Bot đã đăng nhập với tên: {bot.user.name}')
    print(f'Bot ID: {bot.user.id}')
    print('------')


@bot.command(name='click_ai')
async def click_ai_command(ctx: commands.Context, *, description: str):
    """
    Lệnh !click_ai - Dùng AI Vision để tìm và click vào element.

    Cách dùng: !click_ai <mô tả element>
    Ví dụ: !click_ai nút Run màu xám
    """
    await ctx.send(f"🤖 Đang tìm: `{description}` bằng AI Vision...")

    result = await ask_ai_for_coordinates(description)

    if result["success"]:
        await ctx.send(f"✅ {result['message']}")

        # Chờ 3 giây
        await asyncio.sleep(3)

        # Chụp ảnh xác nhận
        screenshot_bytes = await capture_screenshot()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        await ctx.send(
            content="📸 Ảnh xác nhận sau khi click:",
            file=discord.File(
                fp=io.BytesIO(screenshot_bytes),
                filename=f"click_ai_{timestamp}.png"
            )
        )
    else:
        await ctx.send(f"❌ Không tìm thấy: {result.get('message', 'Unknown')}")


@bot.command(name='tune')
async def tune_command(ctx: commands.Context):
    """
    Lệnh !tune - Xử lý file .bbl với RPA AI-powered cực kỳ robust.

    Cách dùng: !tune (kèm file .bbl đính kèm)
    """
    global current_app
    status_msg = None
    file_path = None

    try:
        # ========== KIỂM TRA FILE ==========
        if not ctx.message.attachments:
            await ctx.send("❌ Vui lòng đính kèm file .bbl")
            return

        attachment = ctx.message.attachments[0]

        if not attachment.filename.lower().endswith('.bbl'):
            await ctx.send("❌ File phải có định dạng .bbl")
            return

        # ========== BƯỚC 1: Tải file ==========
        status_msg = await ctx.send("📥 **[1/11]** Đang tải file xuống...")
        file_path = LOG_DIR / attachment.filename
        await attachment.save(file_path)
        await status_msg.edit(content="✅ **[1/11]** Đã tải file xong!")
        await asyncio.sleep(0.5)

        # ========== BƯỚC 2: Mở App ==========
        await status_msg.edit(content="🚀 **[2/11]** Đang mở PIDtoolbox...")
        try:
            current_app = await asyncio.wait_for(open_pidtoolbox(), timeout=30)
            await status_msg.edit(content="✅ **[2/11]** Đã mở PIDtoolbox!")
            await asyncio.sleep(2)
        except asyncio.TimeoutError:
            await ctx.send("❌ Không thể mở PIDtoolbox (timeout 30s)")
            return

        # ========== BƯỚC 3: Click Open File (ROBUST) ==========
        success = await robust_action_step(
            ctx=ctx,
            step_name="[3/11] Mở hộp thoại chọn file",
            image_name="OpenFile.png",
            ai_description="nút Open File trên thanh công cụ",
            status_msg=status_msg
        )

        if not success:
            return

        await asyncio.sleep(1)

        # ========== BƯỚC 4: Nhập đường dẫn file ==========
        await status_msg.edit(content="⌨️ **[4/11]** Đang nhập đường dẫn file...")

        def type_file_path():
            import time
            time.sleep(0.5)

            file_path_str = str(file_path)
            pyperclip.copy(file_path_str)

            time.sleep(0.5)
            pyautogui.hotkey('ctrl', 'v')

            time.sleep(0.5)
            pyautogui.press('enter')

        await asyncio.to_thread(type_file_path)
        await status_msg.edit(content="✅ **[4/11]** Đã nhập đường dẫn!")
        await asyncio.sleep(3)

        # ========== BƯỚC 5-6: Kiểm tra và chọn Session ==========
        await status_msg.edit(content="🔍 **[5/11]** Đang kiểm tra hộp thoại session...")

        found_select_all = await wait_and_click("SelectAll.png", timeout=5, confidence=0.8)

        if found_select_all:
            await status_msg.edit(content="✅ **[5/11]** Tìm thấy hộp thoại session!")
            await asyncio.sleep(0.5)

            await status_msg.edit(content="☑️ **[6/11]** Đang nhấn OK...")
            found_ok = await wait_and_click("Ok.png", timeout=10, confidence=0.8)

            if not found_ok:
                await ctx.send("❌ Không tìm thấy nút OK")
                return

            await status_msg.edit(content="✅ **[6/11]** Đã chọn session!")
        else:
            await status_msg.edit(content="ℹ️ **[5/11]** File 1 session, bỏ qua!")
            print("Log: File 1 session")

        await asyncio.sleep(1)

        # ========== BƯỚC 7: Mở Step Response Tool (ROBUST) ==========
        success = await robust_action_step(
            ctx=ctx,
            step_name="[7/11] Mở Step Response Tool",
            image_name="StepRespTool.png",
            ai_description="nút Step Response Tool trên thanh công cụ",
            status_msg=status_msg
        )

        if not success:
            return

        await asyncio.sleep(2)

        # ========== BƯỚC 8: Phóng to cửa sổ ==========
        await status_msg.edit(content="🖥️ **[8/11]** Đang phóng to cửa sổ...")
        try:
            await asyncio.wait_for(maximize_step_resp_window(), timeout=10)
            await status_msg.edit(content="✅ **[8/11]** Đã phóng to!")
        except Exception as e:
            await ctx.send(f"⚠️ Không phóng to được: {e}")

        await asyncio.sleep(0.5)

        # ========== BƯỚC 9: Chọn file bằng AI ==========
        await status_msg.edit(content="📋 **[9/11]** Đang chọn file bằng AI...")

        result = await ask_ai_for_coordinates(
            "Ô danh sách chứa tên các file bên dưới dòng chữ 'select files (max 10)'"
        )

        if result["success"]:
            await status_msg.edit(content="✅ **[9/11]** Đã click vào danh sách file!")

            # Ctrl + A để bôi đen
            def select_all():
                import time
                time.sleep(0.5)
                pyautogui.hotkey('ctrl', 'a')
                time.sleep(0.5)

            await asyncio.to_thread(select_all)
            await status_msg.edit(content="✅ **[9/11]** Đã chọn tất cả file!")
        else:
            await ctx.send(f"⚠️ Không tìm thấy danh sách file, nhưng tiếp tục...")

        await asyncio.sleep(0.5)

        # ========== BƯỚC 10: Bật Y Corr ==========
        await status_msg.edit(content="🎛️ **[10/11]** Đang bật Y Corr...")
        found = await wait_and_click("Y corr d.png", timeout=5, confidence=0.8)

        if not found:
            await status_msg.edit(content="ℹ️ **[10/11]** Y Corr đã bật sẵn!")
        else:
            await status_msg.edit(content="✅ **[10/11]** Đã bật Y Corr!")

        await asyncio.sleep(2)

        # ========== BƯỚC 11: Chụp ảnh kết quả ==========
        await status_msg.edit(content="📸 **[11/11]** Đang chụp ảnh kết quả...")
        final_screenshot = await capture_screenshot()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"pidtoolbox_{timestamp}.png"

        await ctx.send(
            content="✅ **Hoàn thành!** Đây là kết quả:",
            file=discord.File(
                fp=io.BytesIO(final_screenshot),
                filename=filename
            )
        )

        # Dọn dẹp
        await status_msg.edit(content="🧹 Đang dọn dẹp...")
        if file_path and file_path.exists():
            file_path.unlink(missing_ok=True)

        await status_msg.edit(content="✨ **Hoàn tất toàn bộ RPA AI-powered!**")

    except Exception as e:
        await ctx.send(f"❌ Lỗi: {str(e)}")
        print(f"Lỗi chi tiết: {e}")
        import traceback
        traceback.print_exc()

    finally:
        if file_path and file_path.exists():
            try:
                file_path.unlink(missing_ok=True)
            except:
                pass


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("❌ DISCORD_TOKEN chưa được thiết lập")
        exit(1)

    if not OPENAI_API_KEY:
        print("❌ OPENAI_API_KEY chưa được thiết lập")
        exit(1)

    print("🤖 Đang khởi động bot AI-powered...")
    print(f"📁 Assets: {ASSETS_DIR.absolute()}")
    print(f"📁 Logs: {LOG_DIR.absolute()}")
    bot.run(DISCORD_TOKEN)

