import {esc,icon,empty,details,panel,badge} from './ui.mjs'
import {layers,bindLayers} from './layers.mjs'

export function canvas(g){
 if(!g?.geometry)return empty('Verified AOI geometry unavailable. Check the boundary source and refresh.')
 return `<div class="canvas" tabindex="0" aria-label="Map of ${esc(g.name)}. Arrow keys pan, plus and minus zoom, Home resets.">
 <svg class="atlas" aria-label="Provisional 2019 district context" role="img"></svg>
 <div class="tools"><button data-map="plus" aria-label="Zoom in">+</button><button data-map="minus" aria-label="Zoom out">−</button><button data-map="reset" aria-label="Fit to area">${icon('focus')}</button></div>
 <div class="compass">N<br>▲</div><div class="legend"><i></i>${esc(g.name)} · ${g.provisional?'Provisional administrative boundary — 2019':'Development extent'}</div>
 <small class="credit">geoBoundaries / Wikipedia · 2019</small></div>`
}

export function mapPage(g,cov,aois,key,catalog){
 return `<div class="maplayout">${canvas(g)}<div>
 ${panel('Area of interest',`<label>Map selection<select id="aoi">${Object.entries(aois).map(([k,a])=>`<option value="${esc(k)}" ${k===key?'selected':''}>${esc(a.name)}</option>`).join('')}</select></label>
 <details><summary>Geography & provenance</summary>${g?details({crs:g.crs,'area_km²':g.area_km2.toFixed(2),bounds_W_S_E_N:g.bounds.map(n=>n.toFixed(4)).join(', '),source:g.provisional?'geoBoundaries 2019 · provisional':'Configured bbox',sha256:g.sha256}):''}</details>`)}
 ${panel('Map layers',`<label><input type="checkbox" id="boundary" ${g?'checked':'disabled'}> Selected area</label><label><input type="checkbox" id="districts" ${g?.districts?.length?'checked':'disabled'}> District context</label>
 ${layers(g&&catalog,key==='swat')}`)}
 ${panel('Elevation evidence',cov?details({valid_posts_pct:cov.elevation_posts.percent??'Unmeasured',nominal_only:cov.nominal,missing_tiles:cov.missing_or_invalid_tiles}):badge('UNAVAILABLE'))}</div></div>`
}

export function mountMap(g,catalog,rain){
 const box=document.querySelector('.canvas')
 if(!box||!g)return
 const svg=box.querySelector('svg')
 const [w,s,e,n]=g.bounds, mid=(s+n)/2, scale=Math.cos(mid*Math.PI/180)
 const point=([lon,lat])=>[((lon-(w+e)/2)*scale*1000).toFixed(2),((mid-lat)*1000).toFixed(2)]
 const path=geom=>(geom.type==='Polygon'?[geom.coordinates]:geom.coordinates).flatMap(poly=>poly.map(r=>'M'+r.map(point).join('L')+'Z')).join('')
 const nearby=g.districts.filter(d=>d.name!==g.name)
 svg.innerHTML=`<defs><pattern id="mesh" width="9" height="9" patternUnits="userSpaceOnUse"><path d="M0 9L9 0" stroke="#21e1f5" opacity=".2"/></pattern></defs>
 <g id="context">${g.districts.map((d,i)=>`<path class="edge" fill="${['#122b40','#112639','#102235','#10293b'][i%4]}" d="${path(d.geometry)}"/>`).join('')}</g>
 <g id="grid"></g><clipPath id="aoi-clip"><path clip-rule="evenodd" d="${path(g.geometry)}"/></clipPath>
 <g id="shape"><path d="${path(g.geometry)}" fill="#04d8ed42" class="border"/><path fill="url(#mesh)" d="${path(g.geometry)}"/></g>
 <g id="overlays" clip-path="url(#aoi-clip)"></g><g id="names"></g>`
 bindLayers(svg.querySelector('#overlays'),point,catalog,rain)
 let x=0,y=0,z=1,width,height,drag
 function draw(){
   const ratio=box.clientWidth/box.clientHeight
   height=Math.max((n-s)*1000,(e-w)*1000*scale/ratio)*1.38/z
   width=height*ratio
   svg.setAttribute('viewBox', [x-width/2,y-height/2+height*0.048,width,height].join(' '))
   const px=height/box.clientHeight
   const grid=[]
   for(let i=-18;i<=18;i++){
     const [a,b]=point([Math.round(w)+i*.25,Math.round(mid)+i*.25])
     grid.push(`M${a} -5000v10000 M-7000 ${b}h14000`)
   }
   svg.querySelector('#grid').innerHTML=`<path d="${grid.join(' ')}" stroke="#77acc4" stroke-opacity=".15" stroke-width="${px*.7}"/>`
   const taken=[[0,0]]
   const labels=[]
   if(document.querySelector('#districts')?.checked!==false)for(const d of nearby){
     const [a,b]=point(d.label).map(Number)
     if(a-x>width/2-88*px && b-y<145*px-height/2)continue
     if(b-y>height/2-76*px && a-x<320*px-width/2)continue
     if(Math.abs(a-x)+32*px>width/2||Math.abs(b-y)+18*px>height/2)continue
     if(taken.some(([u,v])=>Math.abs(a-u)<90*px&&Math.abs(b-v)<32*px))continue
     taken.push([a,b])
     labels.push(`<text x="${a}" y="${b}" font-size="${11*px}">${esc(d.name)}</text>`)
   }
   if(document.querySelector('#boundary')?.checked!==false)labels.push(`<text font-size="${14*px}" fill="#e3ffff" font-weight="700">${esc(g.name.toUpperCase())}</text>`)
   svg.querySelector('#names').innerHTML=labels.join('')
 }
 function move(key){
   if(key==='reset'){x=y=0;z=1}
   if(key==='plus'||key==='minus')z=Math.min(24,Math.max(.6,z*(key==='plus'?1.35:1/1.35)))
   if(key==='ArrowLeft')x-=width*.12
   if(key==='ArrowRight')x+=width*.12
   if(key==='ArrowDown')y+=height*.12
   if(key==='ArrowUp')y-=height*.12
   draw()
 }
 box.querySelectorAll('button').forEach(b=>b.onclick=()=>move(b.dataset.map))
 box.onkeydown=ev=>{
   const k=({'+':'plus','=':'plus','-':'minus',Home:'reset'})[ev.key]||ev.key
   if(k.startsWith('Arrow')||['plus','minus','reset'].includes(k)){ev.preventDefault();move(k)}
 }
 svg.onpointerdown=ev=>{svg.setPointerCapture(ev.pointerId);drag=[ev.clientX,ev.clientY,x,y]}
 let frame
 svg.onpointermove=ev=>{
   if(!drag)return
   x=drag[2]-(ev.clientX-drag[0])*width/box.clientWidth
   y=drag[3]-(ev.clientY-drag[1])*height/box.clientHeight
   if(!frame)frame=requestAnimationFrame(()=>{frame=null;draw()})
 }
 svg.onlostpointercapture=()=>drag=null
 for(const [id,group] of [['boundary','shape'],['districts','context']]){
   const input=document.getElementById(id)
   if(input)input.onchange=()=>{svg.querySelector('#'+group).style.display=input.checked?'':'none';draw()}
 }
 const observer=new ResizeObserver(draw)
 observer.observe(box)
 draw()
 return ()=>{observer.disconnect();cancelAnimationFrame(frame)}
}
