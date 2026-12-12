'use strict';
function evaluateReadiness(checks, timing) {
  const gaps = [], blockers = [];
  const rows = checks.map(({answer,question,action}) => {
    const yes = answer === 'yes', no = answer === 'no';
    if (no) blockers.push(action);
    else if (!yes) gaps.push(action);
    return (yes ? 'Confirmed' : no ? 'No' : 'Unknown') + ' | ' + question;
  });
  let ageOK=false;
  if (timing) {
    const {age,target}=timing;
    const valid=v=>v!=='' && Number.isFinite(Number(v)) && Number(v)>=0 && Number(v)<=87600;
    if (!valid(age) || !valid(target) || Number(target)<=0) gaps.push('Enter the age of the last verified off-host backup and a positive recovery target in hours.');
    else {
      rows.push('Last off-host copy: '+Number(age)+' hours old. Maximum acceptable loss: '+Number(target)+' hours.');
      if(Number(age)>Number(target)) blockers.push('Your last verified backup is too old for this target. Investigate the last attempted upload and verify a new copy.');
      else ageOK=true;
    }
  }
  const summary=blockers.length?'Resolve these issues first':gaps.length?'More evidence needed':'Ready to rehearse privately';
  const next=[...new Set([...blockers,...gaps])];
  return {summary,next,rows,confirmed:checks.filter(c=>c.answer==='yes').length+Number(ageOK)};
}
if (typeof module!=='undefined') module.exports=evaluateReadiness;
if (typeof document!=='undefined') {
  const el=id=>document.getElementById(id);
  const checks=[...document.querySelectorAll('[data-assessment] fieldset')];
  function render() {
    const evidence=checks.map(box=>({question:box.querySelector('legend').textContent,
      answer:box.querySelector('input:checked')?.value,action:box.querySelector('p').textContent}));
    const result=evaluateReadiness(evidence,el('age')?{age:el('age').value,target:el('target').value}:null);
    el('meter').max=checks.length+Number(!!el('age'));
    el('count').textContent=result.confirmed+' of '+el('meter').max+' confirmed';
    el('meter').value=result.confirmed;
    el('summary').textContent=result.summary;
    const next=result.next.length?result.next:[el('rehearse').textContent];
    el('actions').replaceChildren(...next.map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));
    return [document.title, 'Assessment date '+new Date().toISOString().slice(0,10)+' UTC',result.summary,
      'Self-assessment only. A successful rehearsal is required before production use.', '', ...result.rows,'','Next actions',...next.map(x=>'- '+x),'',document.querySelector('link[rel=canonical]').href].join('\n');
  }
  document.querySelector('[data-assessment]').addEventListener('input',render);
  el('reset').onclick=()=>{
    checks.forEach(box=>box.querySelector('[value=unsure]').checked=true);
    document.querySelectorAll('input[type=number]').forEach(input=>input.value='');
    render();
  };
  el('save').onclick=()=>{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([render()+'\n'],{type:'text/plain'}));
    a.download=el('save').dataset.file+'.txt';
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  window.addEventListener('pageshow',render);
  render();
}
