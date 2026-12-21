import {api,active} from './api.mjs'
import {metric,esc,label,badge,panel,table,empty,details,link,time,toast} from './ui.mjs'

const expand=(title,data)=>`<details><summary>${esc(title)}</summary>${details(data)}</details>`
const evidence=r=>`<article><small>${label(r.category)} · ${esc(r.area)} · ${esc(r.quality)}${r.time?' | '+esc(Array.isArray(r.time)?r.time.join(' to '):r.time):''}</small>
 <h3>${esc(r.text)}</h3><p>${esc(r.limitations)}</p>
 ${link(({rain:'map',risk:'ml',history:'evidence',coverage:'analysis'})[r.id]||'datasets','Inspect evidence')}
 ${expand('Source references',r.sources)}</article>`

export function monitorPage(d){
 if(!d)return empty('Monitoring evidence unavailable. Refresh to retry.')
 const open=d.alerts.filter(a=>['ACTIVE','ACKNOWLEDGED'].includes(a.status))
 const latest=d.checks.at(-1)
 return `<div class="monitor">
 <section><div class="bar"><h2>Swat · Research snapshot</h2><button id="runCheck">Check local evidence</button></div>
 <p>Provisional boundary · No live connection or official warnings. Last check ${time(latest?.time)} · ${d.settings.interval_minutes?esc(d.settings.interval_minutes)+' min schedule':'Manual checks'}</p>
 <div role="status" id="checkStatus"></div>
 <div class="metrics">${metric('Records',d.observations.length,'datasets')+metric('Open flags',open.length,'monitor')+metric('Map products',d.impact.products?.length,'map')+metric('Forecast issues',d.forecasts.filter(f=>f.status==='CURRENT_ISSUE').length,'analysis')}</div>
 ${expand('Check history and configuration',{history:d.checks,settings:d.settings,local_months:d.discovered})}</section>
 ${panel('Research assistant',`<form class="filters" id="askScope"><label>Ask about registered evidence<input required maxlength="300" name="question" placeholder="What rainfall is available?"></label><button>Ask</button></form>
 <p>Local topic search · Try rainfall, citations, models, alerts or forecast availability. Answers use the latest inventory.</p><div aria-live="polite" id="reply"></div>`)}
 ${panel('Decision notes',`<div class="findings">${d.insights.map(evidence).join('')}</div>`+expand('Geographic context and limitations',d.impact),link('reports','Export snapshot'))}
 ${panel('Observation inventory',`<form id="rainWindow" class="filters"><label>Rainfall from<input required name="start" type="month"></label><label>Through<input required name="end" type="month"></label><button>Inspect months</button></form>`+
 table(['Period or UTC','Measurement','Value','Source','Quality','Support'],d.observations.map(r=>[esc(r.time),label(r.variable),esc(r.value==null?null:Number(r.value.toFixed(3)))+' '+esc(r.units),expand(r.provider,r),badge(r.quality),label(r.freshness)]))+
 expand('Monthly distribution, seasons and gaps',d.rainfall)+expand('Sensor comparisons',d.series),link('map','Open verified layers'))}
 ${panel('Hydrology',empty('No live gauge feed. Terrain and proximity cannot establish discharge.')+expand('Static products and reviewed observations',d.hydrology))}
 ${panel('External forecasts',badge(d.forecast_generation)+(d.forecasts.length?d.forecasts.map(f=>expand(f.id+' · '+f.status,f)).join(''):empty('No reviewed forecast issues. Historical rainfall and susceptibility cannot supply forecasts.'))+expand('Archived issues',d.archive))}
 ${panel('Research flags',d.alerts.length?table(['Triggered','Category','Evidence','Severity','State','Review'],[...d.alerts].reverse().map(a=>[time(a.triggered),label(a.category),expand(a.source,a),badge(a.severity),badge(a.status),['acknowledge','resolve'].filter(k=>a.status==='ACTIVE'||(a.status==='ACKNOWLEDGED'&&k==='resolve')).map(k=>`<button data-review="alerts/${esc(a.id)}/${k}">${label(k)}</button>`).join('')])):empty('No research flags recorded. Run a check to evaluate configured rules.'))}
 ${panel('Dashboard inbox',d.settings.notifications?expand('Delivery history',d.notifications):empty('Notifications disabled. No external delivery.'))}
 ${panel('Provider coverage',table(['Source','Version','Mode','Verified / required','Last acquisition','Connectivity'],d.providers.map(r=>[expand(r.id,r),esc(r.version),label(r.mode),esc(r.verified)+' / '+esc(r.required),time(r.last_acquired),badge(r.connectivity.status)])),link('datasets','Dataset Center'))}
 </div>`
}

export function bindMonitor(out,reload){
 const box=out.querySelector('.monitor')
 let context=''
 const action=(node,event,fn)=>node.addEventListener(event,async e=>{
   e.preventDefault()
   const b=node.querySelector('button')||node
   b.disabled=true
   try{await fn(node)}catch(error){toast(error.message)}finally{b.disabled=false}
 })
 action(box.querySelector('#askScope'),'submit',async f=>{
   const reply=box.querySelector('#reply')
   reply.textContent='Checking references…'
   try{
     const r=await api.monitor('assistant',{question:f.elements.question.value,context})
     context=r.topic
     reply.innerHTML=evidence({...r,id:r.topic,category:'Answer',area:r.area||'Local inventory',quality:r.quality||'Research'})
   }catch(err){reply.textContent=err.message}
 })
 action(box.querySelector('#rainWindow'),'submit',async f=>{
   const d=await api.monitor('overview?'+new URLSearchParams(new FormData(f)))
   if(box.isConnected){out.innerHTML=monitorPage(d);bindMonitor(out,reload)}
 })
 for(const b of box.querySelectorAll('[data-review]'))action(b,'click',async()=>{
   await api.monitor(b.dataset.review,{})
   if(box.isConnected)reload()
 })
 action(box.querySelector('#runCheck'),'click',async()=>{
   const status=box.querySelector('#checkStatus')
   let job=await api.monitor('check',{})
   status.innerHTML=`${esc(job.job)} · <button>Cancel queued check</button>`
   action(status.querySelector('button'),'click',()=>api.monitor('jobs/'+job.job+'/cancel',{}))
   for(let i=0;i<60&&active(job)&&box.isConnected;i++){
     await new Promise(resolve=>setTimeout(resolve,2000))
     job=await api.job(job.job)
     status.textContent=job.job+' · '+job.status
   }
   toast(job.outcome||job.status)
   if(box.isConnected)reload()
 })
}
