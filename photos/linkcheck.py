#!/usr/bin/env python3
"""Check every external link in site/*.html. Usage: python3 linkcheck.py site/guide.html [site/index.html ...] > linkcheck.json
Records HTTP status per URL (HEAD then GET, browser UA). Codes 403/429/999 = bot wall, NOT necessarily dead: confirm via Firecrawl scrape or leave as is.
Real failures (404/410, DNS, timeout) get replaced by a Google Maps search link or a corrected URL."""
import re,sys,json,subprocess,concurrent.futures as cf
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
urls=set()
for f in sys.argv[1:]:
    urls|=set(re.findall(r'href="(https?://[^"]+)"',open(f).read()))
def chk(u):
    r=subprocess.run(['curl','-sL','-o','/dev/null','-m','25','-A',UA,'-w','%{http_code}',u],capture_output=True,text=True)
    return u,r.stdout.strip() or 'ERR'
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(chk,sorted(urls)))
print(json.dumps(res,indent=1))
bad=[u for u,c in res.items() if c[0] in '45' and c not in ('403','429','999')]
sys.stderr.write(f'{len(res)} links; hard failures: {len(bad)}\n'+'\n'.join(bad)+'\n')
