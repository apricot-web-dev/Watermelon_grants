// Execute the standalone dashboard against a minimal DOM for smoke tests.
const assert=require('node:assert/strict'),fs=require('fs');
const js=fs.readFileSync('explore.html','utf8').split('<script>')[1].split('</script>')[0];
const stats=JSON.parse(fs.readFileSync('counts.json','utf8'));
const nodes={};
function el(){return {value:'',style:{},children:[],append(x){this.children.push(x);this.firstChild=this.children[0]},click(){this.onclick()},classList:{toggle(){}}}}
global.document={getElementById:id=>nodes[id]??=el(),createElement:el};
eval(js);
const count=()=>Number(nodes.count.textContent.split(' ')[0].replaceAll(',',''));
const target=[stats.mentions,stats.dated,stats.links,null,stats.notice_status.direct+stats.notice_status.context+stats.notice_status['place-review']+stats.notice_status['restriction-review'],stats.uk_mentions];
for(const [i,b] of nodes.tabs.children.entries()){
 b.click();
 console.log(b.textContent,count());
 if(target[i]!=null)assert.equal(count(),target[i]);
 if(i===0){
  nodes.cause.value='palestine';nodes.second.value='technology';nodes.status.value='direct';nodes.status.onchange();
  const expected=Number(fs.readFileSync('cause-coverage.csv','utf8').split('\n').find(s=>s.startsWith('technology,')).split(',')[3]);
  assert.equal(count(),expected);
  nodes.q.value='tech for palestine';nodes.q.oninput();assert(count()>=3);
 }
 if(i===1){nodes.status.value='adjacent';nodes.status.onchange();assert.equal(count(),stats.current_adjacent)}
 if(i===5)assert(nodes.list.innerHTML.includes('CC BY 4.0'));
}
