#!/usr/bin/env python3
"""Download hand-listed extra candidates (venue page images) -> cand/<id>.<tag>.webp. Usage: python3 photos/extra.py extras.json"""
import json,sys,subprocess,io,os
from PIL import Image
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def save(b,key,tag):
    im=Image.open(io.BytesIO(b)).convert('RGB')
    if im.width>800: im=im.resize((800,round(im.height*800/im.width)),Image.LANCZOS)
    for q in (82,74,66,58,50,42):
        o=io.BytesIO(); im.save(o,'WEBP',quality=q,method=6)
        if o.tell()<=150*1024: break
    p=f'cand/{key}.{tag}.webp'; open(p,'wb').write(o.getvalue()); return p,im.size,o.tell()
for e in json.load(open(sys.argv[1])):
    b=subprocess.run(['curl','-sL','-m','40','-A',UA,e['url']],capture_output=True).stdout
    try: print(e['id'],e['tag'],save(b,e['id'],e['tag']))
    except Exception as x: print(e['id'],e['tag'],'FAIL',len(b),str(x)[:60])
