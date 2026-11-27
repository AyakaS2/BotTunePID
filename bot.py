import asyncio
import io
import re
from datetime import datetime
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

# Import window_utils trước để bật DPI awareness sớm nhất
import window_utils  # noqa: F401
from ai_analyzer import analyze_step_response_image, ask_ai_for_coordinates
from config import (
    ASSETS_DIR,
    CATEGORY_TUNE_CHANNELS,
    CHANNEL_CONFIG,
    CHANNEL_START_TUNING,
    CONFIG_FILE,
    DISCORD_TOKEN,
    LOG_DIR,
    OWNER_ID,
    load_ai_config,
    save_ai_config,
)
from profile_store import format_quad_profile_text, load_quad_profile, save_quad_profile
from vision import take_screenshot
from workflows import reset_main_app, run_step_response_workflow

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Concurrency lock để tránh nhiều lệnh RPA chạy đè lên chuột/bàn phím/app
rpa_lock = asyncio.Lock()


def _normalize_channel_name(user: discord.abc.User) -> str:
    """Chuẩn hóa tên user thành tên text channel hợp lệ trên Discord."""
    raw_name = getattr(user, "display_name", None) or user.name or "user"
    normalized = "".join(
        c if (c.isalnum() and c.isascii()) or c in " -_" else ""
        for c in raw_name
    ).lower().replace(" ", "-").strip("-")
    return normalized or f"user-{user.id}"


def _split_discord_message(text: str, limit: int = 1900) -> list[str]:
    """Chia văn bản dài thành nhiều đoạn <= 1900 ký tự để không vượt giới hạn 2000 ký tự của Discord."""
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= limit:
            chunks.append(remaining)
            break
        split_idx = remaining.rfind("\n", 0, limit)
        if split_idx <= 0:
            split_idx = limit
        chunks.append(remaining[:split_idx].rstrip())
        remaining = remaining[split_idx:].lstrip()
    return chunks


# ==================== DISCORD UI COMPONENTS ====================

def _find_existing_tune_channel(guild: discord.Guild, user: discord.abc.User):
    """Tìm kênh tune đã có của user trong CATEGORY_TUNE_CHANNELS."""
    category = discord.utils.get(guild.categories, id=CATEGORY_TUNE_CHANNELS)
    if not category:
        return None, None
    user_name_normalized = _normalize_channel_name(user)
    user_id_str = str(user.id)
    for channel in category.channels:
        if isinstance(channel, discord.TextChannel):
            channel_name_lower = channel.name.lower()
            if user_name_normalized in channel_name_lower or user_id_str in channel_name_lower:
                if channel.permissions_for(user).read_messages:
                    return category, channel
    return category, None


async def _create_tune_channel(interaction: discord.Interaction, category: discord.CategoryChannel):
    """Tạo kênh tune riêng cho user và gửi hướng dẫn chào mừng."""
    guild = interaction.guild
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True),
    }

    new_channel = await guild.create_text_channel(
        name=_normalize_channel_name(interaction.user),
        category=category,
        overwrites=overwrites,
    )

    profile = load_quad_profile(interaction.user.id)
    profile_text = format_quad_profile_text(profile)
    profile_block = (
        f"\n📋 **Thông số Quad đã lưu:**\n{profile_text}\n"
        if profile_text
        else "\n💡 *Bạn chưa nhập thông số Quad/PID — dùng `/setquad` để AI tư vấn chính xác hơn.*\n"
    )

    await interaction.followup.send(
        f"✅ Đã tạo kênh tune cho bạn: {new_channel.mention}",
        ephemeral=True,
    )

    await new_channel.send(
        f"👋 Chào mừng {interaction.user.mention}!\n\n"
        f"Đây là kênh tune riêng của bạn. Các lệnh có sẵn:\n"
        f"• `/tune <file>` - Xem biểu đồ Step Response (hỗ trợ 1 hoặc nhiều chuyến bay)\n"
        f"• `/tuneai <file>` - Phân tích PID bằng AI (bắt buộc 1 chuyến bay & FF = 0)\n"
        f"• `/setquad` - Cập nhật thông số quad hoặc gửi **ảnh bảng PID Sliders** Betaflight\n"
        f"• `/end` - Xóa kênh này khi hoàn thành\n"
        f"{profile_block}"
    )


class QuadProfileModal(discord.ui.Modal, title="Thông số Quad & PID hiện tại"):
    """Form nhập thông số quad khi tạo kênh tune lần đầu."""

    quad_size = discord.ui.TextInput(
        label="Kích thước Quad (inch)",
        placeholder="VD: 5 inch, 3.5 inch, 7 inch...",
        required=True,
        max_length=50,
    )
    prop = discord.ui.TextInput(
        label="Cánh quạt (Prop)",
        placeholder="VD: HQProp 5x4.3x3, Gemfan 3520...",
        required=True,
        max_length=80,
    )
    battery = discord.ui.TextInput(
        label="Pin (Battery)",
        placeholder="VD: 6S 1300mAh, 4S 850mAh...",
        required=True,
        max_length=80,
    )
    motor = discord.ui.TextInput(
        label="Motor",
        placeholder="VD: 2207 1950KV, 1404 3800KV...",
        required=True,
        max_length=80,
    )
    pid_text = discord.ui.TextInput(
        label="Bảng PID / Sliders hiện tại (tùy chọn)",
        placeholder="VD: Damping 1.10, Tracking 0.80... (hoặc bỏ trống rồi gửi ảnh qua /setquad)",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=500,
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            save_quad_profile(
                user_id=interaction.user.id,
                quad_size=self.quad_size.value,
                prop=self.prop.value,
                battery=self.battery.value,
                motor=self.motor.value,
                pid_text=self.pid_text.value,
            )
            category, existing_channel = _find_existing_tune_channel(interaction.guild, interaction.user)
            if not category:
                await interaction.followup.send("❌ Không tìm thấy danh mục kênh tune!", ephemeral=True)
                return
            if existing_channel:
                await interaction.followup.send(
                    f"✅ Đã lưu thông số Quad! Kênh tune của bạn: {existing_channel.mention}",
                    ephemeral=True,
                )
                return
            await _create_tune_channel(interaction, category)
        except Exception as e:
            await interaction.followup.send(f"❌ Lỗi khi tạo kênh: {e}", ephemeral=True)


class StartTuningButton(discord.ui.View):
    """Nút Start Tuning để tạo kênh."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Start Tuning", style=discord.ButtonStyle.primary, custom_id="start_tuning_btn")
    async def start_tuning_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Xử lý khi user bấm nút Start Tuning."""
        category, existing_channel = _find_existing_tune_channel(interaction.guild, interaction.user)

        if not category:
            await interaction.response.send_message("❌ Không tìm thấy danh mục kênh tune!", ephemeral=True)
            return

        if existing_channel:
            await interaction.response.send_message(
                f"✅ Bạn đã có kênh tune rồi: {existing_channel.mention}",
                ephemeral=True,
            )
            return

        # Nếu user chưa lưu thông số quad bao giờ -> hiện form nhập thông số trước khi tạo kênh
        if load_quad_profile(interaction.user.id) is None:
            await interaction.response.send_modal(QuadProfileModal())
            return

        await interaction.response.defer(ephemeral=True)
        try:
            await _create_tune_channel(interaction, category)
        except Exception as e:
            await interaction.followup.send(f"❌ Lỗi khi tạo kênh: {e}", ephemeral=True)


async def get_user_tune_channel(guild, user_id: int):
    """Lấy kênh tune của user trong danh mục CATEGORY_TUNE_CHANNELS."""
    category = discord.utils.get(guild.categories, id=CATEGORY_TUNE_CHANNELS)
    if not category:
        return None

    user = guild.get_member(user_id)
    if not user:
        return None

    user_name_normalized = _normalize_channel_name(user)
    user_id_str = str(user_id)

    for channel in category.channels:
        if isinstance(channel, discord.TextChannel):
            channel_name_lower = channel.name.lower()
            if user_name_normalized in channel_name_lower or user_id_str in channel_name_lower:
                if channel.permissions_for(user).read_messages:
                    return channel
    return None


# ==================== SHARED TUNE HANDLER ====================

async def _execute_tune_flow(interaction: discord.Interaction, file: discord.Attachment, use_ai: bool) -> None:
    """Luồng dùng chung cho /tune và /tuneai."""
    await interaction.response.defer()

    try:
        if not file.filename.lower().endswith(".bbl"):
            await interaction.followup.send("❌ File phải có đuôi `.bbl`!")
            return

        await interaction.edit_original_response(content="📥 Đang tải file...")

        safe_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{Path(file.filename).name}"
        log_file_path = LOG_DIR / safe_filename
        await file.save(log_file_path)

        if rpa_lock.locked():
            await interaction.edit_original_response(
                content=f"✅ Đã tải `{file.filename}`. ⏳ Đang chờ lượt xử lý trước hoàn tất..."
            )
        else:
            await interaction.edit_original_response(content=f"✅ Đã tải file: `{file.filename}`")

        async with rpa_lock:
            try:
                success = await run_step_response_workflow(
                    interaction,
                    log_file_path,
                    allow_multi_session=not use_ai,
                )

                if success:
                    await interaction.edit_original_response(content="📸 Đang chụp kết quả...")
                    screenshot = await take_screenshot(interaction.user.id)
                    result_filename = f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

                    if not use_ai:
                        await interaction.followup.send(
                            content="🎉 **Hoàn thành!**",
                            file=discord.File(fp=io.BytesIO(screenshot), filename=result_filename),
                        )
                    else:
                        await interaction.edit_original_response(content="🤖 AI đang phân tích biểu đồ PID...")
                        ai_result = await analyze_step_response_image(screenshot, user_id=interaction.user.id)

                        if not ai_result.get("success"):
                            await interaction.followup.send(
                                content=f"⚠️ Đã chụp biểu đồ nhưng AI phân tích thất bại: {ai_result.get('message')}",
                                file=discord.File(fp=io.BytesIO(screenshot), filename=result_filename),
                            )
                        else:
                            analysis_text = ai_result["analysis"]
                            if load_quad_profile(interaction.user.id) is None:
                                analysis_text += "\n\n💡 *Mẹo: Dùng `/setquad` để lưu thông số quad & ảnh bảng PID Sliders giúp AI tư vấn chính xác hơn!*"
                            chunks = _split_discord_message(analysis_text, limit=1900)
                            await interaction.followup.send(
                                content=f"🤖 **Phân tích PID bằng AI:**\n\n{chunks[0]}",
                                file=discord.File(fp=io.BytesIO(screenshot), filename=result_filename),
                            )
                            for extra_chunk in chunks[1:]:
                                await interaction.followup.send(content=extra_chunk)
            finally:
                await reset_main_app()

    except Exception as e:
        await interaction.followup.send(f"❌ Lỗi: {e}")


# ==================== SLASH COMMANDS ====================

@bot.tree.command(name="tune", description="Tải file BBL và chạy Step Response (xem biểu đồ cơ bản)")
@app_commands.describe(file="File .bbl cần xử lý")
async def tune_command(interaction: discord.Interaction, file: discord.Attachment):
    """Lệnh /tune - Xem Step Response cơ bản (hỗ trợ 1 hoặc nhiều chuyến bay)."""
    await _execute_tune_flow(interaction, file, use_ai=False)


@bot.tree.command(name="tuneai", description="Phân tích Step Response bằng AI (bắt buộc 1 chuyến bay & FF = 0)")
@app_commands.describe(file="File .bbl (1 chuyến bay, FF = 0)")
async def tuneai_command(interaction: discord.Interaction, file: discord.Attachment):
    """Lệnh /tuneai - Chụp Step Response và gửi AI phân tích PID."""
    await _execute_tune_flow(interaction, file, use_ai=True)


@bot.tree.command(name="setquad", description="Lưu/cập nhật thông số quad và ảnh bảng PID Sliders (chỉ cần nhập 1 lần)")
@app_commands.describe(
    quad_size="Kích thước quad (vd: 5 inch, 3.5 inch)",
    prop="Loại cánh (vd: HQProp 5x4.3x3)",
    battery="Loại pin (vd: 6S 1300mAh)",
    motor="Motor (vd: 2207 1950KV)",
    pid_text="Chỉ số PID / Sliders dạng chữ (nếu không gửi ảnh)",
    pid_image="Ảnh chụp màn hình tab PID Tuning Sliders trong Betaflight",
)
async def setquad_command(
    interaction: discord.Interaction,
    quad_size: str = "",
    prop: str = "",
    battery: str = "",
    motor: str = "",
    pid_text: str = "",
    pid_image: discord.Attachment = None,
):
    """Lưu thông số quad & ảnh/text bảng PID hiện tại để AI tự động dùng cho các lần /tuneai."""
    await interaction.response.defer(ephemeral=True)

    if not any([quad_size, prop, battery, motor, pid_text, pid_image]):
        existing = load_quad_profile(interaction.user.id)
        if not existing:
            await interaction.followup.send(
                "ℹ️ Bạn chưa lưu thông số quad nào. Hãy truyền ít nhất 1 trường (hoặc đính kèm `pid_image`) để lưu.",
                ephemeral=True,
            )
            return
        img_note = "\n• Ảnh bảng PID Sliders: ✅ Đã lưu" if existing.get("has_pid_image") else ""
        await interaction.followup.send(
            f"📋 **Thông số Quad hiện tại của bạn:**\n{format_quad_profile_text(existing)}{img_note}",
            ephemeral=True,
        )
        return

    pid_image_bytes = None
    if pid_image is not None:
        if not (pid_image.content_type or "").startswith("image/"):
            await interaction.followup.send("❌ `pid_image` phải là file ảnh (PNG/JPG)!", ephemeral=True)
            return
        pid_image_bytes = await pid_image.read()

    updated = save_quad_profile(
        user_id=interaction.user.id,
        quad_size=quad_size,
        prop=prop,
        battery=battery,
        motor=motor,
        pid_text=pid_text,
        pid_image_bytes=pid_image_bytes,
    )
    img_note = "\n• Ảnh bảng PID Sliders: ✅ Đã lưu" if updated.get("has_pid_image") else ""
    await interaction.followup.send(
        f"✅ **Đã lưu thông số Quad!** AI sẽ tự động dùng thông số này cho các lần `/tuneai`:\n"
        f"{format_quad_profile_text(updated)}{img_note}",
        ephemeral=True,
    )


@bot.tree.command(name="d", description="Tải file BBL về máy và đổi tên (không chạy RPA)")
@app_commands.describe(
    file="File .bbl cần tải",
    note="Ghi chú tùy chọn (sẽ gắn vào tên file)",
)
async def d_command(interaction: discord.Interaction, file: discord.Attachment, note: str = None):
    """Lệnh /d - Chỉ tải file .bbl về LOG_DIR, đổi tên theo thời gian + ghi chú."""
    await interaction.response.defer()

    if not file.filename.lower().endswith(".bbl"):
        await interaction.followup.send("❌ Chỉ nhận file .bbl!")
        return

    time_str = datetime.now().strftime("%d-%m-%Y_%H.%M")
    safe_note = ""
    if note:
        safe_note = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", note)
        safe_note = safe_note.strip().replace(" ", "_")[:50]

    new_filename = f"{time_str}_{safe_note}.bbl" if safe_note else f"{time_str}.bbl"
    log_file_path = LOG_DIR / new_filename

    try:
        await file.save(log_file_path)
        await interaction.followup.send(f"✅ Đã tải và lưu file thành công:\n`{new_filename}`")
    except Exception as e:
        await interaction.followup.send(f"❌ Lỗi khi lưu file: {e}")


@bot.tree.command(name="screen", description="[Owner] Chụp toàn màn hình")
async def screen_command(interaction: discord.Interaction):
    """Lệnh /screen - Chỉ Owner."""
    if interaction.user.id != OWNER_ID:
        await interaction.response.send_message("❌ Chỉ Owner mới dùng được lệnh này!", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        screenshot = await take_screenshot(interaction.user.id)
        await interaction.followup.send(
            file=discord.File(
                fp=io.BytesIO(screenshot),
                filename=f"screen_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
            )
        )
    except Exception as e:
        await interaction.followup.send(f"❌ Lỗi: {e}")


@bot.tree.command(name="click", description="[Owner] Dùng AI tìm và click ngay")
@app_commands.describe(description="Mô tả element cần click")
async def click_command(interaction: discord.Interaction, description: str):
    """Lệnh /click - Chỉ Owner, dùng AI click trực tiếp."""
    if interaction.user.id != OWNER_ID:
        await interaction.response.send_message("❌ Chỉ Owner mới dùng được lệnh này!", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        await interaction.edit_original_response(content=f"🤖 Đang tìm: {description}...")
        result = await ask_ai_for_coordinates(description, interaction.user.id)

        if result["success"]:
            screenshot = await take_screenshot(interaction.user.id)
            await interaction.followup.send(
                content=f"✅ Đã click vào: ({result['x']}, {result['y']})",
                file=discord.File(
                    fp=io.BytesIO(screenshot),
                    filename=f"click_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
                ),
            )
        else:
            await interaction.followup.send(f"❌ Không tìm thấy: {result.get('message')}")
    except Exception as e:
        await interaction.followup.send(f"❌ Lỗi: {e}")


@bot.tree.command(name="end", description="Xóa kênh tune hiện tại")
async def end_command(interaction: discord.Interaction):
    """Lệnh /end - Xóa kênh tune."""
    await interaction.response.defer(ephemeral=True)

    try:
        category = discord.utils.get(interaction.guild.categories, id=CATEGORY_TUNE_CHANNELS)
        if not category or interaction.channel.category_id != CATEGORY_TUNE_CHANNELS:
            await interaction.followup.send("❌ Lệnh này chỉ dùng trong kênh tune!", ephemeral=True)
            return

        is_owner = interaction.user.id == OWNER_ID
        is_channel_owner = interaction.channel.permissions_for(interaction.user).read_messages
        if not (is_owner or is_channel_owner):
            await interaction.followup.send("❌ Bạn không có quyền xóa kênh này!", ephemeral=True)
            return

        channel_name = interaction.channel.name
        await interaction.followup.send(f"✅ Đang xóa kênh `{channel_name}`...", ephemeral=True)
        await asyncio.sleep(2)
        await interaction.channel.delete()
    except Exception as e:
        await interaction.followup.send(f"❌ Lỗi: {e}", ephemeral=True)


@bot.tree.command(name="set_url", description="[Owner] Set OpenAI Base URL")
@app_commands.describe(url="Base URL của OpenAI API")
async def set_url_command(interaction: discord.Interaction, url: str):
    """Set OpenAI Base URL - Chỉ Owner, chỉ ở kênh config."""
    if interaction.user.id != OWNER_ID:
        await interaction.response.send_message("❌ Chỉ Owner!", ephemeral=True)
        return
    if interaction.channel_id != CHANNEL_CONFIG:
        await interaction.response.send_message("❌ Chỉ dùng trong kênh config!", ephemeral=True)
        return

    config = load_ai_config()
    config["OPENAI_BASE_URL"] = url
    save_ai_config(config)
    await interaction.response.send_message(f"✅ Đã set Base URL: `{url}`", ephemeral=True)


@bot.tree.command(name="set_key", description="[Owner] Set OpenAI API Key")
@app_commands.describe(key="API Key")
async def set_key_command(interaction: discord.Interaction, key: str):
    """Set OpenAI API Key - Chỉ Owner, chỉ ở kênh config."""
    if interaction.user.id != OWNER_ID:
        await interaction.response.send_message("❌ Chỉ Owner!", ephemeral=True)
        return
    if interaction.channel_id != CHANNEL_CONFIG:
        await interaction.response.send_message("❌ Chỉ dùng trong kênh config!", ephemeral=True)
        return

    config = load_ai_config()
    config["OPENAI_API_KEY"] = key
    save_ai_config(config)
    await interaction.response.send_message(f"✅ Đã set API Key: `{key[:8]}...`", ephemeral=True)


@bot.tree.command(name="set_model", description="[Owner] Set OpenAI Model")
@app_commands.describe(model="Tên model (vd: gpt-4o)")
async def set_model_command(interaction: discord.Interaction, model: str):
    """Set OpenAI Model - Chỉ Owner, chỉ ở kênh config."""
    if interaction.user.id != OWNER_ID:
        await interaction.response.send_message("❌ Chỉ Owner!", ephemeral=True)
        return
    if interaction.channel_id != CHANNEL_CONFIG:
        await interaction.response.send_message("❌ Chỉ dùng trong kênh config!", ephemeral=True)
        return

    config = load_ai_config()
    config["OPENAI_MODEL"] = model
    save_ai_config(config)
    await interaction.response.send_message(f"✅ Đã set Model: `{model}`", ephemeral=True)


# ==================== BOT EVENTS ====================

@bot.event
async def on_ready():
    """Bot khởi động."""
    print(f"✅ Bot đã đăng nhập: {bot.user}")
    print(f"📊 Servers: {len(bot.guilds)}")

    try:
        synced = await bot.tree.sync()
        print(f"✅ Đã sync {len(synced)} slash commands")
    except Exception as e:
        print(f"❌ Lỗi sync commands: {e}")

    try:
        if bot.guilds:
            guild = bot.guilds[0]
            channel = guild.get_channel(CHANNEL_START_TUNING)

            if channel:
                async for message in channel.history(limit=50):
                    if message.author == bot.user:
                        await message.delete()

                embed = discord.Embed(
                    title="🎛️ PIDtoolbox Tuning Service",
                    description=(
                        "Chào mừng đến với dịch vụ tune PID tự động!\n\n"
                        "**Cách sử dụng:**\n"
                        "1️⃣ Bấm nút **Start Tuning** bên dưới\n"
                        "2️⃣ Bot sẽ tạo kênh riêng cho bạn\n"
                        "3️⃣ Upload file `.bbl` và dùng `/tune` hoặc `/tuneai`\n"
                        "4️⃣ Chờ bot xử lý tự động\n"
                        "5️⃣ Nhận kết quả và dùng `/end` để đóng kênh\n\n"
                        "**Lưu ý:** Mỗi user chỉ có 1 kênh tune tại một thời điểm."
                    ),
                    color=discord.Color.blue(),
                )
                embed.set_footer(text="Powered by AI Vision + RPA")
                await channel.send(embed=embed, view=StartTuningButton())
                print(f"✅ Đã setup nút Start Tuning tại #{channel.name}")
    except Exception as e:
        print(f"❌ Lỗi setup nút: {e}")

    print("🚀 Bot sẵn sàng!")


@bot.event
async def on_message(message):
    """Xử lý tin nhắn (giữ để tương thích)."""
    if message.author == bot.user:
        return
    await bot.process_commands(message)


# ==================== MAIN ====================

if __name__ == "__main__":
    print("🚀 Đang khởi động Discord Bot v4.1.0...")
    print(f"📁 LOG_DIR: {LOG_DIR}")
    print(f"📂 ASSETS_DIR: {ASSETS_DIR}")
    print(f"⚙️  CONFIG_FILE: {CONFIG_FILE}")

    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        print(f"❌ Lỗi khởi động bot: {e}")
