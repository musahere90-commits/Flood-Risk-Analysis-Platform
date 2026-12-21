import {evidenceSummary,research,findings,monthView} from '../frontend/src/analytics.mjs'
import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {client,active,jobList} from '../frontend/src/api.mjs'
import {nav,esc,bars} from '../frontend/src/ui.mjs'
import {canvas,mapPage} from '../frontend/src/map.mjs'
import {overview,sources,filterRecords,evidence} from '../frontend/src/pages.mjs'
import {validateRange,configOf,listing,attachExport,selectedRows,indexFilters} from '../frontend/src/jobs.mjs'
import {graphics,layers,productSummary,checkedPreview,rainfallPanel} from '../frontend/src/layers.mjs'

// Isolated transport fixtures only. Never POST to a project server.
const response=data=>Response.json({data,request_id:'isolated-test'})
test('shell and navigation',()=>{
 const html=readFileSync(new URL('../frontend/src/index.html',import.meta.url),'utf8')
 assert.match(html,/type="module" src="\/app.mjs"/)
 assert.deepEqual(Object.keys(nav),['overview','monitor','map','datasets','evidence','analysis','assessment','ml','jobs','reports','about'])
})
test('health read retry',async()=>{
 let calls=0
 const api=client('base',async url=>{assert.equal(url,'base/health');if(!calls++)throw TypeError();return response({status:'OK'})})
 assert.equal((await api.health()).status,'OK')
 assert.equal(calls,2)
})
test('no retry on uncertain submission',async()=>{
 let calls=0
 await assert.rejects(client('',async()=>{calls++;throw TypeError()}).submit('analysis',{}),/UNREACHABLE/)
 assert.equal(calls,1)
})
test('timeouts',async()=>assert.rejects(client('',async()=>{throw new DOMException('','TimeoutError')}).jobs(),/TIMEOUT/))
test('reject malformed envelopes',async()=>assert.rejects(client('',async()=>Response.json({})).inventory(),/INVALID_RESPONSE/))
test('server errors expose code only',async()=>assert.rejects(client('',async()=>Response.json({error:{code:'INTEGRITY_FAILURE',detail:'private'}},{status:409})).verify('a'),/^Error: INTEGRITY_FAILURE$/))
test('overview does not invent evidence',()=>{
 const html=overview({health:false})
 assert.match(html,/Offline/)
 assert.match(html,/geometry unavailable/)
 assert.doesNotMatch(html,/NaN|undefined/)
})
test('dataset card distinguishes presence from readiness',()=>{
 const inv={files:[{kind:'srtm',required:true,file_exists:true,ready:false}]}
 assert.equal(sources(inv)[1].state,'REVIEW_REQUIRED')
 assert.equal(sources(inv)[0].state,'UNKNOWN')
})
test('AOI and disabled overlays',()=>{
 assert.match(mapPage(null,null,{swat:{name:'Swat'}},'swat'),/disabled/)
 assert.match(canvas({name:'Swat',geometry:{},provisional:true}),/Provisional administrative boundary — 2019/)
})
test('citation filters combine district dates and search',()=>{
 const a={district:'Test',event_date:'2022-02-01',source:'Agency'}
 assert.deepEqual(filterRecords([a,{...a,event_date:'2021-01-01'}],{q:'agency',district:'Test',from:'2022-01-01'}),[a])
 assert.equal(filterRecords([a],{to:'2022-01-01'}).length,0)
 assert.match(evidence([]),/overlap/)
})
test('chart empty state and output encoding',()=>{
 assert.match(bars({},'obs'),/No observations/)
 assert.equal(esc('<svg>'),'&lt;svg&gt;')
})
test('analysis month bounds',()=>{
 assert.ok(validateRange('2000-01','2009-12'))
 for(const end of ['2010-01','1999-01','2000-13','3000-01'])assert.ok(!validateRange('2000-01',end))
})
const settings={'w:rain_mm':'1',coverage:'.8',perturbation:'.2',thresholds:'.3,.6'}
test('assessment converts input to numeric policy',()=>assert.deepEqual(configOf(settings).weights,{rain_mm:1}))
test('invalid assessment policy',()=>{
 for(const bad of [{coverage:0},{perturbation:1},{thresholds:'.7,.5'},{'w:rain_mm':0},{'w:daily_equivalent':1}])
   assert.throws(()=>configOf({...settings,...bad}))
})
test('poll only active jobs',()=>{
 for(const status of ['RUNNING','QUEUED'])assert.ok(active({status}))
 for(const status of ['FAILED','PUBLISHED','FINISHED','INTERRUPTED_OR_UNKNOWN'])assert.ok(!active({status}))
})
test('job list keeps individual failures',async()=>{
 const jobs=await jobList(['bad','ok'],async job=>{if(job==='bad')throw Error('INTEGRITY_FAILURE');return {job,created:'2022'}})
 assert.equal(jobs[1].status,'INTEGRITY_FAILURE')
})
test('report and outcome remain separate',async()=>{
 assert.match(listing([{job:'a',outcome:'INCOMPLETE'}],['a'],true),/Incomplete/)
 const verified=await client('',async path=>{assert.equal(path,'/reports/a/verify');return response({integrity:'VERIFIED',outcome:'INCOMPLETE'})}).verify('a')
 assert.equal(verified.outcome,'INCOMPLETE')
})
test('responsive layout and keyboard focus rules',()=>{
 const css=readFileSync(new URL('../frontend/src/style.css',import.meta.url),'utf8')
 for(const selector of ['max-width:760px','.scroll{overflow:auto',':focus-visible','.drawer #side'])assert.ok(css.includes(selector))
})

test('missing map products never enable controls',()=>{
 const html=layers({products:[],issues:[]})
 assert.equal(html.match(/disabled/g).length,8)
 assert.doesNotMatch(html,/class="show"/)
 assert.match(layers(null),/verification unavailable/)
 assert.match(layers({},false),/Switch areas/)
})
test('only published monthly option is selectable',()=>{
 const catalog={issues:[],layers:[],products:[{id:'test.rainfall.2022-08',layer:'rainfall',month:'2022-08',job:'test',sha256:'synthetic'}]}
 assert.equal(layers(catalog).match(/class="show"/g).length,1)
 assert.match(productSummary(catalog),/synthetic/)
 assert.match(productSummary(catalog),/Verify product/)
})
test('NoData cells transparent, valid zero retained',()=>{
 const preview=graphics({type:'grid',bounds:[0,0,2,1],width:2,height:1,values:[[null,0]],minimum:0,maximum:0},p=>p,'slope')
 assert.match(preview.shape,/M1 1H2V0H1Z/)
 assert.doesNotMatch(preview.shape,/M0 /)
 assert.match(preview.legend,/NoData transparent/)
})
test('native 0.05 degree monthly footprint and point support',()=>{
 const cell=graphics({type:'cells',step:.05,cells:[[.025,.025,5]],minimum:5,maximum:5},p=>p,'rainfall')
 assert.match(cell.shape,/M0 0.05H0.05V0H0Z/)
 const point=graphics({type:'points',coordinates:[[[1,2]]]},p=>p,'historical')
 assert.match(point.shape,/circle/)
})
test('unsupported preview fails closed',()=>assert.throws(()=>graphics({type:'raw'},p=>p,'rivers')))
test('product client never passes unescaped path components',async()=>{
 const api=client('base',async path=>{assert.equal(path,'base/products/a%2Fb/verify');return response({integrity:'VERIFIED'})})
 assert.equal((await api.verifyProduct('a/b')).integrity,'VERIFIED')
})

test('concurrent identical reads share a request, explicit refresh reads again',async()=>{
 let calls=0
 const c=client('base',async()=>response({count:++calls}))
 const [a,b]=await Promise.all([c.layers(),c.layers()])
 assert.equal(a.count,b.count)
 assert.equal((await c.layers()).count,2)
})
test('failed reads are not cached',async()=>{
 let calls=0
 const c=client('base',async()=>++calls===1?Response.json({}, {status:404}):response({ok:true}))
 await assert.rejects(c.layers(),/404/)
 assert.equal((await c.layers()).ok,true)
})
test('report filters intersect text, type and outcome, newest publication first',()=>{
 const jobs=[{job:'ABC',kind:'analysis',outcome:'COMPLETE',ended:'2020'},{job:'AB2',kind:'workflow',ended:'2021'}]
 assert.equal(selectedRows(jobs,['ABC','AB2'],true)[0].job,'AB2')
 assert.deepEqual(selectedRows(jobs,['ABC','AB2'],true,{q:'ab',kind:'analysis',state:'COMPLETE'}),[jobs[0]])
 assert.equal(selectedRows(jobs,[],true).length,0)
 assert.match(indexFilters(jobs),/Clear/)
})
test('job listing is bounded and encodes identifiers',()=>{
 const jobs=Array.from({length:16},(_,i)=>({job:'<script>'+i}))
 const first=listing(jobs,[])
 assert.equal(first.match(/data-job=/g).length,15)
 assert.doesNotMatch(first,/<script>/)
 assert.equal(listing(jobs,[],false,{},1).match(/data-job=/g).length,1)
})
test('preview rejects changed digest, wrong area and absent cell support',()=>{
 const p={id:'test',layer:'rainfall',sha256:'test-pin'}
 const m={...p,aoi:{key:'swat'},validation:'VERIFIED',coverage:{valid:1}}
 const preview={type:'cells',cells:[[0,0,1]]}
 for(const change of [{sha256:'changed'},{aoi:{key:'unknown'}},{validation:'INVALID'},{coverage:{valid:2}}])
   assert.throws(()=>checkedPreview(p,{metadata:{...m,...change},preview}))
 assert.equal(checkedPreview(p,{metadata:m,preview}).metadata,m)
})
test('single-month distribution uses supplied valid cells and handles constant values',()=>{
 const m={job:'test',month:'2001-01',units:'mm/month',aoi:{name:'Swat'},validation:'VERIFIED',
  coverage:{mean:4,median:4,minimum:4,maximum:4,valid:2,missing:0,nodata_percent:0,stddev:0}}
 const html=rainfallPanel({metadata:m,preview:{cells:[[1,1,4],[2,1,4]],minimum:4,maximum:4}})
 assert.match(html,/0, 0, 0, 2, 0, 0, 0/)
 assert.match(html,/4.00/)
 assert.doesNotMatch(html,/NaN|undefined/)
 assert.match(rainfallPanel(null),/No verified/)
})
test('inventory surfaces invalid inputs even when a file exists',()=>{
 assert.equal(sources({files:[{kind:'chirps',required:true,file_exists:true,validation:'INVALID'}]})[0].state,'INVALID')
})
test('unavailable layers explain the missing dependency',()=>{
 const html=layers({products:[],issues:[]})
 assert.match(html,/SRTM tiles/)
 assert.match(html,/coordinates/)
 assert.match(html,/verified screening/)
})
test('report export round trips the public document and releases it on close',async()=>{
 const dialog=new EventTarget()
 const link={closest:()=>dialog}
 const doc={job:'test',status:'INCOMPLETE',products:[],limitations:['Test only']}
 attachExport(link,'test',doc)
 assert.equal(link.download,'test.json')
 const response=await fetch(link.href)
 assert.equal(response.headers.get('content-type'),'application/json')
 assert.deepEqual(await response.json(),doc)
 dialog.dispatchEvent(new Event('close'))
 await assert.rejects(fetch(link.href))
})
test('research endpoints scope queries to the chosen interval',async()=>{
 const urls=[]
 const c=client('base',async url=>{urls.push(url);return response({})})
 await c.research('2022-01','2022-12')
 await c.history()
 assert.deepEqual(urls,['base/analytics/summary?start=2022-01&end=2022-12','base/analytics/history'])
})
test('analytics distinguishes missing evidence, missing samples and a failed request',()=>{
 assert.match(evidenceSummary({records:[]}),/No reviewed/)
 assert.match(monthView({rainfall:{monthly:[]}},0),/No eligible/)
 assert.match(research(null,null,'2022-08','2022-08'),/unavailable/)
})
test('findings link only to supported destinations and escape their sources',()=>{
 const rendered=findings([{text:'<note>',sources:['<id>'],target:'evidence'},
  {text:'second',sources:[],target:'javascript:invalid'}])
 assert.match(rendered,/href="#evidence"/)
 assert.doesNotMatch(rendered,/<note>|<id>|javascript:/)
})
test('historical links preserve identifiers without interpreting them as HTML',()=>{
 const summary={observations:1,districts:{Test:['<x>']},publications:1,overlaps:[],
 potential_duplicates:[],missing:{affected:['<x>']},confidence:{high:['<x>']},
 by_publication:[{record_ids:['<x>']}],by_month:{Unknown:['<x>']}}
 const html=evidenceSummary({records:[{record_id:'<x>',source:'<agency>'}],summary})
 assert.match(html,/0 \/ 1 documented/)
 assert.match(html,/data-cite="&lt;x&gt;"/)
 assert.doesNotMatch(html,/<agency>/)
})

import {workspace,renderDocument} from '../frontend/src/exports.mjs'
test('export workspace and verified report view',()=>{
 assert.match(workspace(),/Generate report/)
 const html=renderDocument({metadata:{category:'rainfall',id:'abc',digests:{json:'abc'}},document:{rows:[{mean_mm:180.8308}],evidence:{status:'COMPLETE'},limitations:'<script>'}})
 assert.match(html,/180.831/)
 assert.match(html,/Download JSON/)
 assert.doesNotMatch(html,/Download CSV|<script>/)
})

test('export client separates creation from read-only downloads',async()=>{
 const calls=[]
 const mock=client('/api',async(path,options)=>{
   calls.push([path,options.method||'GET'])
   return new Response(JSON.stringify({request_id:'test',data:{id:'snapshot'}}))
 })
 await mock.generate({type:'history'})
 await mock.download('snapshot','pdf')
 assert.deepEqual(calls,[['/api/exports','POST'],['/api/exports/snapshot/pdf','GET']])
})

import {mlPage,presentation} from '../frontend/src/ml.mjs'
test('ML workspace keeps empty scientific gates visible',()=>{
 const html=mlPage({engine:'test',products:[],families:['tree'],defaults:{},predictors:{},future:{},
 labels:'VERIFIED_LABELS_REQUIRED',datasets:[],models:[],jobs:[],maps:[],observations:8,missing_coordinates:8})
 assert.match(html,/Training blocked/)
 assert.match(html,/No approved map/)
 assert.match(html,/disabled>Build matrix/)
 assert.match(mlPage(null),/unavailable/)
})
test('model diagnostics use returned curves and escape metadata',()=>{
 const html=presentation('models/demo/evaluation',{confusion:[[1,2],[3,4]],roc:[[0,0],[1,1]],precision_recall:[],calibration:null})
 assert.match(html,/polyline/)
 assert.match(html,/Calibration unavailable/i)
 assert.doesNotMatch(presentation('jobs/demo',{message:'<script>'}),/<script>/)
})

test('matrix row generates a report outside the modal',async t=>{
 const {api}=await import('../frontend/src/api.mjs')
 const {bindML}=await import('../frontend/src/ml.mjs')
 const elements=Object.fromEntries(['split','family','holdout','folds','block','C','depth','trees'].map(k=>[k,{value:'blocks'}]))
 const controls={'#mlBuild':{},'#mlTrain':{elements},'#mlNotice':{}}
 const out={querySelector:k=>controls[k]}
 const previous=globalThis.document
 globalThis.document={querySelector:()=>({})}
 t.mock.method(globalThis,'setTimeout',()=>0)
 t.mock.method(api,'generate',async body=>{
   assert.deepEqual(body,{type:'ml_dataset',id:'test-only'})
   return {id:'synthetic-test'}
 })
 try{
   bindML(out,()=>{})
   await out.onclick({target:{dataset:{brief:'dataset',id:'test-only'}}})
   assert.match(controls['#mlNotice'].textContent,/saved/)
 }finally{if(previous===undefined)delete globalThis.document;else globalThis.document=previous}
})
import {monitorPage} from '../frontend/src/monitor.mjs'
test('monitor unavailable and empty states',()=>{
 assert.match(monitorPage(null),/unavailable/)
 const view=monitorPage({observations:[],providers:[],insights:[],alerts:[],settings:{},checks:[],notifications:[],forecasts:[],archive:[],series:[],hydrology:{observations:[],products:[]},impact:{},rainfall:{}})
 assert.match(view,/No live gauge/)
 assert.match(view,/No reviewed forecast/)
 assert.match(view,/No research flags/)
})
