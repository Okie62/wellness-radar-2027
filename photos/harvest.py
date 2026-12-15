#!/usr/bin/env python3
"""Harvest photo candidates for each listing: venue og:image (tag og) and Wikimedia Commons (tags c0..).
Saves 800px-wide WebP <=150KB into cand/<id>.<tag>.webp plus cand/meta.json with credits. Adapted from trip-guide-kit/photos/fetch.py."""
import json,re,os,sys,io,subprocess,urllib.parse,urllib.request,html,concurrent.futures as cf
from PIL import Image
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
os.makedirs('cand',exist_ok=True)
def curl(u,t=25):
    r=subprocess.run(['curl','-sL','-m',str(t),'-A',UA,'-H','Accept-Language: en','-w','\n%{http_code}|%{url_effective}',u],capture_output=True)
    b=r.stdout; i=b.rfind(b'\n'); body,meta=b[:i],b[i+1:].decode()
    code,eff=meta.split('|',1); return int(code or 0),eff,body
def og(u):
    code,eff,body=curl(u)
    if code!=200: return code,None,eff
    s=body.decode('utf8','ignore')
    for pat in (r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)',r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image'):
        m=re.search(pat,s,re.I)
        if m: return code,urllib.parse.urljoin(eff,html.unescape(m.group(1))),eff
    return code,None,eff
def save(img_bytes,key,tag):
    im=Image.open(io.BytesIO(img_bytes)); im=im.convert('RGB')
    if im.width<500: return None
    if im.width>800: im=im.resize((800,round(im.height*800/im.width)),Image.LANCZOS)
    for q in (82,74,66,58,50,42):
        b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6)
        if b.tell()<=150*1024: break
    p=f'cand/{key}.{tag}.webp'; open(p,'wb').write(b.getvalue()); return [p,list(im.size),b.tell()]
def getimg(u):
    code,eff,body=curl(u,t=40)
    return body if code==200 and len(body)>3000 else None
def commons(q,limit=10):
    api='https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=20&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1000&gsrsearch='+urllib.parse.quote(q)
    j=json.load(urllib.request.urlopen(urllib.request.Request(api,headers={'User-Agent':'wellness-radar-site/1.0 (private family site)'}),timeout=30))
    c=[]
    for p in sorted(j.get('query',{}).get('pages',{}).values(),key=lambda p:p['index']):
        ii=p['imageinfo'][0]; t=p['title'].lower()
        if ii['mime'] not in ('image/jpeg','image/png') or ii['width']<900: continue
        if any(x in t for x in ('map','logo','flag','coat','poster','diagram','.svg','.pdf')): continue
        e=ii['extmetadata']; au=re.sub('<[^>]+>','',e.get('Artist',{}).get('value','')).strip(); lic=e.get('LicenseShortName',{}).get('value','')
        desc=re.sub('<[^>]+>','',e.get('ImageDescription',{}).get('value','')).strip()[:160]
        c.append(dict(title=p['title'],thumb=ii['thumburl'],page=ii['descriptionurl'],author=au[:80],license=lic,desc=desc))
    return c[:limit]
Q=json.load(open('photos/queries.json'))
items=json.load(open('data.json'))['items']
meta=json.load(open('cand/meta.json')) if os.path.exists('cand/meta.json') else {}
def run(it):
    k=it['id']; res=meta.get(k,{})
    try:
        code,img,eff=og(it['url']); res['code']=code; res['og']=img; res['page']=eff
        if img:
            b=getimg(img)
            if b: res['og_saved']=save(b,k,'og')
    except Exception as e: res['og_err']=str(e)[:100]
    if Q.get(k):
        try:
            cs=commons(Q[k]); res['commons']=cs
            for i,c in enumerate(cs[:6]):
                b=getimg(c['thumb'])
                if b: save(b,k,f'c{i}')
        except Exception as e: res['c_err']=str(e)[:100]
    return k,res
only=set(sys.argv[1:])
with cf.ThreadPoolExecutor(6) as ex:
    for k,res in ex.map(run,[i for i in items if not only or i['id'] in only]): meta[k]=res
json.dump(meta,open('cand/meta.json','w'),indent=1)
for k,r in meta.items(): print(k, r.get('code'), r.get('og'), r.get('og_saved'), len(r.get('commons',[])), r.get('og_err',''), r.get('c_err',''))
