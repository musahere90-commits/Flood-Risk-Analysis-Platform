/** Render only the verified, bounded v1 previews. Coordinates are lon/lat. */
import {api} from './api.mjs'
import {badge,details,empty,esc,label,panel,row} from './ui.mjs'

const names={rainfall:'Monthly rainfall', elevation:'Elevation', slope:'Slope',aspect:'Aspect',
 rivers:'Clipped rivers',proximity:'River proximity', historical:'Documented points',susceptibility:'Susceptibility'}
const shades=['#3c529d','#297da6','#19a599','#74c986','#d7da68','#ffb653','#fc7959']
const directions=['#79ddfa','#49c988','#d7db69','#ffba6b','#ef807a','#b886f0','#728dff','#79ddfa']
const requirements={
 rainfall:'A verified CHIRPS monthly product is required.',
 elevation:'Requires both SRTM tiles and a verified terrain job.',
 slope:'Requires a validated elevation grid and supported gradients.',
 aspect:'Requires verified terrain with defined downslope directions.',
 rivers:'Requires licensed HydroRIVERS data and a verified Swat clip.',
 proximity:'Requires a verified river network and distance grid.',
 historical:'Only observations with documented coordinates can be mapped.',
 susceptibility:'Requires eligible indicators, coverage and verified screening.'
}
export function checkedPreview(product,result){
 const m=result?.metadata
 if(!m||!result.preview||m.id!==product?.id||m.layer!==product.layer||m.validation!=='VERIFIED'||
    m.aoi?.key!=='swat'||!product?.sha256||m.sha256!==product.sha256)throw Error('PRODUCT_CHANGED')
 if(m.layer==='rainfall'&&(result.preview.type!=='cells'||!Array.isArray(result.preview.cells)||
    result.preview.cells.length!==m.coverage?.valid||!m.coverage.valid))throw Error('INVALID_PREVIEW')
 return result
}
export function rainFacts(m){
 const c=m.coverage
 if(!c||![c.mean,c.minimum,c.maximum,c.median,c.valid,c.nodata_percent].every(Number.isFinite))return empty('Statistics unavailable')
 return `<div class="readout"><div><small>Mean · ${esc(m.month)}</small><strong>${c.mean.toFixed(2)} <small>${esc(m.units)}</small></strong></div>
 ${[['Valid cells',c.valid],['Minimum',c.minimum.toFixed(2)],['Median',c.median.toFixed(2)],['Maximum',c.maximum.toFixed(2)],['NoData',c.nodata_percent+'%'],['Missing',c.missing],['Std dev',Number.isFinite(c.stddev)?c.stddev.toFixed(2):'—']].map(([k,v])=>`<div><small>${k}</small><b>${v}</b></div>`).join('')}</div>`
}
export function rainfallPanel(result){
 if(!result)return panel('Monthly rainfall',empty('No verified rainfall preview. Check the product registry and input registration.'))
 const {metadata:m,preview:v}=result
 const values=v.cells.map(c=>c[2]).filter(Number.isFinite)
 const counts=Array(7).fill(0)
 const low=v.minimum,high=v.maximum
 for(const x of values)counts[bin(x,low,high)]++
 const peak=Math.max(...counts)
 const chart=counts.map((n,i)=>`<div><b>${n}</b><svg viewBox="0 0 40 80" preserveAspectRatio="none" aria-hidden="true"><rect width="40" height="${80*n/peak}" y="${80-80*n/peak}" rx="3" fill="${shades[i]}"/></svg></div>`).join('')
 return panel('Monthly rainfall',`<small class="kicker">CHIRPS v3 · ${esc(m.aoi.name)} · ${esc(m.crs)}</small>${rainFacts(m)}
 <h3>Native cells by map colour</h3>
 ${peak?`<div class="histogram" role="img" aria-label="Cells from lowest to highest rainfall: ${counts.join(', ')}">${chart}</div><div class="axis"><span>${low.toFixed(2)}</span><span>${esc(m.units)}</span><span>${high.toFixed(2)}</span></div>`:empty('No valid cells')}
 <p>One month of accumulation. Each native cell centre inside Swat has equal weight.</p>
 <button class="text" data-report="${esc(m.job)}">${esc(m.job)} ↗</button>`,badge(m.validation))
}
function bin(value,lo,hi){
 return hi===lo?3:Math.max(0,Math.min(6,Math.round(6*(value-lo)/(hi-lo))))
}
export function layers(catalog,swat=true){
 if(!swat)return empty('Environmental products are scoped to Swat. Switch areas to inspect them.')
 if(!catalog)return empty('Product verification unavailable. Refresh to retry.')
 return Object.entries(names).map(([key,title])=>{
   const products=catalog.products.filter(p=>p.layer===key)
   if(!products.length)return `<label class="absent"><input type="checkbox" disabled> ${title} · unavailable<small>${requirements[key]}</small></label>`
   return `<div class="overlay" data-layer="${key}">
    <label><input type="checkbox" class="show" ${key==='rainfall'?'checked':''}> ${title}</label>
    <select aria-label="${title} product">${products.map(p=>`<option value="${esc(p.id)}">${esc(p.month||p.generated.slice(0,10))} · ${esc(p.job)}</option>`).join('')}</select>
    <label>Opacity <output>85%</output><input type="range" min="0" max="100" value="85"></label>
    <div role="status" class="key"></div></div>`
 }).join('')+(catalog.issues.length?details({withheld:catalog.issues}):'')+
 '<p>Only verified products can be selected. District citations without documented coordinates remain in Historical Evidence.</p>'
}

export function productSummary(catalog){
 if(!catalog)return empty('Product registry unavailable.')
 return panel('Verified map products',catalog.layers.map(l=>row(`${names[l.layer]} <small>Requires ${esc(l.requires)} · ${esc(l.units)}</small>`,badge(l.status))).join('')+
  (catalog.products.length?catalog.products.map(p=>`<details><summary>${esc(p.id)}</summary>${details(p)}<button class="compact" data-check="${esc(p.id)}">Verify product</button></details>`).join(''):
   empty('No verified spatial products. Check input registration, coverage and stage reports.'))+
  details({withheld:catalog.issues}),'<a href="#map">Explore map →</a>')
}

export function graphics(view,point,layer){
 const palette=layer==='aspect'?directions:shades
 if(view.type==='points'||view.type==='lines'){
   const shape=view.coordinates.map(coords=>{
     const points=coords.map(point)
     if(view.type==='points'){
       const [x,y]=points[0]
       return `<circle cx="${x}" cy="${y}" r="5" fill="#ffcb66" stroke="#122030"/>`
     }
     return `<path d="M${points.join('L')}" stroke="#55eaff" stroke-width="2" vector-effect="non-scaling-stroke" fill="none"/>`
   }).join('')
   return {shape,legend:view.type==='points'?'Amber · documented locations':'Cyan · clipped river segments'}
 }
 const bins=palette.map(()=>'')
 const [lo,hi]=layer==='aspect'?[0,360]:[view.minimum,view.maximum]
 function cell(x,y,right,bottom,value){
   if(value===null)return
   if(!Number.isFinite(value))throw Error('INVALID_PREVIEW')
   const idx=bin(value,lo,hi)
   const [a,b]=point([x,y]),[c,d]=point([right,bottom])
   bins[idx]+=`M${a} ${b}H${c}V${d}H${a}Z`
 }
 if(view.type==='cells'){
   const half=view.step/2
   for(const [x,y,v] of view.cells)cell(x-half,y+half,x+half,y-half,v)
 }else if(view.type==='grid'){
   const [w,s,e,n]=view.bounds,dx=(e-w)/view.width,dy=(n-s)/view.height
   view.values.forEach((r,i)=>r.forEach((v,j)=>cell(w+j*dx,n-i*dy,w+(j+1)*dx,n-(i+1)*dy,v)))
 }else throw Error('INVALID_PREVIEW')
 const shape=bins.map((d,i)=>d?`<path fill="${palette[i]}" d="${d}"/>`:'').join('')
 const legend=`<div class="scale"><span>${+lo.toPrecision(4)}</span>${(lo===hi?[palette[3]]:palette).map(c=>`<i style="background:${c}"></i>`).join('')}<span>${+hi.toPrecision(4)}</span></div>
 <small>${view.type==='cells'?'Native cell centres':'Display sample'} · NoData transparent</small>`
 return {shape,legend}
}

export function bindLayers(group,point,catalog,rain){
 if(rain){
   const {shape,legend}=graphics(rain.preview,point,'rainfall')
   group.innerHTML=shape
   group.setAttribute('opacity','.90')
   const key=document.querySelector('#overviewKey')
   if(key)key.innerHTML=legend
 }
 for(const control of document.querySelectorAll('.overlay')){
   const key=control.dataset.layer
   const target=document.createElementNS('http://www.w3.org/2000/svg','g')
   group.append(target)
   const check=control.querySelector('.show'),selector=control.querySelector('select')
   const output=control.querySelector('.key'),opacity=control.querySelector('[type=range]')
   opacity.oninput=()=>{
     target.setAttribute('opacity',Number(opacity.value)/100)
     control.querySelector('output').textContent=opacity.value+'%'
   }
   opacity.oninput()
   let generation=0
   check.onchange=selector.onchange=async()=>{
     const ticket=++generation
     target.replaceChildren()
     output.replaceChildren()
     if(!check.checked)return
     output.textContent='Verifying product…'
     try{
       const id=selector.value
       const result=await api.preview(id)
       if(ticket!==generation||!control.isConnected)return
       const {metadata:m,preview}=checkedPreview(catalog.products.find(p=>p.id===id),result)
       const {shape,legend}=graphics(preview,point,key)
       if(!shape)throw Error('EMPTY_PREVIEW')
       target.innerHTML=shape
       output.innerHTML=`${legend}<strong>${esc(m.units)}</strong> · ${esc(m.crs)}
       ${badge(m.validation)}${key==='rainfall'?rainFacts(m):''}<details><summary>Source, checksums & coverage</summary>${details(m)}</details>`
     }catch(e){
       if(ticket!==generation)return
       target.replaceChildren()
       check.checked=false
       output.textContent='Layer withheld · '+e.message
     }
   }
   if(check.checked)check.onchange()
 }
}
