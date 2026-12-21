/** @typedef {{status:string, job:string, kind:string, outcome?:string, created:string, ended?:string, interval?:string[], start?:string, end?:string, aoi:string}} Job */
/** @typedef {{kind:string, dataset_id:string, file_exists:boolean, validation:string, ready:boolean, quality:string, state:string}} Dataset */
/** @typedef {{files: Dataset[],boundary:Dataset,rainfall:object,elevation_posts:object, compatibility:object}} Inventory */
/** @typedef {{application:string,ready:boolean,analysis:string,assessment:string,environment:string,risk:string,blockers:Record<string,string[]>}} Readiness */
export function client(base, transport=fetch, timeout=30000){
  async function send(path, body){
    const spatial=path.startsWith('monitor/')||path.startsWith('ml/')||path==='exports'||path.startsWith('analytics/')||path.startsWith('products/')||path==='environment/layers'
    for(let attempt=0;attempt<2;attempt++){
      try {
        const response=await transport(base+'/'+path,{
          signal:AbortSignal.timeout(spatial?Math.max(timeout,120000):timeout),cache:'no-store',
          ...body && {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}
        })
        if(!body && !attempt && [502,503,504].includes(response.status)) continue
        const json=await response.json().catch(()=>null)
        if(!response.ok) {
          const code=json?.error?.code
          throw new Error(/^[A-Z_]+$/.test(code)?code:'HTTP '+response.status)
        }
        if(!json?.data || typeof json.data!=='object'||typeof json.request_id!=='string') throw new Error('INVALID_RESPONSE')
        return json.data
      }catch(e){
        if(e instanceof TypeError || e.name==='TimeoutError'){
          if(!body && !attempt && !(spatial && e.name==='TimeoutError')) continue
          throw new Error(e.name==='TimeoutError'?'REQUEST_TIMEOUT':'BACKEND_UNREACHABLE')
        }
        throw e
      }
    }
  }
  // Share simultaneous reads only. A refresh must recheck scientific evidence.
  const pending=new Map()
  function request(path,body){
    if(body)return send(path,body)
    if(!pending.has(path))pending.set(path,send(path).finally(()=>pending.delete(path)))
    return pending.get(path)
  }
  const dates=(start,end)=>start?'?'+new URLSearchParams({start,end}):''
  const id=encodeURIComponent
  return {
    monitor:(route,body)=>request('monitor/'+route,body),
    ml:(route,body)=>request('ml/'+route,body),
    async mlFile(route){
      const r=await transport(base+'/ml/'+route,{signal:AbortSignal.timeout(120000),cache:'no-store'})
      if(!r.ok)throw Error('ML_ARTIFACT_UNAVAILABLE')
      return r.arrayBuffer()
    },
    snapshots:()=>request('exports'),snapshot:key=>request('exports/'+id(key)),
    generate:body=>request('exports',body),
    async download(key,fmt){
      const r=await transport(base+'/exports/'+id(key)+'/'+id(fmt),{cache:'no-store',signal:AbortSignal.timeout(timeout)})
      if(!r.ok)throw Error('EXPORT_UNAVAILABLE')
      return r.arrayBuffer()
    },
    health:()=>request('health'), info:()=>request('info'), aois:()=>request('aois'),
    geometry:key=>request('aois/'+id(key)+'/geometry'),coverage:key=>request('aois/'+id(key)+'/coverage'),
    evidence:()=>request('evidence'),config:()=>request('assessment/configuration'),
    research:(start,end)=>request('analytics/summary'+dates(start,end)),
    history:()=>request('analytics/history'),
    layers:()=>request('environment/layers'),
    preview:key=>request('products/'+id(key)+'/preview'),
    verifyProduct:key=>request('products/'+id(key)+'/verify'),
    /** @returns {Promise<Inventory>} */
    inventory:(a,b)=>request('datasets'+dates(a,b)),
    /** @returns {Promise<Readiness>} */
    readiness:(a,b)=>request('readiness'+dates(a,b)),
    jobs:()=>request('jobs'), reports:()=>request('reports'),
    /** @returns {Promise<Job>} */
    job:key=>request('jobs/'+id(key)),report:key=>request('reports/'+id(key)),
    verify:key=>request('reports/'+id(key)+'/verify'),
    submit:(kind,body)=>request('jobs/'+id(kind),body)
  }
}
export const api=client(globalThis.document?.querySelector('meta[name=api]')?.content||'http://127.0.0.1:8000/api/v1')

export const active=j=>['QUEUED','RUNNING'].includes(j.status)
export async function jobList(ids,read){
  const result=[]
  for(let i=0;i<ids.length;i+=3){
    result.push(...await Promise.all(ids.slice(i,i+3).map(job=>read(job).catch(e=>({job,status:e.message})))))
  }
  return result.sort((a,b)=>(b.created||'').localeCompare(a.created||''))
}
