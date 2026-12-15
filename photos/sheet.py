#!/usr/bin/env python3
"""Contact sheet of photo candidates in cand/. Usage: python3 photos/sheet.py [prefix ...]  -> sheet.jpg"""
import glob,os,sys
from PIL import Image,ImageDraw,ImageFont
files=sorted(glob.glob('cand/*.webp'))
if len(sys.argv)>1: files=[f for f in files if any(os.path.basename(f).startswith(p) for p in sys.argv[1:])]
W,H,cols=320,230,4
font=ImageFont.load_default(size=15)
rows=(len(files)+cols-1)//cols
sh=Image.new('RGB',(cols*W,rows*H),'white'); d=ImageDraw.Draw(sh)
for j,f in enumerate(files):
    im=Image.open(f).convert('RGB'); im.thumbnail((W-6,H-26)); x=(j%cols)*W+3; y=(j//cols)*H+2
    sh.paste(im,(x,y)); d.text((x,y+H-22),os.path.basename(f)[:-5],fill='black',font=font)
sh.save('sheet.jpg',quality=80); print(len(files), sh.size)
