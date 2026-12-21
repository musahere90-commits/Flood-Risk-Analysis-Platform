import {api} from './api.mjs'
import {esc,label,modal,details,table,time,toast,panel} from './ui.mjs'

const methods={
 monitoring:'Historical rainfall interval and reviewed snapshot observations.',
 hydrology:'Reviewed sensor and watershed evidence. No live connection.',
 forecast:'External forecast inventory with validity windows. No local prediction.',
 alert_history:'Local research flags at export time.',
 geographic:'Evidence and limitations for provisional Swat and the citation inventory.',
 rainfall:'Unweighted CHIRPS native cell centres. Rainfall in mm/month.',
 history:'Reviewed citations grouped by district. Counts may include overlapping publications.',
 spatial:'Native sample coverage and footprint by geographic support.',
 workflow:'Recorded job states at generation time. Verify outputs in Published reports.',
 quality:'Registration, source checksums and validation by inventory entry.',
 readiness:'Review blockers for every dataset before proceeding to analysis.',
 research:'Findings derived from the inventory, native rainfall samples and reviewed citations.'
}
export const workspace=()=>panel('Research exports',`<form class="filters" id="generate">
<label>Report<select name="type">${Object.keys(methods).map(k=>`<option value="${k}">${label(k)}</option>`).join('')}</select></label>
<label>From<input required type="month" name="start" value="2022-08"></label>
<label>Through<input required type="month" name="end" value="2022-08"></label>
<button>Generate report</button></form><p role="status" id="exportStatus">Loading reports…</p>
<div class="filters"><label>Find snapshot<input id="findSnapshot" type="search" placeholder="Category or ID"></label>
<label>Order<select id="sortSnapshot"><option>Newest</option><option>Oldest</option></select></label></div><div id="snapshots"></div>`)

export function renderDocument({metadata:m,document:d}){
 const fmt=v=>typeof v==='number'?String(+v.toFixed(3)):typeof v==='object'&&v?JSON.stringify(v):v??'Unavailable'
 const summary=d.evidence.status||d.evidence.rainfall?.status||d.evidence.risk
 return `<p>FloodScope · ${esc(m.schema)} · ${time(m.generated)}</p><small>${esc(m.id)}</small>
 <p>${esc(d.scope)} · ${esc(d.period?.join(' – ')||'All records')}</p>
 <h3>Executive summary</h3><p>${d.rows.length?d.rows.length+' result rows':'No matching evidence'} · ${esc(fmt(summary??m.category))}</p>
 <p>${esc(methods[m.category]||'Spatial ML research · Consult source evidence and validation settings.')}</p>
 <div class="actions">${Object.keys(m.digests).map(k=>`<button data-format="${k}">Download ${k.toUpperCase()}</button>`).join('')}<button data-print>Print / PDF</button></div>
 <p>${esc(d.limitations)}</p><h3>Verified snapshot · SHA-256</h3>${details(m.digests)}
 <h3>Results</h3>${d.rows.map(row=>`<section class="paperRow">${details(Object.fromEntries(Object.entries(row).map(([k,v])=>[k,fmt(v)])))}</section>`).join('')}
 <details><summary>Source evidence and provenance</summary>${details(d.evidence)}</details>`
}

export async function bindExports(){
 const form=document.querySelector('#generate'), status=document.querySelector('#exportStatus')
 const list=document.querySelector('#snapshots'), search=document.querySelector('#findSnapshot'), order=document.querySelector('#sortSnapshot')
 let reports=[]
 function draw(){
   const rows=reports.filter(m=>(m.category+' '+m.id).includes(search.value.trim().toLowerCase()))
   if(order.selectedIndex===0)rows.reverse()
   list.innerHTML=table(['Category','Generated','Rows','Snapshot ID'],rows.map(m=>[label(m.category),time(m.generated),m.records,`<button data-snapshot="${esc(m.id)}">Verify &amp; open · ${esc(m.id.slice(0,8))}</button>`]))
 }
 search.oninput=order.onchange=draw
 form.onchange=()=>{form.elements.start.disabled=form.elements.end.disabled=['history','workflow'].includes(form.elements.type.value)}
 async function show(id){
   const doc=await api.snapshot(id)
   if(!form.isConnected)return
   modal('FloodScope · '+label(doc.metadata.category),renderDocument(doc))
   document.querySelector('[data-print]').onclick=()=>window.print()
   for(const b of document.querySelectorAll('[data-format]'))b.onclick=async()=>{
     try{
       const fmt=b.dataset.format, bytes=await api.download(id,fmt)
       const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('')
       if(hash!==doc.metadata.digests[fmt])throw Error('INTEGRITY_FAILURE')
       const a=document.createElement('a')
       a.href=URL.createObjectURL(new Blob([bytes]));a.download=`floodscope-${id}.${fmt}`;a.click()
       setTimeout(()=>URL.revokeObjectURL(a.href),30000)
     }catch(e){toast(e.message)}
   }
 }
 list.onclick=e=>{const id=e.target.dataset.snapshot;if(id)show(id).catch(e=>status.textContent=e.message)}
 async function refresh(body){
   const btn=form.querySelector('button')
   btn.disabled=true
   try{
     if(body)status.textContent='Checking evidence…'
     const m=body&&await api.generate(body)
     reports=(await api.snapshots()).reports
     draw()
     status.textContent='Last 12 snapshots in this server session. Download before restart. Verification checks bytes only.'
     if(m)await show(m.id)
   }catch(e){status.textContent='Report unavailable · '+e.message}
   finally{btn.disabled=false}
 }
 form.onsubmit=e=>{e.preventDefault();refresh(Object.fromEntries(new FormData(form)))}
 await refresh()
}
