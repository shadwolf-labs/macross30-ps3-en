"""Contact sheet of screenshots: python -X utf8 tools/sheet.py OUT.png A.png B.png ... (2 columns, 640x360 each)"""
import sys
from PIL import Image
fs = sys.argv[2:]; W = Image.new("RGB", (1280, 360 * ((len(fs) + 1) // 2)))
for i, f in enumerate(fs): W.paste(Image.open(f).convert("RGB").resize((640, 360)), ((i % 2) * 640, (i // 2) * 360))
W.save(sys.argv[1])
