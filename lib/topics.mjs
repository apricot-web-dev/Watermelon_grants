import fs from 'node:fs'
import {parse} from 'csv-parse/sync'
const rules=parse(fs.readFileSync('causes.tsv'),{delimiter:'\t'}).filter(([key])=>key!=='palestine')
export const labels=Object.fromEntries(rules.map(([key,label])=>[key,label]))
labels.employment='Hiring & job placement'
const extras={
 employment:'hire|hiring|hires|jobs|job|jobseekers|job placement|recruiting|recruitment|career pathways|remote work|employment|workforce|livelihoods|فرص العمل|توظيف',
 technology:'tech for palestine|developers|apps|app|coders',
 enterprise:'incubator|founders|startup|startups|founder',
 ai:'ai|llm|llms',data:'visualizing palestine|infographics|datasets|data visualizations',
 'digital-rights':'7amleh',rights:'7amleh|palestine legal|digital rights',legal:'palestine legal',
 advocacy:'tech for palestine|visualizing palestine|bds|divest|boycotting',
 accountability:'bds|divest|boycotting',media:'visualizing palestine'
}
const normalize=s=>' '+s.toLowerCase().replace(/[\u064b-\u065f\u0640]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim()+' '
export const dictionary=Object.fromEntries([...rules,['employment','','']].map(([key,,phrases])=>[key,[phrases,extras[key]].filter(Boolean).join('|').split('|').filter(Boolean).map(normalize)]))
export function topics(text,dict=dictionary){
 const hay=normalize(text)
 return Object.keys(dict).filter(key=>dict[key].some(term=>hay.includes(term)))
}
