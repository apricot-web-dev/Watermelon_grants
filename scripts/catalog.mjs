import fs from 'node:fs'
import {createHash} from 'node:crypto'
import {parse} from 'csv-parse/sync'
import {topics,labels,dictionary} from '../lib/topics.mjs'
const csv=file=>parse(fs.readFileSync(file+'.csv'),{columns:true,bom:true,skip_empty_lines:true})
const json=file=>JSON.parse(fs.readFileSync(file+'.json'))
const exclude=new Set(['363330462','521166432','222600747','943368338','363917968','366108293','872690479','256874818'])
const focus={'651270242':['arts'],'363820887':['rights','advocacy','legal','digital-rights'],'331033952':['rights','advocacy','legal','accountability']}
const unique=xs=>[...new Set(xs)].filter(k=>Object.hasOwn(labels,k))
const gifts=new Map()
for(const r of csv('palestine-review')){
 if(r.relevance!=='direct'||/palestine senior citizen|^nablus (town )?inc$/i.test(r.recipient+' '+r.purpose)||/^nablus (town )?inc$/i.test(r.recipient))continue
 const keys=unique([...r.tags.split('|'),...topics(r.recipient)])
 if(!keys.length)continue
 if(!gifts.has(r.ein))gifts.set(r.ein,[])
 gifts.get(r.ein).push({topics:keys,year:r.period.slice(0,4),text:[r.recipient,r.period.slice(0,4),r.purpose.slice(0,210)].join(' · ')})
}
const rows=[]
for(const f of csv('research-directory')){
 const {ein,action,organization:name,access_screen:access}=f
 if(exclude.has(ein))continue
 const lead=['Unreviewed','Research'].includes(action)
 if(lead&&(!['Filing instructions to verify','Website route to verify','Access unknown','Check program fit'].includes(access)||/give lively|donors network|charitable gift fund|neo philanthropy/i.test(name)))continue
 if(!lead&&(!['Open','Monitor','Inquire'].includes(action)||!f.verified_source))continue
 const awards=gifts.get(ein)||[]
 if(lead&&!awards.length)continue
 const keys=focus[ein]||unique([...awards.flatMap(a=>a.topics),...lead?[]:topics(f.finding)])
 if(!keys.length)continue
 rows.push({ein,name,region:'Palestine',kind:lead?'Historical lead':'Funder',route:lead?'':action,topics:keys,awards,
 fit:lead?'Application access unconfirmed. '+access+'.':f.finding,checked:f.checked,review:f.next_review,deadline:f.deadline,
 url:f.verified_source||'https://projects.propublica.org/nonprofits/organizations/'+ein})
}
for(const r of csv('wider-funding-history')){
 if(r.ein==='363330462'||/new lebanon|lebanon county/i.test(r.purpose))continue
 rows.push({...r,topics:unique(r.topics.split('|')),explicit:r.explicit.split('|'),kind:'Historical lead',gift:[r.recipient,r.year,r.purpose].join(' · ')})
}
rows.push(...json('related'),...json('fellowships').map(f=>({...f,kind:'Fellowship'})))
const version=createHash('sha256').update(JSON.stringify(rows)).digest('hex').slice(0,24)
fs.writeFileSync('lib/catalog.json',JSON.stringify({version,rows,labels,dictionary}))
console.log('Prepared',rows.length,'matcher records')
