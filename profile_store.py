import json
from pathlib import Path

PROFILES_DIR = Path("profiles")
PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def _profile_path(user_id: int) -> Path:
    return PROFILES_DIR / f"{user_id}.json"


def _pid_image_path(user_id: int) -> Path:
    return PROFILES_DIR / f"{user_id}_pid.png"


def load_quad_profile(user_id: int) -> dict | None:
    """Đọc thông số quad & PID đã lưu của user."""
    path = _profile_path(user_id)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_quad_profile(
    user_id: int,
    quad_size: str = "",
    prop: str = "",
    battery: str = "",
    motor: str = "",
    pid_text: str = "",
    pid_image_bytes: bytes | None = None,
) -> dict:
    """Lưu hoặc cập nhật thông số quad & bảng PID của user."""
    existing = load_quad_profile(user_id) or {}

    profile = {
        "quad_size": quad_size.strip() if quad_size else existing.get("quad_size", ""),
        "prop": prop.strip() if prop else existing.get("prop", ""),
        "battery": battery.strip() if battery else existing.get("battery", ""),
        "motor": motor.strip() if motor else existing.get("motor", ""),
        "pid_text": pid_text.strip() if pid_text else existing.get("pid_text", ""),
        "has_pid_image": existing.get("has_pid_image", False),
    }

    if pid_image_bytes is not None:
        img_path = _pid_image_path(user_id)
        img_path.write_bytes(pid_image_bytes)
        profile["has_pid_image"] = True

    with open(_profile_path(user_id), "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)

    return profile


def get_pid_image_bytes(user_id: int) -> bytes | None:
    """Lấy ảnh chụp bảng PID/Sliders đã lưu của user (nếu có)."""
    img_path = _pid_image_path(user_id)
    if img_path.exists():
        return img_path.read_bytes()
    return None


def format_quad_profile_text(profile: dict | None) -> str:
    """Định dạng thông số quad thành chuỗi rõ ràng để gửi cho AI hoặc hiển thị Discord."""
    if not profile:
        return ""
    lines = []
    if profile.get("quad_size"):
        lines.append(f"- Kích thước Quad: {profile['quad_size']}")
    if profile.get("prop"):
        lines.append(f"- Cánh quạt (Prop): {profile['prop']}")
    if profile.get("battery"):
        lines.append(f"- Pin (Battery): {profile['battery']}")
    if profile.get("motor"):
        lines.append(f"- Motor: {profile['motor']}")
    if profile.get("pid_text"):
        lines.append(f"- Thông số PID / Sliders hiện tại:\n{profile['pid_text']}")
    return "\n".join(lines)
