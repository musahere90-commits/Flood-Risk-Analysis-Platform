import {esc,icon,link,panel,row,badge,details,metric,empty,table,bars,modal,time,label} from './ui.mjs'
import {canvas} from './map.mjs'

import {rainfallPanel} from './layers.mjs'
const groups=[
 ['chirps','CHIRPS','Monthly rainfall','rain'],['srtm','SRTMGL1','Elevation tiles','peak'],
 ['rivers','HydroRIVERS','River network','wave'],['boundary','geoBoundaries','District boundary','map'],
 ['history','Flood citations','Historical evidence','evidence']
]
export function sources(inv,hist){
 return groups.map(([kind,name,desc,i])=>{
   const files=kind==='boundary'?[inv?.boundary].filter(Boolean):inv?.files.filter(f=>f.kind===kind&&f.required)||[]
   const invalid=files.some(f=>f.validation==='INVALID')
   const state=kind==='history'?((hist?.summary?.observations??hist?.records?.length)?'AVAILABLE':'UNAVAILABLE'):!files.length?'UNKNOWN':
     invalid?'INVALID':kind==='boundary'?'PROVISIONAL':files.every(f=>f.ready)?'READY':files.some(f=>f.file_exists)?'REVIEW_REQUIRED':'MISSING'
   const heading=`<div class="identity"><span class="square">${icon(i)}</span><div><strong>${name}</strong><small>${desc}</small></div></div>`
   return {kind,name,files,state,heading,short:row(heading,badge(state))}
 })
}
export function readiness(r,ev){
 if(!r)return empty('Readiness unavailable')
 return Object.entries({Environment:r.environment,Analysis:r.analysis,Assessment:r.assessment,
   Hazard:ev?.hazard,Exposure:ev?.exposure,Vulnerability:ev?.vulnerability,'Flood risk':ev?.risk||r.risk})
   .map(([k,v])=>row(k,badge(v?.replace(/^(HAZARD|EXPOSURE|VULNERABILITY|RISK)_/,'')))).join('')
}
export function overview({health,inv,geo,hist,ready,jobs,reports,ev,catalog,rain}){
 const files=inv?.files.filter(f=>f.required)
 const count=predicate=>files?.filter(predicate).length
 const analyses=jobs?.filter(j=>j.kind==='analysis'&&j.outcome==='COMPLETE')
 const failed=jobs?.filter(j=>j.status==='FAILED'||j.outcome==='FAILED')
 const districts=new Map()
 for(const r of hist?.records||[])districts.set(r.district,(districts.get(r.district)||0)+1)
 const latest=jobs?.slice(0,4).map(j=>row(`<button class="text" data-job="${esc(j.job)}">${esc(j.job)}</button><small>${time(j.created)}</small>`,badge(j.outcome||j.status))).join('')
 const recent=jobs?.filter(j=>reports?.includes(j.job)).slice(0,4).map(j=>
   row(`<button class="text" data-report="${esc(j.job)}">${esc(j.job)}</button>`,verifyButton(j.job))).join('')
 return `<div class="summaryline"><span>${icon('pin')} Swat · Provisional 2019</span>
 <span>API</span>${badge(health?'OPERATIONAL':'OFFLINE')} <span>Combined analysis</span>${badge(ready?.analysis)}</div>
 <div class="metrics">
 ${metric('Registered',count(f=>f.registration==='REGISTERED'),'datasets')}
 ${metric('Valid inputs',count(f=>f.validation==='VALID'),'pulse','green')}
 ${metric('Missing inputs',count(f=>!f.file_exists),'alert','amber')}
 ${metric('Map products',catalog?.products.length,'map')}
 ${metric('Analyses done',analyses?.length,'analysis')}
 ${metric('Failed jobs',failed?.length,'jobs',failed?.length?'red':'cyan')}</div>
 <div class="split feature">${panel(rain?'Rainfall · '+rain.metadata.month:'Study area',canvas(geo)+(rain?'<div id="overviewKey"></div>':''),link('map','Explore map'))}
 ${rainfallPanel(rain)}</div>
 <div class="thirds">
 ${panel('Dataset readiness',sources(inv,hist).map(g=>g.short).join(''),link('datasets','Inventory'))}
 ${panel('Scientific readiness',readiness(ready,ev))}
 ${panel('Citations by district',bars(Object.fromEntries(districts),'obs')+`<p>${esc(hist?.records.length)} observations · publications may overlap.</p>`,link('evidence','Review'))}</div>
 <div class="two">${panel('Recent activity',latest||empty('No activity available'),link('jobs','Jobs'))}
 ${panel('Recent reports',recent||empty('No reports available'),link('reports','All'))}</div>`
}
export const verifyButton=id=>`<button class="compact" data-verify="${esc(id)}">Verify integrity</button>`
function source(url){
 try{
   const u=new URL(url)
   if(u.protocol==='https:'&&!u.username&&!u.password)return `<a href="${esc(u.href)}" target="_blank" rel="noopener noreferrer">Source ↗</a>`
 }catch{}
 return '—'
}
export function datasets({inv,hist}){
 const cards=sources(inv,hist).map(({files,kind,heading,state})=>{
  const body=kind==='history'?hist?details({observations:hist.records.length,agencies:[...new Set(hist.records.map(r=>r.source))].join(', '),sha256:hist.sha256})+link('evidence','Explore citations'):empty('Citation review unavailable'):
    files.map(f=>`<h3>${esc(f.original_filename||f.dataset_id)}</h3>
    ${row(esc(f.provider),source(f.reference_url||f.terms_url))}
    ${details({version:f.version||f.expected_version,acquisition:f.file_exists?'Present':'Missing',registration:f.registration,
      period:f.temporal_coverage??'Unspecified',retrieved:f.retrieved,bytes:f.bytes?.toLocaleString(),
      validation:f.validation,quality:f.quality,integrity:f.checks?.integrity,
      coverage:f.spatial?.aoi_samples?f.spatial.aoi_samples.total!=null?f.spatial.aoi_samples.total+' sampled centres':'Unassessed':f.scope||'See spatial evidence',
      ready:f.ready?'Yes':'No',blockers:f.blockers?.join(' · ')||null,sha256:f.sha256})}
    <details><summary>Metadata & validation</summary>${details(f)}</details>`).join('')
  return `<section><div class="bar">${heading}${badge(state)}</div>${body}</section>`
 }).join('')
 return `<div class="thirds">${panel('Rainfall completeness',bars({'Valid months':inv.rainfall.valid,'Expected months':inv.rainfall.expected},'mo')+`<p>${esc(inv.rainfall.scope)} · ${inv.rainfall.completeness_percent}%</p>`)}
 ${panel('Elevation coverage',details({valid_posts_percent:inv.elevation_posts.percent??'Unmeasured',missing_tiles:inv.missing_or_invalid_tiles?.join(', ')||'—',nominal_only:inv.nominal}))}
 ${panel('Compatibility',badge(inv.compatibility.status)+details({environment:inv.readiness.ready?'Ready':'Blocked',blockers:inv.readiness.blockers}))}</div>
 <p class="notice">Keep provider originals intact. Use the CLI to register CHIRPS, Earthdata SRTM and HydroRIVERS after reviewing their terms. Verify source digests with <code>python -m gis data verify-checksums</code>. See docs/phase-2-9.md for manual intake. Nominal footprints do not establish valid elevation coverage.</p>
 <div class="two inventory">${cards}</div>`
}
export function filterRecords(records,{q='',district='',from='',to='',sort='new'}){
 return records.filter(r=>(!district||district===r.district)&&(!from||r.event_date>=from)&&(!to||r.event_date<=to)
   &&Object.values(r).join(' ').toLowerCase().includes(q.toLowerCase())).sort((a,b)=>sort==='district'?
   String(a.district).localeCompare(String(b.district)):String(a.event_date).localeCompare(String(b.event_date))*(sort==='new'?-1:1))
}
export function evidence(records){
 return `<p class="notice">KP citation observations may overlap. District descriptions cannot establish event coordinates or independent pixel-level validation labels.</p>
 <form id="filters" class="filters"><label>Search<input type="search" name="q" placeholder="Agency, location, ID…"></label>
 <label>District<select name="district"><option value="">All districts</option>${[...new Set(records.map(r=>r.district))].map(k=>`<option>${esc(k)}</option>`).join('')}</select></label>
 <label>From<input type="date" name="from"></label><label>To<input type="date" name="to"></label>
 <label>Sort<select name="sort"><option value="new">Newest first</option><option value="old">Oldest first</option><option value="district">District</option></select></label><button type="reset">Clear filters</button></form><div id="records"></div>`
}
export function bindEvidence(records){
 const form=document.querySelector('#filters'),out=document.querySelector('#records')
 let page=0
 function render(){
  const hits=filterRecords(records,Object.fromEntries(new FormData(form)))
  const counts=field=>hits.reduce((o,r)=>{const k=field(r)||'Unknown';o[k]=(o[k]||0)+1;return o},Object.create(null))
  out.innerHTML=`<div class="two">${panel('Observations by district',bars(counts(r=>r.district),'obs'))}
   ${panel('Observations by year',bars(counts(r=>r.event_date?.slice(0,4)),'obs')+'<p>Filtered citation records · counts may overlap</p>')}</div>`+
   panel(hits.length+' observations',table(['Record','District','Location','Observed','Published','Agency','Reference','Location quality','Confidence','Overlap','Coordinates'],
   hits.slice(page*25,page*25+25).map(r=>[`<button class="text" data-record="${records.indexOf(r)}">${esc(r.record_id)}</button>`,
   ...[r.district,r.location,r.event_date,r.published,r.source].map(esc),source(r.reference),label(r.location_quality),esc(r.confidence),
   r.possible_overlap?'Review':'Unflagged',r.longitude!=null&&r.latitude!=null?'Documented':'Unavailable'])),
   `<div><button id="prev" ${page?'':'disabled'}>Previous</button> <button id="next" ${hits.length>25*(page+1)?'':'disabled'}>Next</button></div>`)
  out.querySelector('#prev').onclick=()=>{page--;render()}
  out.querySelector('#next').onclick=()=>{page++;render()}
  out.querySelectorAll('[data-record]').forEach(b=>b.onclick=()=>{
    const r=records[b.dataset.record];modal(r.record_id,source(r.reference)+details(r))
  })
 }
 document.querySelectorAll('[data-cite]').forEach(b=>b.onclick=()=>{
   const record=records.find(r=>r.record_id===b.dataset.cite)
   if(record)modal(record.record_id,source(record.reference)+details(record))
 })
 form.oninput=()=>{page=0;render()}
 form.onsubmit=e=>e.preventDefault()
 form.onreset=()=>queueMicrotask(form.oninput)
 render()
}
export const about=()=>`<section class="intro"><small class="kicker">Research workspace · Pakistan</small><h2>From original files to verified maps</h2><p>Follow a source through registration, processing and publication. Each report records the inputs and limitations behind the result.</p>${link('datasets','Inspect the inputs')} ${link('reports','Browse reports')}</section><div class="two">
 ${panel('Flood Risk Analysis Platform','<p>Independent portfolio research into geographic conditions associated with flooding in Khyber Pakhtunkhwa, Pakistan. Swat is the initial study district. Sparse observations and varied spatial resolutions constrain comparisons.</p><p>Consult PDMA or NDMA for official warnings. This application offers no forecasts or emergency advice.</p>')}
 ${panel('Methods & limits','<p>AOI summaries preserve monthly rainfall support. Terrain and river measurements use projected distances. A provisional weighted index screens physical susceptibility. Estimating flood risk also requires independent hazard, exposure and vulnerability evidence.</p><p>The 2019 Swat boundary is provisional. Monthly rainfall cannot resolve storm intensity.</p>')}
 ${panel('Processing architecture','<p>Native ES modules and SVG → Tornado API → bounded Python worker → GDAL, GeoPandas, Shapely and NumPy → checksum-linked reports.</p><p>Phases 1–2.3 establish geography and registration. Phases 2.4–2.6 process evidence, screen susceptibility and verify jobs. Phases 2.7–2.8 provide local service and visualization. Phases 2.9–2.12 add verified spatial previews, monthly rainfall and this research workspace. Phase 2.13 compares spatial support and traces citation groups.</p>')}
 ${panel('Source register','<p>CHC CHIRPS v3 · NASA SRTMGL1 v003 · HydroSHEDS HydroRIVERS v1 Asia · geoBoundaries 2019 · KP PDMA and NDMA Pakistan citations.</p>'+link('datasets','Review providers and availability'))}</div>`
