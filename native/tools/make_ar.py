from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
native=Path(__file__).resolve().parents[1]
paths=(native/"fonts"/"NotoNaskhArabic-Regular.ttf",native.parent/"fonts"/"NotoNaskhArabic-Regular.ttf",Path("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"))
font=ImageFont.truetype(str(next(p for p in paths if p.is_file())),16)
p=Path(__file__).resolve().parents[1]/"source"/"arabic_ui.h"
texts=["التالي","السابق","الكتب","الأبواب","حفظ","العلامة","القائمة","حصن المسلم","السجلات","المواضيع","الصحيحان","وقف لله تعالى"]
with p.open("w") as f:
 f.write("#pragma once\n#include <stdint.h>\ntypedef struct {uint32_t off;uint8_t w,h;} ArabicGlyph;\n")
 offsets=[];data=[]
 for text in texts:
  x0,y0,x1,y1=font.getbbox(text,direction="rtl",language="ar");w=x1-x0;h=y1-y0
  im=Image.new("L",(w,h));ImageDraw.Draw(im).text((-x0,-y0),text,255,font=font,direction="rtl",language="ar")
  offsets.append((len(data),w,h));data.extend((x+8)//17 for x in im.getdata())
 f.write("static const ArabicGlyph arabic_glyph[%d]={\n"%len(offsets)+",\n".join("{%d,%d,%d}"%o for o in offsets)+"\n};\n")
 f.write("static const uint8_t arabic_pix[]={\n")
 for i in range(0,len(data),80):f.write(",".join(map(str,data[i:i+80]))+",\n")
 f.write("};\n")
