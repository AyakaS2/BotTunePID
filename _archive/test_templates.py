#!/usr/bin/env python3
"""
TEST SCRIPT - Kiem tra template files
"""
from pathlib import Path

ASSETS_DIR = Path("assets")

# Template files duoc goi trong workflow
REQUIRED_TEMPLATES = {
    "OpenFile.png": "Buoc 1 - Mo file",
    "SelectAll.png": "Buoc 3 - Select all (optional)",
    "Ok.png": "Buoc 3 - Confirm select all",
    "StepRespTool.png": "Buoc 4 - Mo Step Response Tool",
    "Y corr d.png": "Buoc 6 - Select Y corr d (optional)",
}

print("="*60)
print("TEMPLATE FILES VERIFICATION")
print("="*60)

all_ok = True

for template, description in REQUIRED_TEMPLATES.items():
    path = ASSETS_DIR / template
    exists = path.exists()
    status = "OK" if exists else "MISSING"
    emoji = "✓" if exists else "✗"

    print(f"{emoji} {template:20s} - {description:30s} [{status}]")

    if not exists:
        all_ok = False

print("="*60)

if all_ok:
    print("PASS: Tat ca template files da san sang!")
else:
    print("FAIL: Co template files bi thieu!")

# Extra files
print("\nExtra files trong assets/:")
all_files = sorted(ASSETS_DIR.glob("*.png"))
for f in all_files:
    if f.name not in REQUIRED_TEMPLATES:
        print(f"  - {f.name}")
