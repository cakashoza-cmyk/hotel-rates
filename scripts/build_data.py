"""Builds docs/data/*.json from raw platform captures + manually transcribed report figures.
No numbers are estimated: anything unsupported stays null ("Unknown")."""
import json,glob,os,re,statistics as st,subprocess,sys,collections
sys.path.insert(0,os.path.dirname(__file__))
from cities import CITIES
R='research'
CAT=['budget','midscale','upscale','luxury']
MINN=5  # minimum hotels for a median to be shown
def cat_of_star(s):
    if s is None: return None
    s=int(s)
    return 'budget' if s in (1,2) else {3:'midscale',4:'upscale',5:'luxury'}.get(s)
def q(vals,p):
    v=sorted(vals); k=(len(v)-1)*p; f=int(k); c=min(f+1,len(v)-1); return v[f]+(v[c]-v[f])*(k-f)
def stats(per_date):
    """per_date: {date:{hotel_key:price}} -> stats using per-hotel median over dates"""
    hotels=collections.defaultdict(list)
    for d,h in per_date.items():
        for k,p in h.items(): hotels[k].append(p)
    pooled=[st.median(v) for v in hotels.values()]
    n=len(pooled)
    out={'n':n,'dates':sorted(per_date)}
    if n<MINN: return dict(out,median=None,q1=None,q3=None,note='Insufficient sample (<%d hotels)'%MINN)
    out.update(median=round(st.median(pooled)),q1=round(q(pooled,.25)),q3=round(q(pooled,.75)))
    for lab,pred in (('weekday',lambda d:True),):
        pass
    return out
def daytype(d):
    import datetime; return 'weekend' if datetime.date.fromisoformat(d).weekday() in (4,5) else 'weekday'
# ---------- Cleartrip
ct=collections.defaultdict(lambda: collections.defaultdict(dict)) # city->cat->date->{key:price}
ctmeta=collections.defaultdict(dict)
for f in glob.glob(f'{R}/raw/cleartrip/*.json'):
    d=json.load(open(f)); cid=d['city_id']; date=d['checkin']
    cards=d['cards'][:160]  # first 10 result pages for every city/date, for consistency
    seen=set(); n=0
    for c in cards:
        if c.get('ptype') not in (None,'Hotel'): continue   # hotels only (excludes homestays/apartments where labelled)
        cat=cat_of_star(c.get('star')); p=c.get('price')
        if not cat or not p: continue
        key=c.get('id') or c['name']
        if key in seen: continue
        seen.add(key)
        ct[cid][cat].setdefault(date,{})[key]=p+(c.get('ct_coupon') or 0)  # pre-coupon, pre-tax nightly rate
        n+=1
    ctmeta[cid][date]=dict(cards=len(cards),used=n)
# ---------- Booking
bk=collections.defaultdict(lambda: collections.defaultdict(dict)); bkblocked=collections.defaultdict(list)
def num(s):
    m=re.findall(r'[\d,]+',s or ''); return int(m[-1].replace(',','')) if m else None
for f in glob.glob(f'{R}/raw/booking/*.json'):
    d=json.load(open(f)); cid=d['city_id']; k=d['category']; date=d['checkin']
    if d.get('blocked'): bkblocked[cid].append(k); continue
    city=[c for c in CITIES if c[0]==cid][0]
    h1=(d.get('h1') or '').lower()
    keyname=city[1].split(' (')[0].lower().split()[0]
    alias={'delhi':'delhi','gurugram':'gurgaon','bengaluru':'bangalore','mysuru':'mysore','thiruvananthapuram':'trivandrum'}.get(cid,keyname)
    if alias not in h1 and keyname not in h1: continue  # destination mismatch -> discard
    if cid=='dwarka': continue  # Booking 'Dwarka' resolves to Dwarka, Delhi -> excluded (wrong destination)
    mN=re.search(r'([\d,]+)\s+propert',d.get('h1') or '')
    cards_in=d['cards'][:int(mN.group(1).replace(',',''))] if mN else d['cards']  # beyond N are 'nearby' extras, not the searched city
    allowed={'budget':(1,2),'midscale':(3,),'upscale':(4,),'luxury':(5,)}[k]
    for c in cards_in:
        lab=c.get('starsLabel') or ''
        if 'stars' not in lab or 'accommodation quality' in lab or c.get('squares'): continue
        s=c.get('stars')
        if s not in allowed: continue
        p=num(c.get('price'))
        if not p: continue
        bk[cid][k].setdefault(date,{})[c['name']]=p
# ---------- MakeMyTrip (optional, supplied by user browser sampling)
mmt={}
mp=f'{R}/raw/mmt/mmt_sample.json'
if os.path.exists(mp):
    try:
        raw=json.load(open(mp)); recs=raw if isinstance(raw,list) else raw.get('samples',raw.get('records',[]))
        byname={c[0]:c[0] for c in CITIES}; byname.update({c[1].lower():c[0] for c in CITIES})
        agg=collections.defaultdict(lambda: collections.defaultdict(dict))
        for r in recs:
            cid=byname.get(str(r.get('city','')).lower()); cat=cat_of_star(r.get('star'))
            if not cid or not cat: continue
            for i,p in enumerate(r.get('prices',[])):
                if isinstance(p,(int,float)) and p>0: agg[cid][cat].setdefault(str(r.get('date')),{})[f'{i}'+str(r.get('date'))]=p
        mmt={cid:{cat:stats(d) for cat,d in cats.items()} for cid,cats in agg.items()}
    except Exception as e: print('mmt parse fail',e)
# ---------- Layer 1: Hotelivate parse
def parse_city_tables():
    out={}
    def rows(pg):
        t=subprocess.run(['pdftotext','-layout','-f',str(pg),'-l',str(pg),f'{R}/reports/TO-2026.pdf','-'],capture_output=True,text=True).stdout
        res=[]
        for ln in t.splitlines():
            m=re.match(r'^\s*([A-Za-z][A-Za-z ]+?[a-d]?)\s+((?:[\d,\.]+%?\s+)+[-\d\.]+%\s+[-\d\.]+%)\s*$',ln)
            if m: res.append((m.group(1).strip(),m.group(2).split()))
        return res
    names={'Agra':'agra','Ahmedabad':'ahmedabad','Amritsar':'amritsar','Bengaluru':'bengaluru','Chandigarha':'chandigarh','Chennai':'chennai','Dehradun':'dehradun','Goa':'goa','Gurugram':'gurugram','Hyderabad':'hyderabad','Jaipur':'jaipur','Kochi':'kochi','Kolkata':'kolkata','Lucknow':'lucknow','Mumbaib':'mumbai','Navi Mumbai':'navi-mumbai','New Delhic':'delhi','NOIDAd':'noida','Pune':'pune','Udaipur':'udaipur'}
    for key,pg in (('occ',23),('adr',24),('revpar',24)):
        pass
    p23=rows(23); p24=rows(24)
    # page 23 first block = occupancy (Fig 31); page 24 has ADR block then RevPAR block (Fig 32,33)
    def split_blocks(rs):
        blocks=[];cur=[];seen=set()
        for n,v in rs:
            if n in seen: blocks.append(cur);cur=[];seen=set()
            seen.add(n);cur.append((n,v))
        if cur: blocks.append(cur)
        return blocks
    occ=split_blocks(p23)[0]; b24=split_blocks(p24); adr,rev=b24[0],b24[1]
    def val(v,i): 
        x=v[i].replace(',','').replace('%',''); return float(x)
    for tag,blk in (('occ',occ),('adr',adr),('revpar',rev)):
        for n,v in blk:
            cid=names.get(n)
            if not cid: continue
            e=out.setdefault(cid,{})
            e[tag]=val(v,-3); e[tag+'_prev']=val(v,-4)
    return out
l1city=parse_city_tables()
for k,v in l1city.items():
    for kk in list(v):
        if kk.startswith('occ'): v[kk]=round(v[kk],1)
        else: v[kk]=int(v[kk])
    v['source']='Hotelivate-Savills, 2026 Indian Hospitality Trends & Opportunities, FY2025/26; Fig 31 (occupancy) p.23, Fig 32 (ADR) & Fig 33 (RevPAR) p.24'
# RevPAR-only markets (Fig 36 p.26, Fig 37 p.27) FY2025/26
revonly={'new-delhi':None}
top={'ranthambore':9649,'rishikesh':9583,'varanasi':8857,'puri':6542,'jodhpur':6505,'lonavala':6485}
bottom={'katra':1718,'kevadia':1954,'jamshedpur':2392,'jalandhar':2533,'rajkot':2758,'manali':2891,'jammu':2899,'vadodara':2945,'dwarka':3021,'gangtok':3126,'haridwar':3133,'srinagar':3323,'amritsar':3327,'vijayawada':3385,'gandhinagar':3385}
fig={}
for k,v in {**top}.items(): fig[k]=(v,'Fig 36 (top-15 markets by RevPAR) p.26')
for k,v in bottom.items(): fig[k]=(v,'Fig 37 (bottom-15 markets by RevPAR) p.27')
for cid,(rv,src) in fig.items():
    if cid in ('kevadia','vadodara','dwarka','rajkot','gandhinagar','varanasi','rishikesh','puri','jodhpur','manali'):
        e=l1city.setdefault(cid,{}); e.setdefault('revpar',rv); e.setdefault('source','Hotelivate-Savills 2026 T&O, FY2025/26; '+src); e['partial']=True
l1city.setdefault('surat',{}).update(revpar_prev=3175,partial=True,source='Hotelivate-Savills 2026 T&O, FY2024/25 RevPAR only (Surat is in the bottom-15 list for 2024/25, Fig 37 p.27; not listed for 2025/26)')
l1national={
 'source':'Hotelivate-Savills 2026 T&O, FY2025/26, Fig 13 (occupancy), Fig 14 (ADR) p.13; branded/chain hotels, all-India (not city-specific)',
 'budget':{'label':'Two-star','adr':3801,'occ':64.9},
 'midscale':{'label':'Three-star','adr':4870,'occ':66.7},
 'upscale':{'label':'Four-star','adr':6772,'occ':67.3},
 'luxury':{'label':'Five-star (₹10,058) / Five-star Deluxe (₹18,334)','adr':10058,'occ':69.0,'adr_deluxe':18334,'occ_deluxe':70.7},
 'overall':{'adr':8962,'occ':68.1}}
l1tier={'source':'Hotelivate-Savills 2026 T&O, FY2025/26, Fig 20 p.15','tier1':{'adr':10646,'occ':75.0,'revpar':7981,'cities':'Bengaluru, Chennai, Goa, Gurugram, Hyderabad, Kolkata, Mumbai, New Delhi'},'tier2':{'adr':7484,'occ':68.2,'revpar':5103,'note':'32 cities'},'tier3':{'adr':7236,'occ':57.0,'revpar':4123,'note':'305 markets'}}
# ---------- Layer 2 (transcribed; each with doc/period/page)
L2=[
 {'company':'Lemon Tree Hotels','doc':'Investor Presentation Q4 & FY26 (28 May 2026), slide 17 (PDF p.18)','period':'Q4 FY26 (Jan–Mar 2026)','scope':'Brand, owned hotels','rows':[
  {'label':'Aurika (upper upscale)','cat':'luxury','arr':11097,'occ':81},{'label':'Lemon Tree Premier (upscale)','cat':'upscale','arr':8529,'occ':85},{'label':'Lemon Tree Hotels (midscale/upper-mid)','cat':'midscale','arr':6924,'occ':80},{'label':'Red Fox (economy/midscale)','cat':'budget','arr':4706,'occ':76},{'label':'Keys (economy)','cat':'budget','arr':4557,'occ':64}]},
 {'company':'Lemon Tree Hotels','doc':'Investor Presentation Q4 & FY26, slide 17 (PDF p.18)','period':'Q4 FY26 (Jan–Mar 2026)','scope':'Region, all brands blended','rows':[
  {'label':'Delhi','city':['delhi'],'arr':8916,'occ':89},{'label':'Gurugram','city':['gurugram'],'arr':6510,'occ':76},{'label':'Hyderabad','city':['hyderabad'],'arr':8420,'occ':80},{'label':'Bengaluru','city':['bengaluru'],'arr':6202,'occ':68},{'label':'Mumbai','city':['mumbai'],'arr':9865,'occ':83},{'label':'Pune','city':['pune'],'arr':6103,'occ':83},{'label':'Rest of India (all other cities)','arr':6146,'occ':76}]},
 {'company':'SAMHI Hotels','doc':'Investor Presentation Q4 FY26 (21 May 2026), slide "Segment Performance", p.25 (PDF p.26)','period':'FY26 (same-store)','scope':'Segment, national portfolio','rows':[
  {'label':'Upper upscale & upscale (5 hotels)','cat':'upscale','arr':11625,'occ':74},{'label':'Upper mid-scale (14 hotels)','cat':'midscale','arr':7179,'occ':74},{'label':'Mid-scale (12 hotels)','cat':'budget','arr':4035,'occ':75}]},
 {'company':'Juniper Hotels','doc':'Analyst & Investor Day presentation (17 Aug 2026), slides 13–14 (PDF p.14–15)','period':'FY26','scope':'Single hotel (luxury)','rows':[
  {'label':'Grand Hyatt Mumbai','city':['mumbai'],'cat':'luxury','arr':13800,'occ':72},{'label':'Andaz Delhi','city':['delhi'],'cat':'luxury','arr':14600,'occ':78}]},
 {'company':'Juniper Hotels','doc':'Analyst & Investor Day presentation, slide 41 (PDF p.42)','period':'Latest quarter shown on slide (occupancy only)','scope':'Single hotel (luxury)','rows':[
  {'label':'Hyatt Regency Ahmedabad (occupancy vs comp set 71%)','city':['ahmedabad'],'cat':'luxury','arr':None,'occ':78}]},
 {'company':'Juniper Hotels','doc':'Q4 FY26 press release (21 May 2026)','period':'FY26','scope':'Portfolio (Mumbai, Delhi, Ahmedabad, Lucknow, Raipur)','rows':[{'label':'Consolidated portfolio','cat':'luxury','arr':11924,'occ':75}]},
 {'company':'Chalet Hotels','doc':'Investor Presentation Q4 FY26 (May 2026), slide 12 (PDF p.13) geography','period':'FY26','scope':'Region, business + resort','rows':[
  {'label':'MMR (Mumbai Metropolitan Region)','city':['mumbai','navi-mumbai'],'cat':'luxury','arr':12693,'occ':74.5},{'label':'Others (Hyderabad, Pune/Khandala, Bengaluru, NCR, Uttarakhand)','arr':14724,'occ':61.4,'cat':'luxury'}]},
]
l2_note={'IHCL':'IHCL Q4 FY26 presentation (PDF p.21) gives consolidated like-for-like RevPAR ~₹13,250 and occupancy 78% only (no ARR, no city split) — shown as context, not mapped to cities.','EIH / Ventive':'Not reviewed in this run — Unknown.'}
# ---------- assemble
cities=[]
for c in CITIES:
    cid=c[0]; e=dict(id=cid,name=c[1],state=c[2],lat=c[3],lon=c[4],tier=c[6],layer1=l1city.get(cid),cats={})
    for cat in CAT:
        ent={}
        ent['cleartrip']=stats(ct[cid][cat]) if cat in ct[cid] else {'n':0,'median':None,'note':'No data' if cid in ctmeta else 'City not collected'}
        ent['booking']=stats(bk[cid][cat]) if cat in bk[cid] else {'n':0,'median':None,'note':'No data'}
        ent['mmt']=(mmt.get(cid,{}) or {}).get(cat) if isinstance(mmt,dict) else None  # {n,median,q1,q3} or null
        a,b=ent['cleartrip'].get('median'),ent['booking'].get('median')
        ent['flag']=bool(a and b and abs(a-b)/min(a,b)>0.25)
        ent['flag_pct']=round((max(a,b)-min(a,b))/min(a,b)*100) if a and b else None
        # weekday/weekend (cleartrip)
        for src,store in (('cleartrip',ct),('booking',bk)):
            if cat in store[cid]:
                for dt in ('weekday','weekend'):
                    vals=[st.median(list(h.values())) for d,h in store[cid][cat].items() if daytype(d)==dt and len(h)>=MINN]
                    ent[src][dt+'_median']=round(st.median(vals)) if vals else None
        e['cats'][cat]=ent
    l2c=[]
    for blk in L2:
        for r in blk['rows']:
            if cid in r.get('city',[]): l2c.append({**r,'company':blk['company'],'doc':blk['doc'],'period':blk['period'],'scope':blk['scope']})
    e['layer2']=l2c
    cities.append(e)
meta={'built':subprocess.run(['date','+%Y-%m-%d %H:%M %Z'],capture_output=True,text=True).stdout.strip(),'collection':{'cleartrip_dates':sorted({d for v in ctmeta.values() for d in v}),'booking_dates':sorted({d for v in bk.values() for cat in v.values() for d in cat}),'cleartrip_cities_collected':sorted(ctmeta),'booking_blocked':bkblocked,'mmt_present':bool(mmt)},
 'layer1_national':l1national,'layer1_tier':l1tier,'layer2_notes':l2_note,'layer2_all':L2}
json.dump({'meta':meta,'cities':cities},open('docs/data/hotel_rates.json','w'),ensure_ascii=False,separators=(',',':'))
# coverage report
cov=collections.OrderedDict()
tot=len(CITIES)*4
for name,fn in (('cleartrip',lambda e:e['cleartrip'].get('median')),('booking',lambda e:e['booking'].get('median')),('mmt',lambda e:(e['mmt'] or {}).get('median') if isinstance(e['mmt'],dict) else None)):
    k=sum(1 for c in cities for cat in CAT if fn(c['cats'][cat]))
    cov[name]=dict(known=k,unknown=tot-k,total=tot)
cov['layer1_city_blended']=dict(cities_with_adr_and_occ=sum(1 for c in cities if (c['layer1'] or {}).get('adr')),cities_with_revpar_only_or_partial=sum(1 for c in cities if c['layer1'] and not c['layer1'].get('adr')),cities_unknown=sum(1 for c in cities if not c['layer1']),city_x_category_known=0,city_x_category_total=tot)
cov['layer2_city_mapped']=dict(cities_with_any=sum(1 for c in cities if c['layer2']))
cov['both_cleartrip_booking']=sum(1 for c in cities for cat in CAT if c['cats'][cat]['cleartrip'].get('median') and c['cats'][cat]['booking'].get('median'))
cov['flags_gt25pct']=[(c['name'],cat,c['cats'][cat]['cleartrip']['median'],c['cats'][cat]['booking']['median'],c['cats'][cat]['flag_pct']) for c in cities for cat in CAT if c['cats'][cat]['flag']]
json.dump(cov,open('docs/data/coverage.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(cov,indent=1,ensure_ascii=False)[:3500])
