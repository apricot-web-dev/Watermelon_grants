import catalog from './catalog.json' with {type:'json'}
import {neon} from '@neondatabase/serverless'
export const labels=catalog.labels
const order=['Palestine','MENA','Global / international']
export function detect(text){
 const hay=' '+text.toLowerCase().replace(/[\u064b-\u065f\u0640]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim()+' '
 return Object.keys(labels).filter(key=>catalog.dictionary[key].some(term=>hay.includes(term)))
}
export async function programs(keys){
 const url=process.env.DATABASE_URL||process.env.POSTGRES_URL
 if(!url)return catalog.rows
 const sql=neon(url)
 const rows=await sql`SELECT program FROM watermelon_matches_v1 WHERE version=${catalog.version}
  AND (program->>'kind'='Fellowship' OR (program->'topics') ?| ARRAY(SELECT jsonb_array_elements_text(${JSON.stringify(keys)}::jsonb))) ORDER BY position`
 if(!rows.length)throw Error('Missing catalog')
 return rows.map(r=>r.program)
}
export function rank(rows,selected,today){
 const shared=keys=>(keys||[]).filter(k=>selected.includes(k))
 const ranked=[]
 for(const row of rows){
  if(!order.includes(row.region)||row.deadline&&row.deadline<today||!/^https:\/\//.test(row.url))continue
  const fellowship=row.kind==='Fellowship',past=row.kind==='Historical lead'
  const overlap=shared(row.topics)
  if(!fellowship&&!overlap.length)continue
  if(row.ein==='651270242'&&!selected.includes('children'))continue
  const stale=!past&&((row.review&&today>=row.review)||(row.until&&today>row.until))
  let gift=row.gift
  if(row.awards){
   const best=row.awards.filter(a=>shared(a.topics).some(k=>overlap.includes(k)))
    .sort((a,b)=>shared(b.topics).length-shared(a.topics).length||b.year.localeCompare(a.year))[0]
   gift=best?.text
  }
  let score=fellowship?row.priority+(overlap.length?3:0):row.deadline?20:row.kind==='Funder'?8+overlap.length:row.kind==='Watchlist'?-4:4
  if(past)score=-40+Math.min(3,overlap.length)+Math.min(2,shared(row.explicit).length)*2+(overlap.includes('employment')?4:0)+(row.topics.includes('displacement')&&selected.includes('employment')?2:0)
  const {region,kind,name,url,support,fit,checked,stages,ein,deadline}=row
  ranked.push({region,kind,name,url,support,fit:stale&&kind==='Funder'?'Previous assessment is due for review.':fit,checked,stages,ein,deadline,gift,overlap,
   route:stale?'Recheck availability':row.route,next:stale?'Verify the latest intake on the program website.':row.next,score:stale?-8:score})
 }
 const seen=new Set(),counts={}
 return ranked.sort((a,b)=>order.indexOf(a.region)-order.indexOf(b.region)||b.score-a.score).filter(r=>{
  if(r.ein&&seen.has(r.ein))return false
  if(r.kind==='Historical lead'&&(counts[r.region]=(counts[r.region]||0)+1)>6)return false
  if(r.ein)seen.add(r.ein)
  return true
 })
}
