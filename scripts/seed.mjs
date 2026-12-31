import {neon} from '@neondatabase/serverless'
import fs from 'node:fs'
const url=process.env.DATABASE_URL||process.env.POSTGRES_URL
if(!url){
 if(process.env.VERCEL_ENV==='production'||process.env.npm_lifecycle_event==='seed')throw Error('Missing DATABASE_URL')
 console.log('Using local catalog')
}else{
 const {version,rows}=JSON.parse(fs.readFileSync('lib/catalog.json'))
 const sql=neon(url)
 try{
  await sql`CREATE TABLE IF NOT EXISTS watermelon_matches_v1 (
   version text NOT NULL, position int NOT NULL, program jsonb NOT NULL, PRIMARY KEY(version,position))`
  await sql`ALTER TABLE watermelon_matches_v1 ENABLE ROW LEVEL SECURITY`
  for(let i=0;i<rows.length;i+=250){
   await sql`INSERT INTO watermelon_matches_v1(version,position,program)
     SELECT ${version}, ${i}::int + ord, value FROM jsonb_array_elements(${JSON.stringify(rows.slice(i,i+250))}::jsonb)
     WITH ORDINALITY AS t(value,ord) ON CONFLICT DO NOTHING`
  }
  const [r]=await sql`SELECT count(*)::int AS n FROM watermelon_matches_v1 WHERE version=${version}`
  if(r.n!==rows.length)throw Error()
  console.log('Verified Neon catalog',r.n)
 }catch(err){console.error('Neon catalog import failed',err.code||'check connection and table permissions');process.exitCode=1}
}
