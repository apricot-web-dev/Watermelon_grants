import {readSite} from '../../../lib/reader.mjs'
import {detect,labels,programs,rank} from '../../../lib/match.mjs'
export const runtime='nodejs'
export const maxDuration=30
const reply=(body,status=200)=>Response.json(body,{status,headers:{'Cache-Control':'private, no-store'}})
export async function POST(req){
 if(!req.headers.get('content-type')?.startsWith('application/json')||req.headers.get('sec-fetch-site')==='cross-site')return reply({},403)
 if(Number(req.headers.get('content-length'))>120000)return reply({},413)
 let text,keys
 try{
  const d=await req.json()
  text=d.url?await readSite(d.url.trim()):(d.text||'').trim().slice(0,18000)
  if(!text)throw Error()
  keys=Array.isArray(d.topics)?Object.keys(labels).filter(k=>d.topics.includes(k)):detect(text.slice(0,2200))
  if(!keys.length&&!d.topics)keys=detect(text)
 }catch{return reply({error:'Could not read this project. Check the public URL or paste a description.'},400)}
 try{
  return reply({text,keys,labels,results:rank(await programs(keys),keys,new Date().toISOString().slice(0,10))})
 }catch{return reply({error:'The funding catalog is temporarily unavailable. Please retry.'},503)}
}
