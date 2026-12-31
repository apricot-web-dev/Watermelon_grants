import {lookup} from 'node:dns/promises'
import https from 'node:https'
import http from 'node:http'
import ipaddr from 'ipaddr.js'
import {Parser} from 'htmlparser2'

export function publicUrl(input){
 const u=new URL(input)
 if(!['http:','https:'].includes(u.protocol)||u.username||u.password||u.port||
 !/^[a-z0-9.-]+$/.test(u.hostname)||!u.hostname.includes('.')||u.href.length>2048)throw Error()
 return u
}
export function publicIP(ip){
 const addr=ipaddr.parse(ip)
 return addr.kind()==='ipv4'&&addr.range()==='unicast'
}
function extract(html){
 let skip=0,about='',meta='',parts=[]
 const ignore=new Set(['style','script','nav','footer','template','svg','noscript'])
 const parser=new Parser({
  onopentag(name,a){
   if(ignore.has(name))skip++
   if(name==='meta'&&a.name==='description')meta=a.content||''
   if(name==='a'&&/\/(about(-us)?|mission|our-work)\/?$/i.test(a.href||''))about=a.href
  },
  onclosetag(name){if(ignore.has(name))skip--},
  ontext(value){if(!skip)parts.push(value)}
 })
 parser.end(html)
 return {text:[meta,...parts].join(' ').replace(/\s+/g,' ').trim().slice(0,8500),about}
}
async function download(input,signal,host){
 for(let n=0;n<5;n++){
  const url=publicUrl(input)
  if(host&&url.hostname!==host)throw Error()
  const ips=await lookup(url.hostname,{family:4,all:true})
  if(!ips.length||ips.some(i=>!publicIP(i.address)))throw Error()
  const client=url.protocol==='https:'?https:http
  const res=await new Promise((resolve,reject)=>{
   client.get(url,{signal,agent:false,family:4,lookup:(_,opts,cb)=>cb(null,ips[0].address,4),
    headers:{'User-Agent':'WatermelonGrants/1.0 project reader',Accept:'text/html,text/plain'}},resolve).on('error',reject)
  })
  if([301,302,303,307,308].includes(res.statusCode)&&res.headers.location){
   res.destroy();input=new URL(res.headers.location,url);continue
  }
  if(res.statusCode!==200||! /^(text\/(html|plain)|application\/xhtml\+xml)\b/i.test(res.headers['content-type']||'')){
   res.destroy();throw Error()
  }
  let size=0
  const chunks=[]
  for await(const chunk of res){size+=chunk.length;if(size>1500000)break;chunks.push(chunk)}
  return {...extract(Buffer.concat(chunks).toString()),url}
 }
 throw Error()
}
export async function readSite(input){
 const signal=AbortSignal.timeout(12000)
 const page=await download(input.includes('://')?input:'https://'+input,signal)
 let text=page.text
 if(page.about&&text.length<4500&&page.url.pathname==='/'){
  try{
   const about=await download(new URL(page.about,page.url),signal,page.url.hostname)
   if(about.text!==text)text+='\n'+about.text
  }catch{/* Keep the homepage if the optional About page is unavailable. */}
 }
 if(text.length<65||/just a moment|verify you are human|enable javascript to run/i.test(text.slice(0,200)))throw Error()
 return text
}
