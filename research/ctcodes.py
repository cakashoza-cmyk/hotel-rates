import subprocess,json,re
from cities import CITIES
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
res={}
for c in CITIES:
    f=f'ctseo/{c[0]}.html'
    subprocess.run(['curl','-s','-L','-A',UA,'--max-time','25','-o',f,f'https://www.cleartrip.com/hotels/hotels-in-{c[5]}'])
    s=open(f,encoding='utf8').read()
    m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',s,re.S)
    t=m.group(1) if m else ''
    g=re.search(r'"h_search_destination_code":"(\d+)","h_search_destination_category":"(\w+)","h_search_destination_city":"([^"]*)","h_search_destination_state":"([^"]*)"',t)
    res[c[0]]=g.groups() if g else None
    print(c[0],res[c[0]])
json.dump(res,open('ctcodes.json','w'),indent=1)
