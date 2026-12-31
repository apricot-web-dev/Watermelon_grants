const assert=require('assert'),fs=require('fs'),nodes={};
function el(){return {value:'',setAttribute(){},children:[],append(e){this.children.push(e)},replaceChildren(){this.children=[]},scrollIntoView(){}}}
global.document={getElementById:id=>nodes[id]??=el(),createElement:el};
const code=fs.readFileSync('match.html','utf8').split('<script>')[1].split('</script>')[0];
eval(code+`
const selected=new Set(['employment']);
assert(relatedRows(selected,'2026-12-31').some(f=>f.name.includes('Alfanar')));
assert(!relatedRows(selected,'2027-01-23').some(f=>f.name.includes('Alfanar')));
assert(!wider.some(f=>f.ein==='363330462'));
assert(!wider.some(f=>f.region==='MENA'&&/Lebanon County/i.test(f.purpose)));
$('description').value='Apricot connects startups with top talent from the MENA region including Palestine. Hire Candidates in less than a week.';
global.fetch=async()=>({ok:true,json:async()=>({text:$('description').value,topics:['technology','enterprise'],labels:{technology:'Technology',enterprise:'Enterprise'},matches:[]})});
run('manual').then(()=>{
 assert(chosen.has('employment'));
 assert(!chosen.has('displacement'));
 const cards=$('list').children;
 const regions=cards.map(c=>['Palestine','MENA','US only','Global / international'].indexOf(c.children[0].textContent));
 assert.deepEqual(regions,[...regions].sort((a,b)=>a-b));
 assert(regions.includes(0)&&regions.includes(1)&&regions.includes(3));
 for(const type of ['Fellowship','Historical lead','Partnership'])assert(cards.some(c=>c.children[1].textContent===type));
 console.log("Wider matches OK")
})`);
