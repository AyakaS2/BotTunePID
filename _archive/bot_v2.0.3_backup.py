import discord
from discord.ext import commands
import os
import asyncio
import base64
import io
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


# ==================== HELPER FUNCTIONS ====================

async def wait_and_click(image_name: str, timeout: int = 20, confidence: float = 0.8) -> bool:
    """
    Tìm ảnh trên màn hình và click vào vị trí đó.

    Args:
        image_name: Tên file ảnh trong thư mục assets (ví dụ: "OpenFile.png")
        timeout: Thời gian chờ tối đa (giây)
        confidence: Độ tin cậy khi tìm ảnh (0.0 - 1.0)

    Returns:
        True nếu tìm thấy và click thành công, False nếu không
    """
    def _find_and_click():
        image_path = ASSETS_DIR / image_name
        if not image_path.exists():
            raise FileNotFoundError(f"Không tìm thấy file ảnh: {image_path}")

        end_time = datetime.now().timestamp() + timeout

        while datetime.now().timestamp() < end_time:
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
                    return True

            except pyautogui.ImageNotFoundException:
                pass

            # Chờ 0.5 giây trước khi thử lại
            import time
            time.sleep(0.5)

        return False

    return await asyncio.to_thread(_find_and_click)


async def wait_for_screen_state(description: str, timeout: int = 30) -> bool:
    """
    Sử dụng AI Vision để kiểm tra trạng thái màn hình.

    Args:
        description: Mô tả trạng thái cần kiểm tra
        timeout: Thời gian chờ tối đa (giây)

    Returns:
        True nếu màn hình đạt trạng thái mong muốn, False nếu timeout
    """
    async def check_screen():
        # Chụp toàn bộ màn hình
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # Màn hình chính
            screenshot = sct.grab(monitor)

            # Chuyển sang PIL Image
            img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)

            # Chuyển sang bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)

            return img_bytes.getvalue()

    async def verify_with_ai(image_bytes: bytes) -> bool:
        try:
            # Encode ảnh sang base64
            base64_image = base64.b64encode(image_bytes).decode('utf-8')

            # Gọi API AI với vision
            response = await asyncio.to_thread(
                lambda: openai_client.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": f"Màn hình này có hiển thị {description} không? Trả lời YES hoặc NO"
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{base64_image}"
                                    }
                                }
                            ]
                        }
                    ],
                    max_tokens=10
                )
            )

            answer = response.choices[0].message.content.strip().upper()
            return "YES" in answer

        except Exception as e:
            print(f"Lỗi khi gọi AI: {e}")
            return False

    # Vòng lặp kiểm tra
    end_time = datetime.now().timestamp() + timeout

    while datetime.now().timestamp() < end_time:
        try:
            # Chụp màn hình
            screenshot_bytes = await check_screen()

            # Kiểm tra với AI
            is_ready = await verify_with_ai(screenshot_bytes)

            if is_ready:
                return True

            # Chờ 1 giây trước khi kiểm tra lại
            await asyncio.sleep(1)

        except Exception as e:
            print(f"Lỗi khi kiểm tra trạng thái màn hình: {e}")
            await asyncio.sleep(1)

    return False


async def open_pidtoolbox():
    """Mở ứng dụng PIDtoolbox."""
    def _open():
        try:
            # Kiểm tra xem app đã mở chưa
            app = Application(backend="uia").connect(path=PIDTOOLBOX_PATH, timeout=2)
            return app
        except Exception:
            # Chưa mở, tiến hành mở app
            app = Application(backend="uia").start(PIDTOOLBOX_PATH)
            return app

    return await asyncio.to_thread(_open)


async def capture_full_screenshot() -> bytes:
    """
    Chụp toàn bộ màn hình.

    Returns:
        Dữ liệu ảnh ở dạng bytes
    """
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


async def maximize_step_resp_window():
    """Phóng to cửa sổ Step Response Tool."""
    def _maximize():
        import time
        time.sleep(1)

        # Tìm cửa sổ Step Response
        app = Application(backend="uia").connect(title_re=".*Step.*Response.*", timeout=10)
        window = app.top_window()
        window.set_focus()
        window.maximize()

        time.sleep(0.5)

    await asyncio.to_thread(_maximize)


async def select_files_in_step_resp():
    """Click vào dòng file đầu tiên trong danh sách và bôi đen tất cả."""
    def _select():
        import time

        # Tìm cửa sổ Step Response để lấy tọa độ chính xác
        app = Application(backend="uia").connect(title_re=".*Step.*Response.*", timeout=10)
        window = app.top_window()
        rect = window.rectangle()

        # Tính tọa độ để click vào dòng file đầu tiên
        # X: 85-90% chiều rộng cửa sổ từ mép trái
        # Y: 10-12% chiều cao cửa sổ từ mép trên (vị trí dòng file đầu tiên)
        x = rect.left + int(rect.width() * 0.87)  # 87% từ mép trái
        y = rect.top + int(rect.height() * 0.11)   # 11% từ mép trên

        # Click vào dòng file đầu tiên để focus vào bảng
        pyautogui.click(x, y)
        time.sleep(0.5)  # Chờ bảng nhận focus

        # Bôi đen tất cả (Ctrl + A)
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.5)  # Chờ sau khi bôi đen

    await asyncio.to_thread(_select)


# ==================== BOT EVENTS & COMMANDS ====================

@bot.event
async def on_ready():
    """Event khi bot đã sẵn sàng."""
    print(f'Bot đã đăng nhập với tên: {bot.user.name}')
    print(f'Bot ID: {bot.user.id}')
    print('------')


@bot.command(name='tune')
async def tune_command(ctx: commands.Context):
    """
    Lệnh !tune - Xử lý file .bbl với quy trình RPA chi tiết.

    Cách dùng: !tune (kèm file .bbl đính kèm)
    """
    global current_app
    status_msg = None
    file_path = None

    try:
        # ========== BƯỚC 0: Kiểm tra file đính kèm ==========
        if not ctx.message.attachments:
            await ctx.send("❌ Vui lòng đính kèm file .bbl khi sử dụng lệnh !tune")
            return

        attachment = ctx.message.attachments[0]

        # Kiểm tra định dạng file (không phân biệt hoa thường)
        if not attachment.filename.lower().endswith('.bbl'):
            await ctx.send("❌ File phải có định dạng .bbl hoặc .BBL")
            return

        # ========== BƯỚC 1: Tải file ==========
        status_msg = await ctx.send("📥 **[1/12]** Đang tải file xuống...")
        file_path = LOG_DIR / attachment.filename
        await attachment.save(file_path)
        await status_msg.edit(content="✅ **[1/12]** Đã tải file xong!")
        await asyncio.sleep(0.5)

        # ========== BƯỚC 2: Mở App ==========
        await status_msg.edit(content="🚀 **[2/12]** Đang mở PIDtoolbox...")
        try:
            current_app = await asyncio.wait_for(open_pidtoolbox(), timeout=30)
            await status_msg.edit(content="✅ **[2/12]** Đã mở PIDtoolbox!")
            await asyncio.sleep(1)
        except asyncio.TimeoutError:
            await ctx.send("❌ Không thể mở PIDtoolbox (timeout 30s)")
            return

        # ========== BƯỚC 3: Chờ App Load Xong ==========
        await status_msg.edit(content="⏳ **[3/12]** Đang chờ app load...")
        is_ready = await wait_for_screen_state(
            "Giao diện chính của app PIDtoolbox với nút Open File",
            timeout=30
        )

        if not is_ready:
            await ctx.send("⚠️ Không thể xác nhận app đã load xong, nhưng tiếp tục thử...")
        else:
            await status_msg.edit(content="✅ **[3/12]** App đã sẵn sàng!")

        await asyncio.sleep(0.5)

        # ========== BƯỚC 4: Mở File (Click nút Open File) ==========
        await status_msg.edit(content="📂 **[4/12]** Đang mở hộp thoại chọn file...")
        found = await wait_and_click("OpenFile.png", timeout=20, confidence=0.8)

        if not found:
            await ctx.send("❌ Không tìm thấy nút Open File trên màn hình")
            return

        await status_msg.edit(content="✅ **[4/12]** Đã click nút Open File!")
        await asyncio.sleep(1)

        # ========== BƯỚC 5: Nhập đường dẫn file ==========
        await status_msg.edit(content="⌨️ **[5/12]** Đang nhập đường dẫn file...")

        def type_file_path():
            import time
            time.sleep(0.5)

            # Sử dụng Clipboard thay vì pyautogui.write() để tránh lỗi với ký tự đặc biệt
            file_path_str = str(file_path)
            pyperclip.copy(file_path_str)

            time.sleep(0.5)

            # Dán đường dẫn bằng Ctrl+V
            pyautogui.hotkey('ctrl', 'v')

            time.sleep(0.5)
            pyautogui.press('enter')

        await asyncio.to_thread(type_file_path)
        await status_msg.edit(content="✅ **[5/12]** Đã nhập đường dẫn!")

        # Chờ app xử lý
        await asyncio.sleep(3)

        # ========== BƯỚC 6-7: Kiểm tra và chọn Session (nếu có) ==========
        await status_msg.edit(content="🔍 **[6/12]** Đang kiểm tra hộp thoại chọn session...")

        # Kiểm tra xem có hộp thoại chọn session không (timeout ngắn 5 giây)
        found_select_all = await wait_and_click("SelectAll.png", timeout=5, confidence=0.8)

        if found_select_all:
            # File có nhiều session, cần chọn
            await status_msg.edit(content="✅ **[6/12]** Tìm thấy hộp thoại chọn session!")
            await asyncio.sleep(0.5)

            # Click OK
            await status_msg.edit(content="☑️ **[7/12]** Đang nhấn OK...")
            found_ok = await wait_and_click("Ok.png", timeout=10, confidence=0.8)

            if not found_ok:
                await ctx.send("❌ Không tìm thấy nút OK")
                return

            await status_msg.edit(content="✅ **[7/12]** Đã chọn tất cả session và nhấn OK!")
        else:
            # File chỉ có 1 session, không có hộp thoại
            await status_msg.edit(content="ℹ️ **[6/12]** File chỉ có 1 session, bỏ qua bước chọn!")
            print("Log: File 1 session, bỏ qua bước chọn session")

        await asyncio.sleep(1)

        # ========== BƯỚC 8: Mở Step Resp Tool ==========
        await status_msg.edit(content="🔧 **[8/12]** Đang mở Step Response Tool...")
        found = await wait_and_click("StepRespTool.png", timeout=20, confidence=0.8)

        if not found:
            await ctx.send("❌ Không tìm thấy nút Step Response Tool")
            return

        await status_msg.edit(content="✅ **[8/12]** Đã click Step Response Tool!")
        await asyncio.sleep(2)

        # ========== BƯỚC 9: Chờ cửa sổ mới mở ==========
        await status_msg.edit(content="⏳ **[9/12]** Đang chờ cửa sổ Step Response mở...")
        is_ready = await wait_for_screen_state(
            "Cửa sổ Step Response Tool với danh sách file bên phải",
            timeout=30
        )

        if not is_ready:
            await ctx.send("⚠️ Không thể xác nhận cửa sổ mới, nhưng tiếp tục thử...")
        else:
            await status_msg.edit(content="✅ **[9/12]** Cửa sổ Step Response đã mở!")

        await asyncio.sleep(0.5)

        # ========== BƯỚC 10: Phóng to cửa sổ ==========
        await status_msg.edit(content="🖥️ **[10/12]** Đang phóng to cửa sổ...")
        try:
            await asyncio.wait_for(maximize_step_resp_window(), timeout=10)
            await status_msg.edit(content="✅ **[10/12]** Đã phóng to cửa sổ!")
        except Exception as e:
            await ctx.send(f"⚠️ Không thể phóng to cửa sổ: {e}, nhưng tiếp tục...")

        await asyncio.sleep(0.5)

        # ========== BƯỚC 10.5: Bôi đen file ==========
        await status_msg.edit(content="📋 **[10.5/12]** Đang chọn file trong danh sách...")
        try:
            await select_files_in_step_resp()
            await status_msg.edit(content="✅ **[10.5/12]** Đã chọn file!")
        except Exception as e:
            await ctx.send(f"⚠️ Không thể chọn file: {e}, nhưng tiếp tục...")

        await asyncio.sleep(0.5)

        # ========== BƯỚC 11: Bật Y Corr ==========
        await status_msg.edit(content="🎛️ **[11/12]** Đang bật Y Corr...")
        found = await wait_and_click("Y corr d.png", timeout=5, confidence=0.8)

        if not found:
            await status_msg.edit(content="ℹ️ **[11/12]** Y Corr đã bật sẵn hoặc không tìm thấy!")
        else:
            await status_msg.edit(content="✅ **[11/12]** Đã bật Y Corr!")

        await asyncio.sleep(1)

        # ========== BƯỚC 12: Chờ xử lý và chụp ảnh ==========
        await status_msg.edit(content="⏳ **[12/12]** Đang chờ biểu đồ vẽ xong...")
        is_ready = await wait_for_screen_state(
            "Biểu đồ Step Response đã hiện lên rõ nét",
            timeout=30
        )

        if not is_ready:
            await ctx.send("⚠️ Không thể xác nhận biểu đồ đã xong, nhưng vẫn chụp ảnh...")
        else:
            await status_msg.edit(content="✅ **[12/12]** Biểu đồ đã sẵn sàng!")

        await asyncio.sleep(1)

        # ========== Chụp ảnh và gửi Discord ==========
        await status_msg.edit(content="📸 Đang chụp ảnh màn hình...")
        final_screenshot = await capture_full_screenshot()

        # Tạo file Discord để gửi
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"pidtoolbox_{timestamp}.png"
        discord_file = discord.File(
            fp=io.BytesIO(final_screenshot),
            filename=filename
        )

        # Gửi ảnh lên Discord
        await ctx.send(
            content="✅ **Hoàn thành!** Đây là kết quả:",
            file=discord_file
        )

        # ========== Dọn dẹp ==========
        await status_msg.edit(content="🧹 Đang dọn dẹp...")
        if file_path and file_path.exists():
            file_path.unlink(missing_ok=True)

        await status_msg.edit(content="✨ **Hoàn tất toàn bộ quá trình RPA!**")

    except FileNotFoundError as e:
        await ctx.send(f"❌ Lỗi: Không tìm thấy file ảnh template - {str(e)}\n\n"
                      f"Hãy đảm bảo các file ảnh sau tồn tại trong thư mục `assets/`:\n"
                      f"- OpenFile.png\n"
                      f"- SelectAll.png\n"
                      f"- Ok.png\n"
                      f"- StepRespTool.png\n"
                      f"- Y corr d.png")

    except asyncio.TimeoutError:
        await ctx.send("❌ Quá thời gian chờ (timeout)")

    except Exception as e:
        await ctx.send(f"❌ Lỗi không mong muốn: {str(e)}")
        print(f"Lỗi chi tiết: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # Dọn dẹp cuối cùng
        if file_path and file_path.exists():
            try:
                file_path.unlink(missing_ok=True)
            except:
                pass


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("❌ Lỗi: DISCORD_TOKEN chưa được thiết lập trong file .env")
        exit(1)

    if not OPENAI_API_KEY:
        print("❌ Lỗi: OPENAI_API_KEY chưa được thiết lập trong file .env")
        exit(1)

    print("🤖 Đang khởi động bot...")
    print(f"📁 Thư mục assets: {ASSETS_DIR.absolute()}")
    print(f"📁 Thư mục logs: {LOG_DIR.absolute()}")
    bot.run(DISCORD_TOKEN)
