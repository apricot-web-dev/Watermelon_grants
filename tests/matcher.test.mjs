import {test} from 'node:test'
import assert from 'node:assert/strict'
import {detect,programs,rank} from '../lib/match.mjs'
import {publicIP,publicUrl} from '../lib/reader.mjs'
import catalog from '../lib/catalog.json' with {type:'json'}
test('reader rejects non-public addresses and credential-bearing URLs',()=>{
 for(const address of ['127.0.0.1','10.0.0.1','169.254.169.254','192.168.0.1','::1','100.64.0.1'])assert(!publicIP(address))
 for(const input of ['file:///etc/passwd','http://user:pass@example.com','http://example.com:8080'])assert.throws(()=>publicUrl(input))
})
test('Apricot gets all three regions in one ranked list',()=>{
 const keys=detect('Apricot connects startups with MENA talent. Hire candidates for software jobs.')
 const rows=rank(catalog.rows,keys,'2026-12-31')
 assert(keys.includes('employment'))
 assert(!keys.includes('displacement'))
 assert.deepEqual([...new Set(rows.map(r=>r.region))],['Palestine','MENA','Global / international'])
 assert(rows.some(r=>r.name.includes('Alfanar')))
 assert(rows.some(r=>r.kind==='Fellowship'))
 assert(!rows.some(r=>r.ein==='363330462'))
 assert(!rank(catalog.rows,keys,'2027-01-23').some(r=>r.name.includes('Alfanar')))
})
test('reviewed program guidance can match even without topical award descriptions',()=>{
 const rows=rank(catalog.rows,detect('Palestinian youth arts'),'2026-12-31')
 assert(rows.some(r=>r.name.includes('Hishmeh')))
})
