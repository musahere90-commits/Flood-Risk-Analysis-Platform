import {monitorPage,bindMonitor} from './monitor.mjs'
import {mlPage,bindML} from './ml.mjs'
import {workspace,bindExports} from './exports.mjs'
import {api,active,jobList} from './api.mjs'
import {monthView,evidenceSummary,research} from './analytics.mjs'
import {bars,nav,icon,esc,empty,panel,toast} from './ui.mjs'
import {overview,datasets,evidence,bindEvidence,about} from './pages.mjs'
import {mapPage,mountMap} from './map.mjs'
import {productSummary,checkedPreview} from './layers.mjs'
import {listing,indexFilters,form,bindForm,openAction,validateRange} from './jobs.mjs'

const $=q=>document.querySelector(q)
const main=$('main')
const titles={overview:'Research overview'}
const descriptions={
 overview:'Required environmental inputs, verified products and research activity.',
 map:'Explore provisional geography · Drag to pan, use + and − to zoom.',
 datasets:'Swat input inventory · Choose a monthly interval to inspect coverage. Acquisition remains in the CLI.',
 evidence:'Documented flood observations across Khyber Pakhtunkhwa.',
 analysis:'Compare native rainfall, inspect coverage and follow each finding to its evidence.',
 assessment:'Explore weighted susceptibility screening from a verified analysis job.',
 monitor:'Provisional Swat · Local evidence checks, research flags and forecast eligibility.',
 ml:'Native-cell predictors, independent label review and spatial model experiments.',
 jobs:'Manage local runs. Execution and scientific outcomes are tracked separately.',
 reports:'Verify published records and inspect linked evidence.',
 about:'Independent research · Khyber Pakhtunkhwa, Pakistan'
}
let first='2022-08',last=first
let version=0,stopMap,poll,area='swat',start='2022-08',end='2022-08'
const current=()=>Object.hasOwn(nav,location.hash.slice(1))?location.hash.slice(1):'overview'
function shell(page){
 const name=nav[page][0]
 document.body.dataset.page=page
 document.title=name+' · FloodScope'
 $('#side').innerHTML=`<div class="brand"><b>${icon('wave')}</b><div>Flood<span>Scope</span><small>GEOSPATIAL INTELLIGENCE</small></div></div>
 <nav aria-label="Workspace">${Object.entries(nav).map(([key,[title]],i)=>
 (i===0?'<small>WORKSPACE</small>':key==='analysis'?'<small>PROCESSING</small>':key==='about'?'<small>PROJECT</small>':'')+
 `<a title="${title}" aria-label="${title}" href="#${key}" ${key===page?'aria-current="page"':''}>${icon(key)}<span>${title}</span></a>`).join('')}</nav>
 <footer><b>${icon('pin')}</b><div>Pakistan<small>Khyber Pakhtunkhwa</small></div></footer>`
 $('header').innerHTML=`<button id="menu" aria-label="Toggle navigation" aria-controls="side" aria-expanded="${innerWidth>900&&!document.body.classList.contains('collapsed')}">${icon('menu')}</button><div class="crumb"><span>Workspace &nbsp; / &nbsp; </span>${name}</div>
 <small class="local">LOCAL</small><span id="health" role="status">Checking…</span>
 <a href="#map" class="selected">${icon('pin')} ${page==='map'&&area!=='swat'?'Dev window':'Swat'}</a>
 <button id="refresh" title="Refresh data" aria-label="Refresh data">${icon('refresh')}</button>`
 $('#refresh').onclick=load
 $('#menu').onclick=()=>{
   const mobile=innerWidth<=900
   const open=document.body.classList.toggle(mobile?'drawer':'collapsed')
   $('#menu').setAttribute('aria-expanded',mobile?open:!open)
   if(mobile&&open)$('#side a[aria-current]').focus()
 }
 main.innerHTML=`<div class="title"><div><h1>${titles[page]||name}</h1><p>${descriptions[page]}</p></div><small id="stamp"></small></div>
 <div id="content" aria-busy="true"><div class="skeleton" role="status">Loading ${esc(name)} · checking local evidence…</div></div>`
}
async function load(){
 const token=++version,page=current(),is=(...names)=>names.includes(page)
 clearTimeout(poll);stopMap?.();stopMap=null
 shell(page)
 const out=$('#content')
 const errors=[]
 async function read(fn){
  try{return await fn()}catch(e){errors.push(e.message);return null}
 }
 const health=await read(()=>api.health())
 if(token!==version)return
 $('#health').innerHTML=health?.status==='OK'?'<i class="green">●</i> Connected':'<i class="red">●</i> Offline'
 try{
   if(!health&&!is('about'))throw Error('Backend unavailable. Start the local Tornado server, then refresh.')
   const scope=is('map')?area:'swat'
   const s={health:health?.status==='OK'}
   const tasks={}
   if(is('monitor'))tasks.monitor=()=>api.monitor('overview')
   if(is('overview'))tasks.flags=()=>api.monitor('alerts')
   if(is('ml'))tasks.ml=()=>api.ml('overview')
   if(is('overview','datasets','jobs'))tasks.inv=is('datasets')?()=>api.inventory(start,end):api.inventory
   if(is('assessment'))tasks.ready=api.readiness
   if(is('overview','datasets','jobs'))tasks.hist=api.evidence
   if(is('evidence'))tasks.hist=api.history
   if(is('analysis'))tasks.research=()=>api.research(first,last)
   if(is('overview','map'))tasks.geo=()=>api.geometry(scope)
   if(is('map')){tasks.aois=api.aois;tasks.cov=()=>api.coverage(scope)}
   if(is('assessment'))tasks.cfg=api.config
   if(is('overview','map','analysis','assessment','datasets')&&scope==='swat')tasks.catalog=api.layers
   const monitor=is('overview','jobs','reports','analysis','assessment')
   if(monitor){tasks.jobIds=api.jobs;tasks.reportIds=api.reports}
   await Promise.all(Object.entries(tasks).map(async ([key,fn])=>s[key]=await read(fn)))
   if(token!==version)return
   if(s.research){
     const {quality,history,boundary}=s.research
     s.inv={boundary,readiness:quality.readiness,files:quality.inputs.map(f=>({...f,required:true}))}
     s.hist={summary:history}
     s.interval=s.research.interval
   }
   if(s.inv?.readiness){
     const {ready}=s.inv.readiness
     s.ready={...s.inv.readiness,environment:ready?'READY':'DATA_UNAVAILABLE',
       analysis:ready?'ELIGIBLE':'BLOCKED',assessment:ready?'SOURCE_JOB_REQUIRED':'BLOCKED'}
   }
   if(is('overview')){
     const product=s.catalog?.products.find(p=>p.layer==='rainfall')
     if(product)s.rain=await read(async()=>checkedPreview(product,await api.preview(product.id)))
   }
   if(token!==version)return
   if(monitor){
     s.reports=s.reportIds?.ids
     if(s.jobIds)s.jobs=await jobList(s.jobIds.ids,api.job)
     if(is('overview','assessment')){
       const recent=s.jobs?.find(j=>j.kind==='assessment'&&s.reports?.includes(j.job))
       if(recent)s.ev=(await read(()=>api.report(recent.job)))?.stages.evidence.statistics
     }
   }
   if(token!==version)return
   let html=''
   if(is('monitor'))html=monitorPage(s.monitor)
   if(is('overview'))html=overview(s)+(s.flags?`<p><a href="#monitor">Open research flags · ${s.flags.records.filter(a=>['ACTIVE','ACKNOWLEDGED'].includes(a.status)).length}</a> · Live forecasting unavailable</p>`:'')
   if(is('map'))html=mapPage(s.geo,s.cov,s.aois||{},area,s.catalog)
   if(is('datasets'))html=`<form class="filters" id="period"><label>First month<input required type="month" name="start" value="${esc(start)}"></label><label>Last month<input required type="month" name="end" value="${esc(end)}"></label><button>Inspect interval</button></form>`+(s.inv?datasets(s):'')
   if(is('evidence')&&s.hist)html=evidenceSummary(s.hist)+evidence(s.hist.records)
   if(is('analysis'))html=research(s.research,s.catalog,first,last)
   if(is('ml'))html=mlPage(s.ml)
   if(is('about'))html=about()
   if(monitor&&!is('overview')&&s.jobs&&s.reports){
     const kind=is('jobs')?'workflow':page
     if(is('jobs')){
       const outcomes=field=>s.jobs.reduce((counts,j)=>{
         const k=j[field]||'Unknown'
         counts[k]=(counts[k]||0)+1
         return counts
       },Object.create(null))
       html=`<div class="two">${panel('Execution status',bars(outcomes('status'),'jobs'))}${panel('Scientific outcomes',bars(outcomes('outcome'),'jobs'))}</div>`
     }
     if(!is('reports')&&(!is('assessment')||s.cfg))html+=form(kind,s)
     if(is('reports'))html+=workspace()
     let pageIndex=0
     const filter=()=>$('#lookup')?Object.fromEntries(new FormData($('#lookup'))):{}
     const grid=()=>listing(is('analysis','assessment')?s.jobs.filter(j=>j.kind===kind):s.jobs,s.reports,is('reports'),filter(),pageIndex)
     html+=panel(is('reports')?'Published reports':'Processing history',indexFilters(s.jobs)+'<div id="listing">'+grid()+'</div>')
     s.bindIndex=()=>{
       if(is('reports'))bindExports()
       const form=$('#lookup')
       const repaint=()=>{$('#listing').innerHTML=grid()}
       form.oninput=()=>{pageIndex=0;repaint()}
       form.onreset=()=>queueMicrotask(form.oninput)
       form.onsubmit=e=>e.preventDefault()
       $('#listing').onclick=e=>{
         if(e.target.dataset.turn){pageIndex+=Number(e.target.dataset.turn);repaint();$('#listing .pager span').focus()}
       }
     }
     async function update(){
       if(token!==version)return
       try{
         const result=await Promise.all(s.jobs.filter(active).map(j=>api.job(j.job)))
         const refresh=result.some(j=>!active(j))
         if(refresh){
           s.reports=(await api.reports()).ids
           s.jobs=await jobList((await api.jobs()).ids,api.job)
         }else s.jobs=s.jobs.map(j=>result.find(r=>r.job===j.job)||j)
         if(token!==version)return
         $('#listing').innerHTML=grid()
         if(s.jobs.some(active))poll=setTimeout(update,4000)
       }catch(e){toast('Polling stopped · '+e.message+' · Refresh to retry')}
     }
     if(s.jobs.some(active))poll=setTimeout(update,4000)
   }
   if(is('overview')&&s.jobs?.some(active))poll=setTimeout(load,30000)
   if(is('analysis','assessment','datasets'))html+=productSummary(s.catalog)
   out.innerHTML=(errors.length?empty('Some evidence unavailable · '+[...new Set(errors)].join(' · ')):'')+html
   $('#stamp').textContent='Refreshed '+new Date().toLocaleTimeString()
   if(is('map','overview'))stopMap=mountMap(s.geo,s.catalog,s.rain)
   s.bindIndex?.()
   if(s.monitor)bindMonitor(out,load)
   if(s.ml)bindML(out,load)
   out.querySelectorAll('[data-check]').forEach(b=>b.onclick=async()=>{
     b.disabled=true
     b.textContent='Verifying…'
     try{b.textContent=(await api.verifyProduct(b.dataset.check)).integrity}
     catch(e){b.textContent='Withheld · '+e.message}
     finally{b.disabled=false}
   })
   if($('#aoi'))$('#aoi').onchange=e=>{area=e.target.value;load()}
   if($('#filters'))bindEvidence(s.hist.records)
   if($('#study'))$('#study').onsubmit=e=>{
     e.preventDefault()
     const {start:a,end:b}=Object.fromEntries(new FormData(e.target))
     const number=m=>Number(m.slice(0,4))*12+Number(m.slice(5))
     if(!validateRange(a,b)||number(b)-number(a)>=24)return toast('Choose 1–24 months within the CHIRPS record.')
     first=a;last=b;load()
   }
   if($('#sampleMonth'))$('#sampleMonth').onchange=e=>{
     $('#sampleDetails').innerHTML=monthView(s.research,Number(e.target.value),s.catalog)
   }
   if($('#period'))$('#period').onsubmit=e=>{
     e.preventDefault()
     const d=Object.fromEntries(new FormData(e.target))
     if(!validateRange(d.start,d.end))return toast('Choose 1–120 months from January 1981 to the current month.')
     start=d.start;end=d.end;load()
   }
   bindForm(s.jobs,load)
 }catch(e){
   if(token===version)out.innerHTML=empty(e instanceof TypeError?'Unexpected response. Check the API version and refresh.':e.message)
 }finally{out.setAttribute('aria-busy','false')}
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-job],[data-report],[data-verify]')
 if(b)openAction(b)
 if(e.target.closest('nav a,#shade')&&document.body.classList.contains('drawer'))closeDrawer()
 if(e.target.closest('#close'))$('dialog').close()
})
window.addEventListener('hashchange',()=>{
 document.body.classList.remove('drawer')
 $('dialog').close()
 window.scrollTo(0,0)
 load()
 main.focus()
})
function closeDrawer(){
 document.body.classList.remove('drawer')
 $('#menu').setAttribute('aria-expanded','false')
 $('#menu').focus()
}
window.addEventListener('keydown',e=>{
 if(!document.body.classList.contains('drawer'))return
 if(e.key==='Escape')closeDrawer()
 if(e.key==='Tab'){
   const items=[...document.querySelectorAll('nav a,#shade')]
   const next=items.indexOf(document.activeElement)+(e.shiftKey?-1:1)
   e.preventDefault()
   items[(next+items.length)%items.length].focus()
 }
})
matchMedia('(max-width:900px)').onchange=e=>{
 document.body.classList.remove('drawer')
 $('#menu').setAttribute('aria-expanded',!e.matches&&!document.body.classList.contains('collapsed'))
}
load()
