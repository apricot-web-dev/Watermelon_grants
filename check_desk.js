const fs=require('fs'),assert=require('assert'),nodes={};
global.document={getElementById:id=>nodes[id]??={value:id==='view'?'priority':'',add(){}}};
global.Option=function(){};
eval(fs.readFileSync('funders.html','utf8').split('<script>')[1].split('</script>')[0]);
let s=JSON.parse(fs.readFileSync('research-status.json'));
for(let [k,n] of Object.entries({all:s.total,new:s.recovered,review:s.source_checks,leads:s.candidates})){
 nodes.view.value=k;nodes.view.oninput();assert.equal(nodes.count.textContent,n.toLocaleString('en-US')+' results')
}
console.log('Verified directory, official sources and candidate filters')
