'use strict';
function parsePolicy(cidr, text, probe) {
  const m = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\/([1-9]|[12]\d|3[0-2])$/.exec(cidr.trim());
  if (!m || m.slice(1,5).some(v=>Number(v)>255 || String(Number(v))!==v))
    throw Error('Enter an IPv4 network with a prefix from /1 to /32, such as 10.20.10.0/24.');
  const address=m.slice(1,5).reduce((v,x)=>v*256+Number(x),0);
  const block=2**(32-Number(m[5]));
  if(address%block) throw Error('Use the network address. Set all host bits to zero for this prefix.');
  if(![[10*2**24,2**24],[172*2**24+16*65536,16*65536],[192*2**24+168*65536,65536]]
       .some(([start,length])=>address>=start && address+block<=start+length))
    throw Error('Choose a private subnet within 10.0.0.0/8, 172.16.0.0/12 or 192.168.0.0/16.');
  function host(raw) {
    if(!/^[a-zA-Z0-9.-]+$/.test(raw)) throw Error('Use exact hostnames only. Remove spaces, URLs, ports, wildcards and paths.');
    const name=raw.toLowerCase();
    if(name.length>253 || !name.includes('.') || /^[\d.]+$/.test(name) ||
       name.split('.').some(x=>!x || x.length>63 || x.startsWith('-') || x.endsWith('-')))
      throw Error('Enter a complete DNS hostname such as api.example.com. IP addresses are excluded.');
    return name;
  }
  const hosts=[...new Set(text.split(/\r?\n/).map(x=>x.trim()).filter(Boolean).map(host))];
  if(!hosts.length) throw Error('Add at least one approved hostname.');
  const test=host(probe.trim());
  const policy={workloads:[{source:m[0],mode:'observe',hosts}]};
  const json=JSON.stringify(policy,null,2)+'\n';
  if(json.length>65536) throw Error('The generated file exceeds 64 KiB. Shorten your list.');
  return {json,match:hosts.includes(test),count:hosts.length};
}
if(typeof module!=='undefined') module.exports=parsePolicy;
function coverage(json,text){
  const rule=JSON.parse(json).workloads[0];
  const required=[...new Set(text.split(/\r?\n/).map(h=>h.trim().toLowerCase()).filter(Boolean))];
  if(!required.length) return 'Add a hostname to preview decisions.';
  if(required.length>100) return 'Check up to 100 destinations at a time.';
  const hosts=new Set(rule.hosts);
  return required.map((h,i)=>{
    try {
      parsePolicy(rule.source,'example.org',h);
      return (hosts.has(h)?'allow       ':'would_deny  ')+h;
    }catch{return 'Check hostname '+(i+1)+'. Use an exact DNS name.';}
  }).join('\n');
}
if(typeof module!=='undefined') module.exports.coverage=coverage;
if(typeof document!=='undefined'){
  const el=id=>document.getElementById(id);
  const fields=['network','hosts','test'].map(el);
  function render(){
    el('notice').textContent='';
    el('error').textContent='';
    el('save').disabled=el('copy').disabled=true;
    el('output').textContent='';
    el('batch').textContent='';
    el('decisions').hidden=true;
    try{
      const {json,match,count}=parsePolicy(...fields.map(x=>x.value));
      el('output').textContent=json;
      el('batch').textContent=coverage(json,el('probes').value);
      el('observe').textContent=match?'allow':'would_deny';
      el('enforce').textContent=match?'allow':'deny';
      el('explain').textContent=match?'Exact match. The hostname passes in both modes.':'No exact match. Observe mode records the mismatch. Enforce mode blocks the connection.';
      el('summary').textContent=count+' unique hostname'+(count===1?'':'s')+' in the policy';
      el('decisions').hidden=false;
      el('save').disabled=el('copy').disabled=false;
    }catch(e){el('error').textContent=e.message;}
  }
  fields.push(el('probes'));
  fields.forEach(x=>x.addEventListener('input',render));
  el('reset').onclick=()=>{fields.forEach(x=>x.value=x.defaultValue);render();};
  el('copy').onclick=async()=>{
    try{await navigator.clipboard.writeText(el('output').textContent);el('notice').textContent='Copied observe policy.';}
    catch{el('notice').textContent='Select the JSON below to copy it manually.';}
  };
  el('save').onclick=()=>{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([el('output').textContent],{type:'application/json'}));
    a.download='gateway-quickstart.json';
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  render();
}
