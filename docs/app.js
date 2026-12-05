const CATS={budget:'Budget / economy (1–2★)',midscale:'Midscale (3★)',upscale:'Upscale (4★)',luxury:'Upper-upscale / Luxury (5★)'};
const BINS=[[0,2000,'#2c7bb6'],[2000,3000,'#6bb3d6'],[3000,5000,'#abd9e9'],[5000,8000,'#fee090'],[8000,12000,'#fdae61'],[12000,20000,'#f46d43'],[20000,1e9,'#a50026']];
const $=s=>document.querySelector(s);const fmt=n=>n==null?null:'₹'+Math.round(n).toLocaleString('en-IN');
const U='<span class="unk">Unknown</span>';const f=n=>n==null?U:fmt(n);
let D,map,markers={},cur=null;
const state={cat:'midscale',metric:'cleartrip',sel:null};
const root=document.documentElement;
root.dataset.theme=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light');
const params=new URLSearchParams(location.search);
if(params.get('theme'))root.dataset.theme=params.get('theme');
fetch('data/hotel_rates.json').then(r=>r.json()).then(d=>{D=d;init()});
function col(v){if(v==null)return '#8b95a5';for(const b of BINS)if(v>=b[0]&&v<b[1])return b[2];return '#8b95a5'}
function metricVal(c){if(state.metric==='l1adr')return c.layer1&&c.layer1.adr||null;const e=c.cats[state.cat][state.metric];return e&&e.median||null}
function init(){
  initMap();bind();render();
  const c0=params.get('city');if(c0){select(c0)}
  const v=params.get('view');if(v)view(v);
  buildCheck();buildAbout();
}
let tiles;
function setTiles(){const dark=root.dataset.theme==='dark';if(tiles)map.removeLayer(tiles);
 tiles=L.tileLayer(`https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_${dark?'Dark':'Light'}_Gray_Base/MapServer/tile/{z}/{y}/{x}`,{attribution:'Tiles © Esri — Esri, HERE, Garmin, © OpenStreetMap contributors',maxZoom:11}).addTo(map);tiles.bringToBack()}
function initMap(){map=L.map('map',{zoomControl:true,minZoom:4,maxZoom:11}).fitBounds([[7.5,68.5],[35.5,97.5]]);setTiles();
 D.cities.forEach(c=>{const m=L.circleMarker([c.lat,c.lon],{radius:9,weight:2,color:'#fff',fillOpacity:.95,fillColor:'#8b95a5'}).addTo(map);m.bindTooltip(c.name);m.on('click',()=>select(c.id));markers[c.id]=m});}
function legend(){$('#legend').innerHTML=BINS.map(b=>`<i style="background:${b[2]}"></i><span>${b[1]>=1e9?'≥'+(b[0]/1000)+'k':(b[0]/1000)+'–'+(b[1]/1000)+'k'}</span>`).join('')+'<i style="background:#8b95a5"></i><span>Unknown</span>'}
function render(){legend();D.cities.forEach(c=>{const v=metricVal(c);markers[c.id].setStyle({fillColor:col(v),radius:state.sel===c.id?12:9,color:state.sel===c.id?'#14213d':'#fff'})});if(state.sel)panel(state.sel);table()}
function bind(){
  $('#cat').onchange=e=>{state.cat=e.target.value;render();syncCheck()};
  $('#metric').onchange=e=>{state.metric=e.target.value;render()};
  document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>view(b.dataset.view));
  $('#theme').onclick=()=>{root.dataset.theme=root.dataset.theme==='dark'?'light':'dark';localStorage.setItem('theme',root.dataset.theme);setTiles()};
  $('#filter').oninput=table;$('#csv').onclick=csv;
  if(params.get('theme'))setTiles();
}
function view(v){document.querySelectorAll('.view').forEach(x=>x.classList.toggle('on',x.id==='view-'+v));document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on',x.dataset.view===v));$('#controls').style.display=(v==='map'||v==='table')?'flex':'none';if(v==='map')setTimeout(()=>map.invalidateSize(),50)}
function select(id){state.sel=id;const c=D.cities.find(x=>x.id===id);if(c)map.setView([c.lat,c.lon],Math.max(map.getZoom(),6));render();if(innerWidth<=820)setTimeout(()=>$('#panel').scrollIntoView({behavior:'smooth'}),80)}
function stat(e){if(!e||e.median==null)return `<td colspan="3" class="unk">${e&&e.n?`Unknown (n=${e.n}, below minimum ${5})`:'Unknown'}</td>`;return `<td>${fmt(e.median)}</td><td>${fmt(e.q1)}–${fmt(e.q3)}</td><td>${e.n}</td>`}
function panel(id){
  const c=D.cities.find(x=>x.id===id),l1=c.layer1,N=D.meta.layer1_national,T=D.meta.layer1_tier;
  const tier1=T.tier1.cities.includes(c.name.split(' (')[0].replace('New Delhi','New Delhi'))||(c.id==='delhi'&&true);
  let h=`<h2>${c.name}</h2><div class="sub">${c.state} · ${c.tier} · selected category: <b>${CATS[state.cat]}</b></div>
  <div class="banner"><b>Read this first.</b> Star categories on travel platforms are <b>self-declared by the hotel/platform</b>, not Ministry of Tourism classification. Asking-rate medians therefore <b>run below branded achieved rates</b> (many “4★/5★” listings are small independent hotels). Never use Layer 3 as the realistic case.</div>`;
  // Layer 1
  h+=`<div class="layer"><h3><span class="tag">LAYER 1</span>Achieved ADR &amp; occupancy — industry report (branded/chain hotels)</h3>`;
  if(l1&&(l1.adr||l1.revpar||l1.revpar_prev)){
    h+=`<table><tr><th></th><th>FY25/26</th><th>FY24/25</th></tr>
    <tr><td>ADR (all categories blended)</td><td>${f(l1.adr)}</td><td>${f(l1.adr_prev)}</td></tr>
    <tr><td>Occupancy</td><td>${l1.occ!=null?l1.occ+'%':U}</td><td>${l1.occ_prev!=null?l1.occ_prev+'%':U}</td></tr>
    <tr><td>RevPAR</td><td>${f(l1.revpar)}</td><td>${f(l1.revpar_prev)}</td></tr></table><div class="src">${l1.source}. City × category achieved rate: <b>Unknown</b> — reports publish blended city figures only.</div>`;
  }else h+=`<p class="unk">Unknown — this city is not covered by the free Hotelivate city tables.</p>`;
  const nc=N[state.cat];
  h+=`<table style="margin-top:8px"><tr><th>National benchmark · ${nc.label}</th><th>ADR</th><th>Occ.</th></tr><tr><td>All-India branded, FY25/26</td><td>${fmt(nc.adr)}</td><td>${nc.occ}%</td></tr>${nc.adr_deluxe?`<tr><td>Five-star Deluxe</td><td>${fmt(nc.adr_deluxe)}</td><td>${nc.occ_deluxe}%</td></tr>`:''}</table><div class="src">${N.source}. Not city-specific.</div>`;
  if(['delhi','mumbai','bengaluru','chennai','hyderabad','kolkata','gurugram','goa'].includes(c.id))h+=`<div class="src">Hotelivate “Tier 1” (this city is in the group): ADR ${fmt(T.tier1.adr)}, occ. ${T.tier1.occ}%, RevPAR ${fmt(T.tier1.revpar)} (${T.source}).</div>`;
  h+='</div>';
  // Layer 2
  h+=`<div class="layer"><h3><span class="tag l2">LAYER 2</span>Achieved ARR &amp; occupancy — listed hotel companies</h3>`;
  if(c.layer2.length){h+=`<table><tr><th>Company · scope</th><th>ARR</th><th>Occ.</th></tr>`+c.layer2.map(r=>`<tr><td>${r.company} — ${r.label}<div class="src">${r.period} · ${r.doc}</div></td><td>${f(r.arr)}</td><td>${r.occ!=null?r.occ+'%':U}</td></tr>`).join('')+`</table>`}
  else h+=`<p class="unk">Unknown — none of the reviewed companies (Lemon Tree, SAMHI, Juniper, Chalet) discloses figures for this city. IHCL, EIH and Ventive gave no city-level data in the documents reviewed.</p>`;
  h+='</div>';
  // Layer 3
  h+=`<div class="layer"><h3><span class="tag l3">LAYER 3</span>Advertised asking rates — travel platforms</h3>
  <div class="src" style="margin:0 0 6px">Advertised asking price, seasonal, usually above achieved; <b>not for the realistic case</b>. Pre-tax nightly rate for 2 adults, 1 room, before platform coupons.</div>
  <table><tr><th>Category</th><th>Cleartrip median</th><th>IQR</th><th>n</th><th>Booking.com median</th><th>IQR</th><th>n</th><th>MakeMyTrip</th></tr>`;
  for(const k in CATS){const e=c.cats[k],cl=e.cleartrip,bk=e.booking,mm=e.mmt;
    const cell=(x)=>x&&x.median!=null?`<td>${fmt(x.median)}</td><td>${fmt(x.q1)}–${fmt(x.q3)}</td><td>${x.n}</td>`:`<td colspan="3" class="unk">Unknown${x&&x.n?` (n=${x.n}<5)`:''}</td>`;
    h+=`<tr class="${k===state.cat?'sel':''}"><td>${CATS[k]}</td>${cell(cl)}${cell(bk)}<td>${mm&&mm.median!=null?fmt(mm.median)+' (n='+mm.n+')':'<span class="unk">not sampled</span>'}</td></tr>`;
    if(e.flag)h+=`<tr><td colspan="9" class="flag" style="text-align:left">⚠ Cleartrip and Booking.com medians differ by ${e.flag_pct}% (&gt;25%) — treat this asking range as unreliable.</td></tr>`}
  h+=`</table>`;
  const e=c.cats[state.cat];const wk=(x,k)=>x&&x[k]?fmt(x[k]):'Unknown';
  h+=`<div class="src">${CATS[state.cat]} — weekday vs weekend median: Cleartrip ${wk(e.cleartrip,'weekday_median')} / ${wk(e.cleartrip,'weekend_median')}; Booking.com ${wk(e.booking,'weekday_median')} (weekday only).</div>
  <div class="src">Sample dates — Cleartrip: ${(D.meta.collection.cleartrip_dates||[]).join(', ')}; Booking.com: ${(D.meta.collection.booking_dates||[]).join(', ')}. Collected ${D.meta.built}. Median of per-hotel nightly rates; “Unknown” where fewer than 5 hotels. Cleartrip: first ~160 listings (platform “recommended” order).</div></div>`;
  $('#panel').innerHTML=h;
}
function rowsAll(){const out=[];for(const c of D.cities)for(const k in CATS){const e=c.cats[k],l1=c.layer1||{},nc=D.meta.layer1_national[k];out.push({c,k,e,l1,nc})}return out}
function table(){
  const q=($('#filter').value||'').toLowerCase();
  const rows=rowsAll().filter(r=>!q||(r.c.name+' '+r.c.state).toLowerCase().includes(q)).filter(r=>r.k===state.cat);
  $('#tbl').innerHTML=`<tr><th>City</th><th>State</th><th>Type</th><th>L3 Cleartrip median</th><th>IQR</th><th>n</th><th>L3 Booking median</th><th>n</th><th>Gap</th><th>L1 city ADR (all cats)</th><th>L1 occ.</th><th>L1 national ${CATS[state.cat].split(' (')[0]} ADR</th></tr>`+rows.map(r=>{const cl=r.e.cleartrip,bk=r.e.booking;return `<tr onclick="select('${r.c.id}');view('map')" style="cursor:pointer"><td>${r.c.name}</td><td>${r.c.state}</td><td>${r.c.tier}</td><td>${f(cl.median)}</td><td>${cl.median!=null?fmt(cl.q1)+'–'+fmt(cl.q3):U}</td><td>${cl.n||0}</td><td>${f(bk.median)}</td><td>${bk.n||0}</td><td>${r.e.flag?'<span class="flag">'+r.e.flag_pct+'%</span>':(r.e.flag_pct!=null?r.e.flag_pct+'%':U)}</td><td>${f(r.l1.adr)}</td><td>${r.l1.occ!=null?r.l1.occ+'%':U}</td><td>${fmt(r.nc.adr)}</td></tr>`}).join('')}
function csv(){const h=['city','state','type','category','L3_cleartrip_median','L3_cleartrip_q1','L3_cleartrip_q3','L3_cleartrip_n','L3_booking_median','L3_booking_q1','L3_booking_q3','L3_booking_n','L3_mmt_median','L3_mmt_n','gap_pct','gap_flag_gt25','L1_city_adr_all_categories','L1_city_occ_pct','L1_city_revpar','L1_national_category_adr','L1_national_category_occ_pct','note'];
  const v=x=>x==null?'Unknown':x;const lines=[h.join(',')];
  for(const r of rowsAll()){const cl=r.e.cleartrip,bk=r.e.booking,mm=r.e.mmt||{};lines.push([r.c.name,r.c.state,r.c.tier,CATS[r.k],v(cl.median),v(cl.q1),v(cl.q3),cl.n||0,v(bk.median),v(bk.q1),v(bk.q3),bk.n||0,v(mm.median),mm.n||0,v(r.e.flag_pct),r.e.flag,v(r.l1.adr),v(r.l1.occ),v(r.l1.revpar),r.nc.adr,r.nc.occ,'Layer 3 = advertised asking (not achieved); star categories self-declared'].map(x=>'"'+String(x).replace(/"/g,'""')+'"').join(','))}
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/csv'}));a.download='india-hotel-rates.csv';a.click()}
// ---- proposal checker (client-side only)
function buildCheck(){
  $('#checkbox').innerHTML=`<h2>Check a proposal</h2><p class="sub">Enter the room rate and occupancy assumed in the proposal. The tool places them against each source <b>separately</b>. Nothing is stored or transmitted.</p>
  <div class="row"><label>City<select id="ck-city">${D.cities.map(c=>`<option value="${c.id}">${c.name}</option>`).join('')}</select></label>
  <label>Category<select id="ck-cat">${Object.entries(CATS).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
  <label>Proposed ARR / ADR (₹ per night)<input id="ck-arr" type="number" min="0" placeholder="e.g. 4500"></label>
  <label>Proposed occupancy (%)<input id="ck-occ" type="number" min="0" max="100" placeholder="e.g. 65"></label></div>
  <p><button class="btn" id="ck-go">Check</button></p><div id="ck-out" class="res"></div>`;
  $('#ck-go').onclick=runCheck;['ck-city','ck-cat'].forEach(i=>$('#'+i).onchange=()=>$('#ck-out').innerHTML='');
  if(params.get('city'))$('#ck-city').value=params.get('city');
}
function syncCheck(){const s=$('#ck-cat');if(s)s.value=state.cat}
const SEV={0:'p0',1:'p1',2:'p2',9:'p9'};
function judgeRate(x,ref){const r=x/ref;if(r>1.15)return[2,`Above benchmark (${Math.round((r-1)*100)}% higher) — ask for evidence`];if(r>1)return[1,`At the upper end (${Math.round((r-1)*100)}% above) — verify`];if(r>=.85)return[0,'Within benchmark (up to 15% below)'];return[0,`Below benchmark (${Math.round((1-r)*100)}% lower) — conservative`]}
function judgeOcc(x,ref){const d=x-ref;if(d>5)return[2,`Above benchmark by ${d.toFixed(1)} pp — ask for evidence`];if(d>0)return[1,`Slightly above (${d.toFixed(1)} pp) — verify`];return[0,'At or below benchmark']}
function judgeAsk(x,e){if(!e||e.median==null)return[9,'Unknown — insufficient asking-rate sample'];if(x>e.q3)return[2,`Above the asking-rate range (IQR ${fmt(e.q1)}–${fmt(e.q3)}) — asking rates are usually above achieved, so this is not supportable`];if(x>e.median)return[1,`Above asking median ${fmt(e.median)} — asking is usually above achieved; verify`];if(x>=e.q1)return[0,`Inside asking IQR ${fmt(e.q1)}–${fmt(e.q3)}, at/below median`];return[0,`Below asking range (IQR ${fmt(e.q1)}–${fmt(e.q3)})`]}
function runCheck(){
  const c=D.cities.find(x=>x.id===$('#ck-city').value),k=$('#ck-cat').value,arr=parseFloat($('#ck-arr').value),occ=parseFloat($('#ck-occ').value);
  if(!(arr>0)){$('#ck-out').innerHTML='<p class="flag">Enter a room rate above zero.</p>';return}
  const L=[],l1=c.layer1||{},nc=D.meta.layer1_national[k],e=c.cats[k];
  const add=(layer,name,sev,msg,ref)=>L.push({layer,name,sev,msg,ref});
  // ARR
  if(l1.adr){const[s,m]=judgeRate(arr,l1.adr);add('L1','City achieved ADR, all categories blended (branded)',s,m,fmt(l1.adr))}else add('L1','City achieved ADR (branded)',9,'Unknown — no city figure in free reports','—');
  {const[s,m]=judgeRate(arr,nc.adr);add('L1','National achieved ADR, '+nc.label.split(' (')[0]+' (branded, not city-specific)',s,m,fmt(nc.adr))}
  c.layer2.filter(r=>r.arr&&(!r.cat||r.cat===k)).forEach(r=>{const[s,m]=judgeRate(arr,r.arr);add('L2',r.company+' — '+r.label,s,m,fmt(r.arr)+' ('+r.period+')')});
  {const[s,m]=judgeAsk(arr,e.cleartrip);add('L3','Cleartrip asking range',s,m,e.cleartrip.median!=null?fmt(e.cleartrip.median):'Unknown')}
  {const[s,m]=judgeAsk(arr,e.booking);add('L3','Booking.com asking range',s,m,e.booking.median!=null?fmt(e.booking.median):'Unknown')}
  // occupancy
  if(occ>=0&&!isNaN(occ)){
    if(l1.occ!=null){const[s,m]=judgeOcc(occ,l1.occ);add('L1','City achieved occupancy',s,m,l1.occ+'%')}else add('L1','City achieved occupancy',9,'Unknown','—');
    {const[s,m]=judgeOcc(occ,nc.occ);add('L1','National achieved occupancy, '+nc.label.split(' (')[0],s,m,nc.occ+'%')}
    c.layer2.filter(r=>r.occ!=null&&(!r.cat||r.cat===k)).forEach(r=>{const[s,m]=judgeOcc(occ,r.occ);add('L2',r.company+' — '+r.label+' occupancy',s,m,r.occ+'% ('+r.period+')')});
    if(l1.revpar){const rp=arr*occ/100,[s,m]=judgeRate(rp,l1.revpar);add('L1','Implied RevPAR (ARR × occupancy) vs city RevPAR',s,m.replace('benchmark','city RevPAR'),fmt(l1.revpar)+' (you: '+fmt(rp)+')')}
  }
  const worst=Math.max(...L.filter(x=>x.sev!==9).map(x=>x.sev),-1);
  const worstAch=Math.max(...L.filter(x=>x.sev!==9&&x.layer!=='L3').map(x=>x.sev),-1);
  const head=worstAch===2?'Above achieved benchmark — ask for evidence':worstAch===1?'At the upper end of achieved benchmarks — verify assumptions':worstAch===0?'Within achieved benchmarks':'No achieved benchmark available — Unknown; do not rely on asking rates';
  const cls=worstAch===2?'p2':worstAch===1?'p1':worstAch===0?'p0':'p9';
  $('#ck-out').innerHTML=`<div class="headline"><span class="pill ${cls}">${head}</span></div>
  <div class="src" style="margin-bottom:8px">Headline uses achieved layers (1–2) only. Fixed rules: rate &gt;15% above a benchmark = “ask for evidence”; 0–15% above = “verify”; occupancy &gt;5 pp above = “ask for evidence”. Asking rates (Layer 3) are shown for context and never drive the headline.${worst===2&&worstAch<2?' <b>Note:</b> the proposal exceeds the asking range.':''}</div>
  <table><tr><th>Reference</th><th>Layer</th><th>Benchmark</th><th>Reading</th></tr>${L.map(x=>`<tr><td>${x.name}</td><td>${x.layer}</td><td>${x.ref}</td><td style="text-align:left;white-space:normal"><span class="pill ${SEV[x.sev]}">${x.msg}</span></td></tr>`).join('')}</table>
  <div class="src">Benchmarks cover branded/chain hotels; unbranded hotels usually earn less. Educational reading, not an opinion on the proposal.</div>`;
}
function buildAbout(){
  const m=D.meta,n=m.layer2_notes;
  $('#about').innerHTML=`<h2>Sources &amp; method</h2>
  <p><b>Three layers, never blended into one number.</b></p>
  <p><span class="tag">LAYER 1</span> <b>Achieved ADR &amp; occupancy (free industry reports)</b> — Hotelivate-Savills <i>2026 Indian Hospitality Trends &amp; Opportunities</i> (FY2025/26): by star class p.13 (Fig 13–14), city tier p.15 (Fig 20), 20 major cities p.23–24 (Fig 31–33), top/bottom RevPAR markets p.26–27 (Fig 36–37). HVS ANAROCK <i>India Hospitality Industry Overview 2025</i> (CY2025) gives national figures only (occupancy 63–65%, ARR ₹8,500–8,700); no city table is free, so it is not mapped. Both cover branded/chain hotels. STR and FHRAI-Horwath are paid and not used.</p>
  <p><span class="tag l2">LAYER 2</span> <b>Listed companies' achieved ARR/occupancy</b> — Lemon Tree (Q4 FY26), SAMHI (Q4 FY26), Juniper (Analyst Day Aug 2026; Q4 FY26 release), Chalet (Q4 FY26). ${n.IHCL} ${n['EIH / Ventive']} Document and page are shown against each figure in the city panel.</p>
  <p><span class="tag l3">LAYER 3</span> <b>Advertised asking rates</b> — Cleartrip and Booking.com public search results for fixed sample nights (Cleartrip: ${m.collection.cleartrip_dates.join(', ')}; Booking.com: ${m.collection.booking_dates.join(', ')}), 2 adults, 1 room, pre-tax, before coupons. Median and inter-quartile range of per-hotel rates; Unknown where fewer than 5 hotels. Star category is the platform's self-declared class, <b>not</b> Ministry of Tourism classification. MakeMyTrip, Goibibo and Agoda blocked automated access; ${m.collection.mmt_present?'a manual MakeMyTrip browser sample is included as a third column.':'a manual MakeMyTrip browser sample can be added (<code>research/raw/mmt/mmt_sample.json</code>) and will appear as a third column.'}</p>
  <p>Where Cleartrip and Booking.com medians differ by &gt;25% the city panel flags the row. “Unknown” means no usable source — never zero or interpolated. No AI-generated numbers.</p>
  <p><b>Refresh.</b> Asking rates: monthly by running <code>scripts/refresh_asking.sh</code> on a machine with Chrome (GitHub-hosted runners are not relied on — the platforms may block datacentre IPs). Reports: updated by hand once a year.</p>
  <p class="sub">Educational benchmark only; not valuation, rating or credit advice. Data built ${m.built}.</p>`;
}
