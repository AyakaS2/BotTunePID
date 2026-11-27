#!/usr/bin/env python3
"""
SUA TAT CA TEN FILE TEMPLATE CHO KHOP CHINH XAC
"""

# Mapping: Ten sai -> Ten dung
REPLACEMENTS = {
    # Workflow images
    '"open_file.png"': '"OpenFile.png"',
    '"select_all.png"': '"SelectAll.png"',
    '"ok.png"': '"Ok.png"',
    '"step_resp_tool.png"': '"StepRespTool.png"',
    '"y_corr_d.png"': '"Y corr d.png"',
    '"y_corr_e.png"': '"Y corr e.png"',
    '"cancel.png"': '"Cancel.png"',
    '"run.png"': '"Run.png"',

    # Error messages
    'open_file.png.': 'OpenFile.png.',
    'select_all.png -': 'SelectAll.png -',
    'ok.png sau': 'Ok.png sau',
    'step_resp_tool.png!': 'StepRespTool.png!',
    'y_corr_d.png -': 'Y corr d.png -',

    # Comments
    'open_file.png': 'OpenFile.png',
    'select_all.png': 'SelectAll.png',
    'step_resp_tool.png': 'StepRespTool.png',
    'y_corr_d.png': 'Y corr d.png',
}

with open('bot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Apply all replacements
changes_made = 0
for old, new in REPLACEMENTS.items():
    count = content.count(old)
    if count > 0:
        content = content.replace(old, new)
        changes_made += count
        print(f'Replace {old:30s} -> {new:30s} ({count}x)')

# Save
with open('bot.py', 'w', encoding='utf-8') as f:
    f.write(content)

print(f'\nTotal: {changes_made} replacements')
print('DONE!')
