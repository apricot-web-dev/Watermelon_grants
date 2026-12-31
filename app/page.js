import Matcher from './matcher'
import {programs,rank} from '../lib/match.mjs'
export const dynamic='force-dynamic'
export default async function Home(){
 let initial=[]
 try{initial=rank(await programs([]),[],new Date().toISOString().slice(0,10))}catch{ /* Search can retry a cold database. */ }
 return <Matcher initial={initial}/>
}
