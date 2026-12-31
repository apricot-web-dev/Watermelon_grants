const assert=require('assert'),fs=require('fs'),nodes={};
function el(){return {value:'',setAttribute(){},children:[],append(e){this.children.push(e)},replaceChildren(){this.children=[]},scrollIntoView(){}}}
global.document={getElementById:id=>nodes[id]??=el(),createElement:el};
eval(fs.readFileSync('match.html','utf8').split('<script>')[1].split('</script>')[0]+
`
assert.equal($('list').children.length,fellowships.filter(f=>f.region!=='US only').length);
$('stage').value='idea';$('stage').onchange();
assert.equal($('list').children.length,fellowships.filter(f=>f.stages.includes('idea')&&f.region!=='US only').length);
assert(!fellowshipRows('idea',chosen,'2026-12-31').some(x=>x.name.includes('ROOT')));
assert(fellowshipRows('pilot',chosen,'2026-12-31').some(f=>f.name.includes('ROOT')));
assert(fellowshipRows('',chosen,'9999-12-31').every(x=>x.route.includes('Recheck')));
assert(fellowshipRows('',new Set(['technology']),'2026-12-31').find(x=>x.name.includes('Mozilla')).overlap.length);
$('stage').value='';
$('description').value='Tech project';
global.fetch=async()=>({ok:true,json:async()=>({text:'Tech project',topics:['technology'],labels:{technology:'Technology'},matches:[]})});
run('manual').then(()=>{
 assert.equal($('results').hidden,false);
 assert.equal($('list').children.filter(c=>c.children[1].textContent==='Fellowship').length,fellowships.filter(f=>f.region!=='US only').length);
 assert($('list').children.some(c=>c.children.some(n=>n.textContent.includes('Technology'))));
 assert($('list').children.every(c=>c.children.length>2));
 console.log('Unified list, stage filters and automatic project results OK')
})`);
