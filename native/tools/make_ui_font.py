"""Build a small original UI atlas from DejaVu Sans (ASCII only)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
out=Path(__file__).resolve().parents[1]/"source"/"ui_font.h"
with out.open("w") as f:
    f.write("// Generated from DejaVu Sans; see licenses/DejaVu-font.txt\n#pragma once\n#include <stdint.h>\n")
    for tag,size,bold in [("small",10,False),("body",12,False),("strong",12,True),("headline",17,True)]:
        name="DejaVuSans"+("-Bold" if bold else "")+".ttf"
        native=Path(__file__).resolve().parents[1]
        paths=(native/"fonts"/name,native.parent/"fonts"/name,Path("/usr/share/fonts/truetype/dejavu")/name)
        font=ImageFont.truetype(str(next(p for p in paths if p.is_file())),size)
        a,d=font.getmetrics()
        height=a+d
        maxw=max(int(font.getlength(chr(c))+0.5)+1 for c in range(32,127))
        widths=[max(1,int(font.getlength(chr(c))+0.5)) for c in range(32,127)]
        f.write(f"static const uint8_t {tag}_width[95] = {{"+",".join(map(str,widths))+"};\n")
        f.write(f"#define {tag.upper()}_HEIGHT {height}\n#define {tag.upper()}_MAXW {maxw}\n")
        f.write(f"static const uint8_t {tag}_pix[95*{maxw}*{height}]={{\n")
        for c in range(32,127):
            im=Image.new("L",(maxw,height))
            ImageDraw.Draw(im).text((0,a),chr(c),font=font,fill=255,anchor="ls")
            f.write(",".join(str((v+8)//17) for v in im.getdata())+",\n")
        f.write("};\n")
