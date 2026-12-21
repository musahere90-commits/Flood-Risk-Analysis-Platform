import {api,active} from './api.mjs'
import {esc,label,details,empty,badge,panel,row,table,time,bars,modal,toast} from './ui.mjs'
import {readiness,verifyButton,sources} from './pages.mjs'

export function validateRange(a,b){
 const valid=s=>/^\d{4}-(0[1-9]|1[0-2])$/.test(s)&&s>='1981-01'&&s<=new Date().toISOString().slice(0,7)
 const num=s=>Number(s.slice(0,4))*12+Number(s.slice(5))
 return valid(a)&&valid(b)&&a<=b&&num(b)-num(a)<120
}
export function configOf(data){
 const weights=Object.fromEntries(Object.entries(data).filter(([k])=>k.startsWith('w:')).map(([k,v])=>[k.slice(2),Number(v)]))
 const thresholds=data.thresholds.split(',').map(Number)
 const minimum_coverage=Number(data.coverage),perturbation=Number(data.perturbation)
 if(!Object.values(weights).every(n=>Number.isFinite(n)&&n>=0)||!Object.values(weights).some(n=>n>0))throw Error('Enter at least one positive weight and no negative values.')
 if(weights.rain_mm&&weights.daily_equivalent)throw Error('Choose monthly rainfall or its daily equivalent, not both.')
 if(thresholds.length>20||!thresholds.every((n,i)=>n>0&&n<1&&(!i||n>thresholds[i-1])))throw Error('Enter increasing thresholds between 0 and 1.')
 if(!(minimum_coverage>0&&minimum_coverage<=1&&perturbation>0&&perturbation<1))throw Error('Check coverage and perturbation fractions.')
 return {weights,thresholds,minimum_coverage,perturbation}
}
const interval=j=>j.interval?[j.interval[0],j.interval.at(-1)]:[j.start,j.end]
const button=(id,op='job')=>`<button class="text" data-${op}="${esc(id)}">${esc(id)}</button>`
export function selectedRows(jobs,reports,only,{q='',kind='',state=''}={}){
 const byID=new Map(jobs.map(j=>[j.job,j]))
 const rows=only?reports.map(job=>byID.get(job)||{job}).sort((a,b)=>(b.ended||'').localeCompare(a.ended||'')):jobs
 return rows.filter(j=>(!kind||kind===j.kind)&&(!state||[j.status,j.outcome].includes(state))&&
   [j.job,j.kind,j.aoi,j.status,j.outcome,j.ended,...interval(j)].join(' ').toLowerCase().includes(q.trim().toLowerCase()))
}
export function listing(jobs,reports,only=false,filters={},page=0){
 const ids=new Set(reports)
 const rows=selectedRows(jobs,reports,only,filters)
 const offset=page*15
 const headers=only?['Report / job','Type','Generated','Scientific outcome','Integrity']:
 ['Job','Type','Execution','Outcome','AOI','Interval','Completed','Report','Integrity']
 return table(headers,rows.slice(offset,offset+15).map(j=>{
   const verify=ids.has(j.job)?verifyButton(j.job):'—'
   return only?[button(j.job,'report'),label(j.kind),time(j.ended),badge(j.outcome),verify]:
    [button(j.job),label(j.kind),badge(j.status),badge(j.outcome),esc(j.aoi),
     esc([...new Set(interval(j).filter(Boolean))].join(' → ')||'—'),time(j.ended),
     ids.has(j.job)?button(j.job,'report'):'—',verify]
 })) + `<div class="pager"><span role="status" tabindex="-1">${rows.length} records · Page ${page+1}</span>
 <button data-turn="-1" ${page?'':'disabled'}>Previous</button><button data-turn="1" ${offset+15<rows.length?'':'disabled'}>Next</button></div>`
}
export function indexFilters(jobs){
 const states=new Set(jobs.flatMap(j=>[j.status,j.outcome]).filter(Boolean))
 return `<form class="filters" id="lookup"><label>Search<input type="search" placeholder="ID, area or date" name="q"></label>
 <label>Job type<select name="kind"><option value="">All types</option>${['analysis','assessment','workflow','ml','monitor'].map(k=>`<option value="${k}">${label(k)}</option>`).join('')}</select></label>
 <label>Status or outcome<select name="state"><option value="">All states</option>${Array.from(states,k=>`<option value="${esc(k)}">${label(k)}</option>`).join('')}</select></label>
 <button type="reset">Clear</button></form>`
}
export function attachExport(link,id,doc){
 const url=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}))
 link.href=url
 link.download=id+'.json'
 link.closest('dialog').addEventListener('close',()=>URL.revokeObjectURL(url),{once:true})
}
export function form(kind,{jobs,reports,ready,inv,hist,ev,cfg,interval:period}){
 const screen=kind==='assessment'
 const candidates=jobs.filter(j=>j.kind==='analysis'&&j.aoi==='swat'&&reports.includes(j.job))
 const fields=screen?`<label>Source analysis<select required name="source_job"><option value="">Choose published job</option>${candidates.map(j=>`<option>${esc(j.job)}</option>`).join('')}</select></label>
 <div id="source"></div><label>Screening month<input type="month" name="month" required></label>
 <p class="notice">Provisional, uncalibrated MCDA. Every positive-weight indicator and the coverage threshold must pass. Weight perturbations measure sensitivity only. Observation and model uncertainty remain unquantified. No flood probability is estimated.</p>
 <h3>Indicator weights · relative units</h3><div class="fields">${Object.entries(cfg.indicators).map(([k,i])=>
 `<label>${label(k)} · ${esc(i.unit)}<input required type="number" step="any" min="0" name="w:${k}" value="${cfg.weights[k]??0}"></label>`).join('')}</div>
 <label>Class thresholds · comma separated<input name="thresholds" required value="${cfg.thresholds.join(', ')}"></label>
 <div class="fields"><label>Minimum coverage<input name="coverage" type="number" required step="any" min="0" max="1" value="${cfg.minimum_coverage}"></label>
 <label>Sensitivity perturbation<input name="perturbation" type="number" required step="any" min="0" max="1" value="${cfg.perturbation}"></label></div>`:
 `<div class="fields"><label>First month<input type="month" required name="start" value="${esc(period?.[0]||'2022-08')}"></label><label>Last month<input type="month" required name="end" value="${esc(period?.[1]||'2022-08')}"></label></div>`
 return `<div class="split jobgrid">${panel('New '+kind+' job',`<form id="launch" data-kind="${kind}"><label>Processing area<select name="aoi"><option value="swat">Swat · provisional 2019</option></select></label>
 ${fields}<p>Review current prerequisites before publishing an immutable job. Missing inputs may produce a partial report.</p>
 <p role="alert" id="invalid"></p><button class="primary">Review & submit</button></form>`)}
 <div>${panel('Input readiness · '+(period?period.join(' – '):'August 2022'),screen?readiness(ready,ev)+details({blockers:ready?.blockers}):sources(inv,hist).map(g=>g.short).join('')+row('Combined features',badge(ready?(ready.ready?'ELIGIBLE':'BLOCKED'):'UNKNOWN')))}
 ${screen?panel('Normalized weight preview','<p>Current form · percent of total weight</p><div id="weights"></div>'):''}</div>
 </div>`
}
export function bindForm(jobs,reload){
 const form=document.querySelector('#launch')
 if(!form)return
 const kind=form.dataset.kind
 const error=document.querySelector('#invalid')
 if(kind==='assessment'){
   const preview=document.querySelector('#weights')
   form.oninput=()=>{
     const entries=Object.entries(Object.fromEntries(new FormData(form))).filter(([key])=>key.startsWith('w:'))
     const total=entries.reduce((sum,[,v])=>sum+Number(v),0)
     preview.innerHTML=total>0&&Number.isFinite(total)&&entries.every(([,v])=>v!==''&&Number(v)>=0)?
       bars(Object.fromEntries(entries.filter(([,v])=>Number(v)>0).map(([k,v])=>[k.slice(2),Number((Number(v)/total*100).toFixed(2))])),'%'):
       empty('Enter valid weights with a positive sum.')
   }
   form.oninput()
 }
 if(kind==='assessment')form.elements.source_job.onchange=async ev=>{
   const id=ev.target.value,j=jobs.find(j=>j.job===id)
   const el=document.querySelector('#source')
   el.textContent=''
   if(!j)return
   const [min,max]=interval(j)
   Object.assign(form.elements.month,{min,max,value:max})
   el.textContent='Verifying source…'
   try{
     const v=await api.verify(id)
     if(id===ev.target.value){
       el.innerHTML=row(badge(v.integrity),badge(v.outcome))
       const doc=await api.report(id)
       if(id===ev.target.value&&doc.stages.features?.status!=='COMPLETE')
         el.innerHTML+=empty('Screening blocked. This analysis has no complete feature stage.')
     }
   }catch(e){if(id===ev.target.value)el.textContent=e.message}
 }
 form.onsubmit=async e=>{
   e.preventDefault()
   const d=Object.fromEntries(new FormData(form))
   error.textContent='Checking prerequisites…'
   const submit=form.querySelector('button')
   submit.disabled=true
   try{
     let body=d
     if(kind==='assessment'){
       body={aoi:d.aoi,source_job:d.source_job,month:d.month,configuration:configOf(d)}
       const src=jobs.find(j=>j.job===d.source_job)
       if(!src||d.month<interval(src)[0]||d.month>interval(src)[1])throw Error('Choose a month within the source interval.')
       await api.verify(d.source_job)
       const source=await api.report(d.source_job)
       if(source.stages.features?.status!=='COMPLETE')throw Error('Assessment blocked. A complete, verified feature stage is required. Inspect the source analysis report.')
     }else if(!validateRange(d.start,d.end))throw Error('Choose 1–120 months between January 1981 and this month.')
     const dates=kind==='assessment'?interval(jobs.find(j=>j.job===d.source_job)):[d.start,d.end]
     const gate=await api.readiness(...dates)
     if(kind==='assessment'&&!gate.ready)throw Error('Assessment blocked. Resolve missing or invalid environmental inputs in Dataset Center.')
     if(!form.isConnected)return
     error.textContent=''
     modal('Review '+kind+' job',details(body)+row('Environmental inputs',badge(gate.environment))+details({blockers:gate.blockers})+
       `<p>${gate.ready?'Inputs eligible for processing checks.':'Blocked stages will stay unavailable. Publish the available evidence and blockers?'}</p><button class="primary" id="confirm">Submit job</button>`)
     document.querySelector('#confirm').onclick=async ev=>{
       ev.target.disabled=true
       const dialog=document.querySelector('dialog')
       try{
         const j=await api.submit(kind,body)
         dialog.close()
         toast('Job accepted · '+j.job)
         if(location.hash==='#jobs')reload();else location.hash='jobs'
       }catch(e){dialog.close();toast(e.message+' · Check the job list before retrying.')}
     }
   }catch(e){error.textContent=e.message}
   finally{submit.disabled=false}
 }
}
export async function openAction(b){
 const {verify,report,job}=b.dataset
 if(verify){
   b.disabled=true
   try{
     const v=await api.verify(verify)
     b.outerHTML=badge(v.integrity)
     toast('Integrity '+v.integrity+' · Scientific outcome '+v.outcome)
   }catch(e){b.outerHTML=badge(e.message==='INTEGRITY_FAILURE'?'INTEGRITY_FAILED':'VERIFICATION_UNAVAILABLE')}
   return
 }
 if(!report&&!job)return
 modal(report||job,empty('Loading records…'))
 const content=document.querySelector('dialog article')
 const ticket=content.lastElementChild
 try{
   if(job){
     const j=await api.job(job)
     if(ticket.isConnected)modal(job,details(j)+(j.report?row(button(job,'report'),verifyButton(job)):'')+
       (j.kind==='workflow'&&j.report?row('Child jobs',button(job+'-24')+button(job+'-25')):''))
   }else{
     const doc=await api.report(report)
     const stages=Object.entries(doc.stages).map(([k,s])=>`<details open><summary>${label(k)} · ${badge(s.status)}</summary>
      ${(s.warnings||[]).map(w=>empty(w)).join('')}${details(s.statistics)}</details>`).join('')
     if(!ticket.isConnected)return
     modal(report,`<div class="actions"><a id="export">Download JSON</a><button id="print">Print / PDF</button></div>`+
       row('Generated',time(doc.ended))+row('Scientific outcome',badge(doc.status))+row('Linked checksums',verifyButton(report))+
       '<p>Integrity verifies files and their links. Scientific eligibility depends on the inputs and spatial coverage.</p>'+
       details({limitations:doc.limitations})+stages+details({provenance:doc.context,artifacts:doc.products}))
     attachExport(content.querySelector('#export'),report,doc)
     content.querySelector('#print').onclick=()=>{
       const closed=[...content.querySelectorAll('details:not([open])')]
       closed.forEach(el=>el.open=true)
       window.addEventListener('afterprint',()=>closed.forEach(el=>el.open=false),{once:true})
       window.print()
     }
   }
 }catch(e){if(ticket.isConnected)modal('Record unavailable',empty(e.message))}
}
