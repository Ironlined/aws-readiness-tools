const assert=require('node:assert/strict');
const assess=require('./readiness.js');
const q=(answer,i)=>({answer,question:'Q'+i,action:'Fix'+i});
const all=['yes','yes'].map(q);
assert.match(assess(all).summary,/Ready/);
assert.deepEqual(assess(['unsure','no'].map(q)).next,['Fix1','Fix0']);
assert.match(assess([q(undefined)]).summary,/evidence/);
for(const t of [{age:'',target:'12'},{age:'x',target:1},{age:0,target:0},{age:-1,target:1}]){
  assert.match(assess(all,t).summary,/evidence/);
}
assert.match(assess(all,{age:'1',target:'0.5'}).summary,/Resolve/);
assert.match(assess(all,{age:'0.5',target:'0.5'}).summary,/Ready/);
console.log('Passed decision, ordering, missing data, age limit and boundary checks.')
const parse=require('./allowlist.js');
const policy=parse('10.0.1.0/24','api.example.org','api.example.org').json;
const output=parse.coverage(policy,'API.example.org\napi.example.org\ndocs.example.org\n*.example.org');
assert.equal(output,'allow       api.example.org\nwould_deny  docs.example.org\nCheck hostname 3. Use an exact DNS name.');
assert.match(parse.coverage(policy,Array.from({length:101},(_,i)=>i+'.example.org').join('\n')),/100 destinations/);
assert.equal(assess(all,{age:31,target:24}).confirmed,2);
assert.equal(assess(all,{age:24,target:24}).confirmed,3);
console.log('Passed batch hostname and progress checks.')
