/** Presentation of the server's read-only research summaries. */
import {badge,bars,details,empty,esc,label,link,metric,panel,row,table} from './ui.mjs'
import {rainFacts} from './layers.mjs'

const fixed=(x,suffix='')=>Number.isFinite(x)?x.toFixed(2)+suffix:'—'
const counts=index=>Object.fromEntries(Object.entries(index).map(([k,v])=>[k,v.length]))
const citations=ids=>ids.map(id=>`<button class="text" data-cite="${esc(id)}">${esc(id)}</button>`).join(' · ')
const abbr=s=>s?esc(s.slice(0,12))+'…':'—'

export function evidenceSummary({records,summary:h}){
 if(!h?.observations)return empty('No reviewed citation records available.')
 const byId=new Map(records.map(r=>[r.record_id,r]))
 const review=h.overlaps.map(g=>row(esc(g.district)+' · '+esc(g.date),citations(g.record_ids))).join('')
 const duplicates=h.potential_duplicates.map(ids=>row('Possible duplicate',citations(ids))).join('')
 const pubs=h.by_publication.map(p=>{
   const first=byId.get(p.record_ids[0])
   return [esc(first.source),esc(first.published||'Unknown'),p.record_ids.length,citations(p.record_ids)]
 })
 return `<div class="researchCounts">
 ${metric('Observations',h.observations,'evidence')}
 ${metric('Publications',h.publications,'reports')}
 ${metric('Districts',Object.keys(h.districts).filter(k=>k!=='Unknown').length,'map')}
 ${metric('Overlap groups',h.overlaps.length,'alert','amber')}</div>
 <div class="two">${panel('Evidence completeness',Object.entries(h.missing).map(([k,ids])=>
 row(k==='affected'?'Affected population':label(k),`<b>${h.observations-ids.length} / ${h.observations} documented</b>`)).join('')+
 '<p>Missing population counts are unknown. Source confidence describes the citation only.</p>'+bars(counts(h.confidence),'obs'))}
 ${panel('Review queue',(review+duplicates||empty('No matching groups detected.'))+
 '<p>Same district and observation date flags records for review. Separate citations may describe one incident. No records were merged.</p>'+
 details({missing_record_ids:h.missing,conflicts:h.conflicts,inventory_sha256:h.sha256}))}</div>
 <details class="researchMore"><summary>Publication index & observation months · full inventory</summary>
 ${table(['Agency','Published','Count','Open source records'],pubs)}
 ${bars(counts(h.by_month),'obs')}
 <small>Months group documented observation dates. Publication dates can differ.</small></details>`
}

export function findings(items){
 const labels={datasets:'Inputs',evidence:'Citations',assessment:'Criteria'}
 return panel('Research insights',items.map(f=>row(`<span>${esc(f.text)}</span>
 <small>${f.sources.map(s=>s.length===64?abbr(s):esc(s)).join(' · ')}</small>`,
 Object.hasOwn(labels,f.target)?link(f.target,labels[f.target]):'')).join('')||empty('No supported findings.'))
}

function areaTable(c){
 return '<div class="areaCompare">'+table(['Area','Mean (mm)','Valid / total','Sample coverage','Footprint','NoData'],
 [['Swat · provisional',c.swat],['Development window',c.development_window]].map(([name,r])=>
 [name,fixed(r.mean),esc(r.valid)+' / '+esc(r.total),fixed(r.spatial_percent,'%'),
 fixed(r.footprint.percent,'%'),fixed(r.nodata_percent,'%')]))+'</div>'
}
export function monthView(data,i,catalog){
 const {rainfall:r,comparisons}=data
 const item=r.monthly[i]
 if(!item)return empty('No eligible monthly grid for this selection. Review registration, integrity and coverage.')
 const comparison=comparisons.monthly[i]
 const p=catalog?.products.find(p=>p.layer==='rainfall'&&p.month===item.month)
 const chart=Object.fromEntries((item.counts||[]).map((n,k)=>{
   const lower=r.breaks_mm[k-1]??0,upper=r.breaks_mm[k]
   return [upper?lower+' – <'+upper:'≥ '+lower,n]
 }))
 return `<div class="two">
 ${panel('Swat · '+item.month,rainFacts({coverage:item,month:item.month,units:r.units})+
 `<small>CHIRPS v3 · ${esc(item.source.crs)} · 0.05° native grid</small>
 <details><summary>Registered original & digest</summary>${details(item.source)}</details>
 ${p?`<button class="text" data-report="${esc(p.job)}">Published report · ${esc(p.job)}</button>`:'No published report for this month'}`,badge(item.status))}
 ${panel('Monthly accumulation classes',bars(chart,'cells')+
 '<small>Fixed 50 mm intervals, lower edge included. Valid native centres only. Map colours use a separate relative scale.</small>')}
 </div>
 ${panel('Spatial comparison · '+item.month,areaTable(comparison)+
 `<p>Swat minus window <strong>${fixed(comparison.difference_mm,' mm')}</strong>. These areas have different shapes and extents. This comparison uses equal weight per native cell centre.</p>
 <details><summary>Area definitions, CRS and provenance</summary>${details(comparisons.areas)}</details>`,link('map','Map'))}`
}

export function research(data,catalog,start,end){
 const filters=`<form class="filters" id="study"><label>Study start<input type="month" name="start" required value="${esc(start)}"></label>
 <label>Study end<input type="month" name="end" required value="${esc(end)}"></label><button>Inspect up to 24 months</button></form>`
 if(!data)return filters+empty('Research summary unavailable. Check source integrity and refresh.')
 const {rainfall:r,quality:q}=data
 const selector=r.monthly.length?`<label class="monthPicker">Inspect sampled month<select id="sampleMonth">${r.monthly.map((m,i)=>`<option value="${i}">${esc(m.month)}</option>`).join('')}</select></label>`:''
 const periods=[...r.annual,...r.seasonal].map(p=>[esc(p.year||p.season+' '+p.start_year),badge(p.status),
   fixed(p.completeness_percent,'%'),p.missing_count,fixed(p.total_mm)])
 const inputs=q.inputs.map(f=>[esc(f.dataset_id),badge(f.registration),badge(f.checks.integrity),badge(f.quality),
   esc(f.blockers.join(' · ')||'—')])
 return filters+`<div class="summaryline"><span>${r.fully_sampled} / ${r.expected} fully sampled months · ${fixed(r.completeness_pct,'%')}</span>
 <span>${r.expected===1?'Single-month demonstration':'Selected interval'}</span>${badge(r.status)}</div>${selector}
 <div id="sampleDetails">${monthView(data,0,catalog)}</div>
 ${r.expected>1?`<details class="researchMore"><summary>Monthly observations · Swat</summary>${table(['Month','Mean (mm)','Valid','Missing','Coverage'],r.monthly.map(m=>[esc(m.month),fixed(m.mean),esc(m.valid),esc(m.missing),fixed(m.spatial_percent,'%')]))}${details({missing_or_partial:r.missing_or_partial})}</details>`:''}
 <div class="two">${panel('Temporal support',table(['Period','Status','Complete','Missing months','Total (mm)'],periods)+
 `<p>Totals require every month and complete cell support. No anomaly baseline is configured. Monthly accumulation cannot resolve storm intensity.</p>
 ${details({missing_or_partial:r.missing_or_partial})}`)}
 ${findings(data.insights)}</div>
 ${panel('Technical integrity & scientific readiness',table(['Input','Registration','Integrity','Quality','Blockers'],inputs)+
 row('Cross-source compatibility',badge(q.compatibility.status))+row('Risk assessment',badge(q.risk))+
 `<details><summary>Checks, CRS and sampling resolution</summary>${details(q)}</details>`,link('datasets','Inventory'))}
 <h2 class="subheading">Processing workspace</h2>`
}
