#!/usr/bin/env python3
"""Test normalize username logic"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

def normalize_display_name(display_name, user_id):
    """Normalize display name for Discord channel"""
    raw_name = display_name or "user"
    user_name_normalized = "".join(
        c if c.isalnum() or c in " -_" else ""
        for c in raw_name
    ).lower().replace(" ", "-").strip("-")

    # Fallback nếu tên rỗng sau khi normalize
    if not user_name_normalized:
        user_name_normalized = f"user-{user_id}"

    return user_name_normalized

# Test cases
test_cases = [
    ("User Name", 123456),
    ("User-Name", 123456),
    ("User_Name", 123456),
    ("User  Name", 123456),  # Double space
    ("User@Name!", 123456),  # Special chars
    ("用户名", 123456),  # Non-ASCII
    ("", 123456),  # Empty
    ("   ", 123456),  # Spaces only
    ("---", 123456),  # Dashes only
    ("User@#$%Name", 123456),  # Multiple special chars
    ("John Doe 123", 999999),
]

print("="*60)
print("TEST NORMALIZE DISPLAY NAME")
print("="*60)

for display_name, user_id in test_cases:
    normalized = normalize_display_name(display_name, user_id)

    # Check valid Discord channel name
    valid_chars = all(c.isalnum() or c in "-_" for c in normalized)
    not_empty = len(normalized) > 0
    not_too_long = len(normalized) <= 100

    status = "OK" if (valid_chars and not_empty and not_too_long) else "FAIL"

    print(f"[{status}] \"{display_name}\" (ID:{user_id})")
    print(f"     -> \"{normalized}\"")

    if not valid_chars:
        print(f"     ERROR: Invalid chars detected")
    if not not_empty:
        print(f"     ERROR: Empty name")
    if not not_too_long:
        print(f"     ERROR: Name too long ({len(normalized)} > 100)")

print("="*60)
print("DONE")
