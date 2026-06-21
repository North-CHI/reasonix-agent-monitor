#!/usr/bin/env python3
"""生成蓝色线条风格的应用图标"""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

def create_icon(size=256, output_path="icon.ico"):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    center = size // 2
    r = size // 3
    line_w = max(3, size // 30)
    blue = (30, 120, 220, 255)
    
    # 淡蓝色填充
    draw.ellipse(
        [center - r, center - r, center + r, center + r],
        fill=(30, 120, 220, 20),
        outline=blue,
        width=line_w
    )
    
    # 蓝色 "R" 文字
    try:
        font = ImageFont.truetype("arialbd.ttf", size // 3)
    except:
        try:
            font = ImageFont.truetype("arial.ttf", size // 3)
        except:
            font = ImageFont.load_default()
    
    text = "R"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((center - tw // 2, center - th // 2 - 3), text,
              fill=blue, font=font)
    
    # 保存
    img.save(output_path, format='ICO', sizes=[(256, 256)])
    png_path = output_path.replace('.ico', '.png')
    img.save(png_path, format='PNG')
    print(f"Blue icon saved: {output_path}")

if __name__ == "__main__":
    create_icon(256, "icon.ico")
