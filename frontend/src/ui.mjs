export const nav={
  overview:['Overview','M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z'],
  monitor:['Command Center','M2 12h5l3-9 4 18 3-9h5'],
  map:['Geospatial Map','M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15'],
  datasets:['Dataset Center','M3 6a9 3.5 0 1 0 18 0a9 3.5 0 1 0-18 0v12a9 3.5 0 0 0 18 0V6 M3 12a9 3.5 0 0 0 18 0'],
  evidence:['Historical Evidence','M3 11a9 9 0 1 1 2 7 M3 5v6h6 M12 7v6l4 2'],
  analysis:['Analysis Center','M3 3v18h18 M7 16v-4 M12 16V5 M17 16V9'],
  assessment:['Assessment Center','M12 2l9 4v6q0 6-9 10Q3 18 3 12V6z M8 12l3 3 5-6'],
  ml:['ML Research','M3 3v18h18M6 15l4-6 4 3 5-8M6 18h14'],
  jobs:['Workflow Monitor','M3 3h6v6H3z M15 15h6v6h-6z M9 6h6q3 0 3 3v6 M6 9v6q0 3 3 3h6'],
  reports:['Reports Center','M5 2h10l5 5v15H5z M14 2v6h6 M9 12h7 M9 16h5'],
  about:['About Project','M12 3a9 9 0 1 1 0 18a9 9 0 1 1 0-18 M12 11v5 M12 7v.5']
}
const paths={
  wave:'M2 7q3-4 7 0t7 0 6 0 M2 12q3-4 7 0t7 0 6 0 M2 17q3-4 7 0t7 0 6 0',
  menu:'M3 5h18M3 12h18M3 19h18',refresh:'M20 11A8 8 0 1 0 19 17 M20 4v7h-7',
  pin:'M12 22Q4 13 4 10a8 8 0 1 1 16 0q0 3-8 12 M12 7a3 3 0 1 0 0 6a3 3 0 1 0 0-6',
  pulse:'M2 12h5l3-9 4 18 3-9h5',alert:'M12 3L2 21h20z M12 9v5 M12 17v.5',
  rain:'M5 14a4 4 0 0 1 0-8a6 6 0 0 1 11 1a4 4 0 0 1 2 8 M9 13l-2 5 M14 13l-3 8 M18 17l-1 3',
  peak:'M2 20L10 4l5 9 3-5 5 12z M7 10l3 2 3-2',arrow:'M4 12h16m-6-6 6 6-6 6',
  focus:'M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6 M9 12h6 M12 9v6'
}
export const icon=k=>`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${nav[k]?.[1]||paths[k]}"/></svg>`
export const esc=s=>String(s??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
export const label=s=>esc(s).replaceAll('_',' ').toLowerCase().replace(/^./,c=>c.toUpperCase())
export const badge=s=>{
 const tone=/^(OK|OPERATIONAL|VERIFIED|READY|READY_FOR_ANALYSIS|VALID|PASS|COMPLETE|AVAILABLE|REGISTERED|SCREENED)$/.test(s)?'green':
 /FAIL|INVALID|ERROR|INTERRUPTED/.test(s)?'red':/UNAVAILABLE|BLOCKED|MISSING|NOT_|WARNING|PARTIAL|INCOMPLETE|REQUIRED/.test(s)?'amber':'cyan'
 return `<span class="badge ${tone}">${label(s||'Unknown')}</span>`
}
export const metric=(name,val,i,tone='cyan')=>`<div class="metric"><span class="square ${tone}">${icon(i)}</span><small>${esc(name)}</small><strong class="${tone}">${esc(val)}</strong></div>`
export const panel=(title,body,action='')=>`<section><div class="bar"><h2>${esc(title)}</h2>${action}</div>${body}</section>`
export const empty=text=>`<p class="empty">${esc(text)}</p>`
export const link=(page,title)=>`<a href="#${page}">${esc(title)} ${icon('arrow')}</a>`
export const row=(name,value)=>`<div class="row"><span>${name}</span>${value}</div>`
export const table=(names,rows)=>rows.length?`<div class="scroll" tabindex="0" role="region" aria-label="Scrollable records"><table><thead><tr>${names.map(n=>`<th scope="col">${n}</th>`).join('')}</tr></thead><tbody>${rows.map(c=>`<tr>${c.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:empty('No matching records.')
export const time=s=>s?esc(new Date(s).toLocaleString()):'—'
export const details=o=>Object.entries(o||{}).map(([key,v])=>typeof v==='object'&&v?
 `<details><summary>${label(key)} · ${Object.keys(v).length}</summary>${details(v)}</details>`:
 row(label(key),`<b>${esc(v)}</b>`)).join('')
export const bars=(counts,unit)=>Object.keys(counts).length?Object.entries(counts).map(([k,v])=>
 `<div class="chart"><span>${label(k)}</span><meter aria-label="${label(k)}" min="0" max="${Math.max(1,...Object.values(counts))}" value="${v}"></meter><b>${v} ${unit}</b></div>`).join(''):empty('No observations in this selection.')
export function modal(title,html){
 const dialog=document.querySelector('dialog')
 dialog.setAttribute("aria-label",title)
 dialog.querySelector('article').innerHTML=`<h2>${esc(title)}</h2>${html}`
 if(!dialog.open)dialog.showModal()
 dialog.querySelector('#close').focus()
 dialog.scrollTop=0
}
let timer
export function toast(text){
 const el=document.querySelector('#toast')
 el.textContent=text
 clearTimeout(timer)
 timer=setTimeout(()=>el.textContent='',5000)
}
