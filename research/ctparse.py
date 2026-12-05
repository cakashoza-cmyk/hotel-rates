import re,json,sys
def parse(s):
    m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',s,re.S)
    if not m: return None,[]
    d=json.loads(m.group(1)); out=[]; dates=None
    def walk(o):
        nonlocal dates
        if isinstance(o,dict):
            if o.get('type')=='HOTEL_CARD' and isinstance(o.get('data'),dict) and 'priceInfo' in o['data']:
                dd=o['data']; pi=dd['priceInfo'].get('data',{})
                url=o.get('action',{}).get('payload',{}).get('url','')
                out.append(dict(name=dd.get('name'),star=dd.get('starRating'),ptype=dd.get('propertyType'),city=dd.get('city'),price=pi.get('price'),slashed=pi.get('slashedPrice'),tax=pi.get('taxText'),url=url))
                return
            for v in o.values(): walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(d); return d,out
if __name__=='__main__':
    d,o=parse(open(sys.argv[1],encoding='utf8').read())
    print(len(o))
    for h in o: print(h['star'],h['ptype'],h['price'],h['slashed'],h['name'][:40],h['url'][-90:])
