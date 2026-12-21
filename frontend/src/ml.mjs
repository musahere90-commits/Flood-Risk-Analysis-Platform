import {api,active} from './api.mjs'
import {badge,details,empty,esc,label,metric,modal,panel,table,time,toast} from './ui.mjs'

const option=(id,text)=>`<option value="${esc(id)}">${esc(text)}</option>`
const button=(route,name)=>`<button data-read="${esc(route)}">${esc(name)}</button>`
const report=(kind,id)=>`<button data-brief="${kind}" data-id="${esc(id)}">${label(kind)} report</button>`
const command=(op,id,title)=>`<button data-command="${op}" data-id="${esc(id)}">${title}</button>`
const score=v=>Number.isFinite(v)?v.toFixed(3):'Unavailable'
const number=(k,value,min,max)=>`<label>${label(k)}<input type="number" name="${k}" required value="${value}" min="${min}" max="${max}" step="${k==='C'?.001:1}"></label>`

export function mlPage(d){
 if(!d)return empty('ML service unavailable. Refresh the local API.')
 const rain=d.products.filter(p=>p.layer==='rainfall')
 const eligible=d.datasets.filter(r=>r.current_labels&&r.usable>=40&&r.positives>=10&&r.usable-r.positives>=10)
 const trainable=eligible.length&&d.engine
 const list=Object.entries(d.predictors).map(([key,[unit,source,method]])=>{
   const matches=d.products.filter(p=>p.layer===key)
   return [label(key),esc(source),esc(unit),esc(method),badge(matches.length?'VERIFIED':'UNAVAILABLE')]
 })
 const p=d.defaults
 return `<div class="mlWorkspace">
 <div class="researchCounts">${metric('Verified products',d.products.filter(p=>!p.status).length,'map')+
 metric('Matrices',d.datasets.length,'analysis')+metric('Experiments',d.models.length,'ml')+
 metric('Active model',d.active?'Yes':'None','pulse')}</div>
 ${panel('Ground truth',`<p>${badge(d.labels)} · scikit-learn ${esc(d.engine||'unavailable')}</p>
 <p>${esc(d.target)}. Review explicit flooded and surveyed dry cells independently.</p>
 <p>${d.missing_coordinates} of ${d.observations} citation records lack verified coordinates. Citations are excluded from training. Unobserved cells remain unlabeled.</p>
 <p>Provisional Swat · Native CHIRPS support · Monthly accumulation cannot measure storm intensity.</p>`)}
 <div id="mlNotice" role="status"></div>
 ${panel('Dataset builder',table(['Variable','Source','Units','Support','Product'],list)+
 `<details><summary>Additional predictor requirements</summary>${details(d.future)}</details>
 <form class="filters" id="mlBuild"><label>Rainfall support<select name="products" required>${rain.map(r=>option(r.id,r.id)).join('')||option('','No verified monthly grid')}</select></label>
 ${d.products.filter(p=>p.layer!=='rainfall').map(p=>`<label><input type="checkbox" name="products" value="${esc(p.id)}">${esc(p.id)} ${p.status?'· Review pin, pending checks':''}</label>`).join('')}
 <button ${rain.length?'':'disabled'}>Build matrix</button></form>
 <p>Keep one product per variable. Incomplete rows stay visible and are excluded from fitting.</p>`+
 table(['Matrix','Month','Cells','Unlabeled','Usable','Export'],d.datasets.map(r=>[
 button('datasets/'+r.id,r.id.slice(0,11)),esc(r.period),r.samples,r.unlabelled,r.usable,report('dataset',r.id)])))}
 ${panel('Spatial training',(!trainable?empty('Training blocked. Supply independently reviewed labels, class support and the ML runtime. No experimental scores are available from citations.'):'')+
 `<form class="filters" id="mlTrain"><label>Matrix<select name="dataset" required>${eligible.map(r=>option(r.id,r.id)).join('')||option('','No eligible matrix')}</select></label>
 <label>Estimator<select name="family">${d.families.map(k=>option(k,label(k))).join('')}</select></label>
 <label>Partition<select name="split">${['blocks','groups','holdout'].map(k=>option(k,label(k))).join('')}</select></label>
 <label>Holdout group<input name="holdout" maxlength="40" disabled></label>
 ${number('folds',p.folds,2,5)+number('block',p.block,2,40)+number('seed',p.seed,0,2147483647)+number('trees',p.trees,5,100)+number('depth',p.depth,1,8)+number('C',p.C,.001,100)}
 <button ${trainable?'':'disabled'}>Run experiment</button></form>
 <p>Folds exclude neighbouring cells. Holdout reserves one geographic group. Block size is in native cells.</p>`)}
 ${panel('Model registry and evaluation',d.models.length?table(['Version','Family','Created','Review','Operations'],d.models.map(m=>[
 button('models/'+m.id,m.id.slice(0,11)),label(m.family),time(m.created),badge(m.approved?'APPROVED':'EXPERIMENTAL'),
 button('models/'+m.id+'/evaluation','Evaluation')+button('models/'+m.id+'/explanation','Explain')+button('models/'+m.id+'/compare','Compare')+
 (m.id===d.active?command('deactivate',m.id,'Deactivate')+command('predict',m.id,'Map'):m.approved?command('activate',m.id,'Activate'):'')
 ])):empty('No models. ROC, precision–recall, calibration, feature contributions and comparisons require a completed spatial experiment.'))}
 ${panel('Susceptibility products',d.maps.length?table(['Map','Created','Source model'],d.maps.map(m=>[
 button('maps/'+m.id,m.id.slice(0,11)),time(m.created),esc(m.model)])):empty('No approved map. Independent holdout review and complete predictor coverage are required. Scores cannot establish flood probability or risk.'))}
 ${panel('Research jobs',table(['Job','Operation','Execution','Outcome','Started'],d.jobs.map(j=>[
 button('jobs/'+j.job,j.job.slice(0,11))+(j.status==='QUEUED'?command('jobs/'+j.job+'/cancel',j.job,'Cancel'):''),label(j.operation),badge(j.status),badge(j.error||j.outcome),time(j.created)])))}
 </div>`
}

function curve(title,points){
 if(!points?.length)return empty(title+' unavailable')
 const coords=points.map(([x,y])=>[10+180*x,110-100*y].join(',')).join(' ')
 return `<figure><figcaption>${esc(title)}</figcaption><svg role="img" aria-label="${esc(title)}" width="240" viewBox="0 0 200 120"><path d="M10 10V110H190" stroke="currentColor" fill="none"/><polyline fill="none" stroke="#43c9cb" stroke-width="2" points="${esc(coords)}"/></svg></figure>`
}

export function presentation(route,d){
 const [kind,id,view]=route.split('/')
 if(view==='evaluation'){
   const {roc,precision_recall,calibration,confusion,...values}=d
   return report('evaluation',id)+details(values)+table(['Observed','Predicted dry','Predicted flooded'],confusion.map((r,i)=>[i?'Flooded':'Dry',...r]))+
   '<p>Held-out samples · Both axes 0–1 · Scores are uncalibrated.</p>'+curve('ROC · false positive rate → true positive rate',roc)+curve('Recall → precision',precision_recall)+(calibration?.length?curve('Calibration · mean estimate → observed fraction',calibration):empty('Calibration unavailable for margin scores.'))
 }
 if(view==='explanation')return report('explanation',id)+'<p>Held-out permutation loss in balanced accuracy. Impurity can favour continuous variables. Associations are not causal.</p>'+
 table(['Variable','Magnitude','Signed loss'],Object.entries(d.permutation).map(([name,value])=>[label(name),`<meter max="1" value="${Math.abs(value)}"></meter>`,score(value)]))+details(d)
 if(view==='compare')return report('comparison',id)+table(['Same matrix and partitions','Balanced accuracy','PR AUC'],d.records.map(r=>[
 esc(r.family+' · '+r.model.slice(0,11)),`<meter max="1" value="${r.balanced_accuracy}"></meter> ${score(r.balanced_accuracy)}`,score(r.pr_auc)]))
 if(kind==='maps'){
   const palette=['#335e85','#459ab0','#88b790','#dbaa55','#d46552']
   const [w,s,e,n]=d.bounds
   const cells=d.cells.map(([x,y,z,c])=>`<rect x="${(x-w)/d.resolution-.5}" y="${(n-y)/d.resolution-.5}" width="1" height="1" fill="${palette[c-1]}"><title>${score(z)} · class ${c}</title></rect>`).join('')
   return report('map',id)+`<svg style="display:block;max-height:420px" viewBox="0 0 ${(e-w)/d.resolution} ${(n-s)/d.resolution}" role="img" aria-label="Native cell susceptibility grid">${cells}</svg>
   <p>North up · Transparent outside sampled centres · EPSG:4326</p>${palette.map((color,i)=>`<span style="color:${color}">■</span> Class ${i+1} ≥ ${i?esc(d.thresholds[i-1]):0} `).join('')}`+
   ['class','score'].map(k=>`<button data-file="${k}" data-hash="${esc(d.assets[k+'.tif'])}">${label(k)} TIFF</button>`).join('')+details({...d,cells:undefined})
 }
 if(kind==='models')return report('experiment',id)+`<button data-file="artifact" data-hash="${esc(d.sha256)}">Model JSON</button>`+details(d)
 if(kind==='datasets'){
   const {rows,...meta}=d
   return details(meta)+`<p>First ${Math.min(rows.length,50)} samples · Missing values excluded</p>`+table(['Cell','Lon','Lat',...d.features.map(label),'Label'],rows.slice(0,50).map(r=>[r.id,r.lon,r.lat,...r.x,r.target].map(esc)))
 }
 return details(d)
}

export function bindML(out,reload){
 const build=out.querySelector('#mlBuild'),train=out.querySelector('#mlTrain'), fields=train.elements
 const status=out.querySelector('#mlNotice')
 const fail=e=>{status.textContent='Unavailable · '+e.message;toast(e.message)}
 async function submit(op,body){
   try{
     status.textContent='Submitting…'
     const job=await api.ml(op,body)
     for(let j=job;active(j);){
       status.textContent=j.job+' · '+j.status
       if(j.status==='QUEUED')status.insertAdjacentHTML('beforeend',command('jobs/'+j.job+'/cancel',j.job,'Cancel'))
       await new Promise(resolve=>setTimeout(resolve,2500))
       if(!out.isConnected)return
       j=await api.ml('jobs/'+job.job)
     }
     reload()
   }catch(e){fail(e)}
 }
 build.onsubmit=e=>{e.preventDefault();submit('build',{products:new FormData(build).getAll('products')})}
 train.onchange=()=>{
   const method=fields.split.value, family=fields.family.value
   fields.holdout.disabled=method!=='holdout';fields.holdout.required=!fields.holdout.disabled
   fields.folds.disabled=method==='holdout';fields.block.disabled=method!=='blocks'
   fields.C.disabled=!['logistic','svm'].includes(family)
   fields.depth.disabled=!fields.C.disabled;fields.trees.disabled=fields.depth.disabled||family==='tree'
 }
 train.onchange()
 train.onsubmit=e=>{
   e.preventDefault()
   const {family,dataset,...parameters}=Object.fromEntries(new FormData(train))
   for(const k of Object.keys(parameters))if(!['split','holdout'].includes(k))parameters[k]=Number(parameters[k])
   submit('train',{family,dataset,parameters})
 }
 out.onclick=async e=>{
   const {read,command,id,brief}=e.target.dataset
   if(brief){
     try{
       const m=await api.generate({type:'ml_'+brief,id})
       status.textContent='Report '+m.id.slice(0,8)+' saved. Open Reports Center to download.'
       toast(status.textContent)
     }catch(e){fail(e)}
     return
   }
   if(command)return submit(command,command==='deactivate'||command.endsWith('/cancel')?{}:{model:id})
   if(!read)return
   try{
     const d=await api.ml(read)
     if(!out.isConnected)return
     modal('ML research · '+read.split('/').at(-1),presentation(read,d))
     document.querySelector('dialog article').onclick=async event=>{
       const {brief,file,hash}=event.target.dataset
       try{
         if(brief){
           const m=await api.generate({type:'ml_'+brief,id:event.target.dataset.id})
           document.querySelector('dialog').close()
           toast('Report '+m.id.slice(0,8)+' saved. Open Reports Center to download.')
         }
         if(file){
           const bytes=await api.mlFile(read+'/'+file)
           const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('')
           if(digest!==hash)throw Error('INTEGRITY_FAILURE')
           const a=document.createElement('a')
           a.href=URL.createObjectURL(new Blob([bytes]));a.download=read.split('/')[1]+'-'+file+(file==='artifact'?'.json':'.tif')
           a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
         }
       }catch(e){fail(e)}
     }
   }catch(e){fail(e)}
 }
}
