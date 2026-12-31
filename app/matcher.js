'use client'
import {useState,useRef} from 'react'
const stages={'':'All fellowship stages',idea:'Idea',pilot:'Prototype',early:'First users',growth:'Growing'}
export default function Matcher({initial}){
 const [url,setUrl]=useState(''),[description,setDescription]=useState('')
 const [project,setProject]=useState(null),[editing,setEditing]=useState('')
 const [stage,setStage]=useState(''),[all,setAll]=useState(false)
 const [busy,setBusy]=useState(false),[error,setError]=useState('')
 const results=useRef(null)
 async function search(payload){
  setBusy(true);setError('')
  try{
   const response=await fetch('/api/match',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:AbortSignal.timeout(30000)})
   const data=await response.json()
   if(!response.ok){setError(data.error||'Please check the input and try again.');return}
   setEditing(data.text)
   setProject({...data,source:payload.topics?project.source:payload.url||'Project description',initial:payload.topics?project.initial:data.keys})
   if(!payload.topics){
    setAll(!data.keys.length)
    requestAnimationFrame(()=>results.current.scrollIntoView({behavior:'smooth'}))
   }
  }catch{setError('Unable to reach the matcher. Try again or paste a shorter description.')}
  finally{setBusy(false)}
 }
 const rows=(project?.results||initial).filter(r=>!stage||!r.stages||r.stages.includes(stage))
 return <>
<header><svg viewBox="0 0 60 36" aria-hidden="true"><path fill="#14644b" d="M0 3h60a30 30 0 0 1-60 0"/><path fill="#cce492" d="M5 3h50a25 25 0 0 1-50 0"/><path fill="#f75b64" d="M9 3h42a21 21 0 0 1-42 0"/><g fill="#153c32"><ellipse cx="20" cy="10" rx="1.6" ry="3"/><ellipse cx="30" cy="16" rx="1.6" ry="3"/><ellipse cx="40" cy="10" rx="1.6" ry="3"/></g></svg>Watermelon Grants<small>Project matcher</small></header>
<main><div className="kicker">For projects supporting Palestine</div>
<h1>Who could fund <em>your work?</em></h1>
<p>Find grants for your project and fellowships for you as a founder.</p>
<form onSubmit={e=>{e.preventDefault();search({url:url.trim()})}}><section>
<label htmlFor="url">Project website</label>
<div className="row"><input id="url" value={url} onChange={e=>setUrl(e.target.value)} required maxLength={1800} placeholder="yourproject.org"/>
<button id="go" disabled={busy}>{busy?'Matching…':'Find matches'}<svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M3 10h14m-6-6 6 6-6 6"/></svg></button></div>
<button className="link" type="button" disabled={busy} onClick={()=>{setUrl('techforpalestine.org');search({url:'techforpalestine.org'})}}>Try Tech for Palestine</button>
<textarea aria-label="Project description" rows={2} maxLength={15000} placeholder="Or paste your project description here" value={description} onChange={e=>setDescription(e.target.value)}/>
<button className="link" type="button" disabled={busy||!description.trim()} onClick={()=>search({text:description})}>Match this description</button>
</section></form>
<p className="hint">Use public URLs only. The matcher reads your website or description without saving it in the grant database.</p>
<div ref={results} id="results" aria-busy={busy}>
{error&&<p role="alert" id="status">{error}</p>}
{project&&<section>
<div className="kicker">{project.source}</div><h3>Project topics</h3>
<div id="chips">{[...new Set([...project.initial,...project.keys,...(all?Object.keys(project.labels):[])])].map(k=>{
 const on=project.keys.includes(k)
 return <button key={k} disabled={busy} className="chip" aria-pressed={on} onClick={()=>search({text:editing,topics:on?project.keys.filter(x=>x!==k):[...project.keys,k]})}>{on?'✓ ':'+ '}{project.labels[k]}</button>
})}</div>
<button className="link" onClick={()=>setAll(!all)}>{all?'Show fewer topics':'Show all topics'}</button>
<textarea aria-label="Review project text" rows={2} maxLength={18000} value={editing} onChange={e=>setEditing(e.target.value)}/>
<button className="link" disabled={busy||!editing.trim()} onClick={()=>search({text:editing})}>Detect topics again</button>
</section>}
<h2 aria-live="polite">{rows.length} {project?'results':'founder programs'}</h2>
{Object.entries(stages).map(([k,v])=><button className="chip" key={k} aria-pressed={stage===k} onClick={()=>setStage(k)}>{v}</button>)}
<p className="hint">{rows.filter(r=>r.stages).length} fellowships included. Region reflects program scope or past awards. Check eligibility before applying.</p>
<div id="list">{rows.map(r=><article key={r.name+r.url}>
<span className="badge">{r.region}</span><span className="badge">{r.kind}</span>
<span className="hint">{[r.route,r.deadline&&'Due '+r.deadline].filter(Boolean).join(' · ')}</span>
<h3>{r.name}</h3>{r.support&&<strong>{r.support}</strong>}
{r.overlap.length>0&&<div className="hint">{r.overlap.map(k=>project.labels[k]).join(' / ')}</div>}
{r.fit&&<p>{r.fit}</p>}{r.next&&<p>{r.next}</p>}
{r.gift&&<blockquote>Prior funding · {r.gift}</blockquote>}
<a href={r.url} target="_blank" rel="noreferrer">{r.ein?.startsWith('UK ')?'GrantNav · 360Giving · CC BY 4.0':r.kind==='Fellowship'?'View fellowship':r.kind==='Historical lead'?'Check funding history':'Check official guidance'} ↗</a>
{r.checked&&<small>Reviewed {r.checked}</small>}
</article>)}</div></div></main></>
}
