const launcher=document.getElementById('launcher');
const panel=document.getElementById('panel');
const closeBtn=document.getElementById('close');
const resize=document.getElementById('resize');
const form=document.getElementById('composer');
const input=document.getElementById('input');
const messages=document.getElementById('messages');
const contextLabel=document.getElementById('context');

let runtimeConfig=null;
let delegationToken=null;
let delegationExpiresAt=0;

function setOpen(open){
  panel.hidden=!open; launcher.hidden=open; launcher.setAttribute('aria-expanded',String(open));
  if(open)input.focus();else launcher.focus();
}
launcher.addEventListener('click',()=>setOpen(true));
closeBtn.addEventListener('click',()=>setOpen(false));
resize.addEventListener('click',()=>{panel.classList.toggle('large');resize.textContent=panel.classList.contains('large')?'↙':'↗'});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!panel.hidden)setOpen(false)});

function getCookie(name){
  const hit=document.cookie.split('; ').find(row=>row.startsWith(`${name}=`));
  return hit?decodeURIComponent(hit.split('=').slice(1).join('=')):'';
}

async function getConfig(){
  if(runtimeConfig)return runtimeConfig;
  const response=await fetch('/assistant/config',{credentials:'same-origin'});
  if(!response.ok)throw new Error('AI runtime configuration unavailable');
  runtimeConfig=await response.json();
  return runtimeConfig;
}

async function getDelegationToken(){
  const now=Date.now();
  if(delegationToken && delegationExpiresAt>now+30000)return delegationToken;
  const config=await getConfig();
  if(!config.core_delegation_url)return null;
  const csrf=getCookie('acenvers_csrf');
  if(!csrf)return null;
  const response=await fetch(config.core_delegation_url,{method:'POST',credentials:'include',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify({scopes:config.ai_read_scopes||[]})});
  if(!response.ok)return null;
  const data=await response.json();
  delegationToken=data.token||null;
  delegationExpiresAt=Date.now()+Math.max(30,Number(data.expires_in||300))*1000;
  return delegationToken;
}

function addBubble(text,kind,evidence=[]){
  const wrap=document.createElement('div');wrap.className=`bubble ${kind}`;wrap.textContent=text;
  if(kind==='ai'&&evidence.length){
    const box=document.createElement('div');box.className='evidence';
    box.append('Evidence: ');
    evidence.forEach((e,index)=>{
      if(index)box.append(', ');
      const label=`${e.source||'source'}/${e.object_id||'object'}`;
      if(e.citation_uri){const link=document.createElement('a');link.href=e.citation_uri;link.target='_blank';link.rel='noopener noreferrer';link.textContent=label;box.append(link)}else box.append(label);
    });
    wrap.appendChild(box);
  }
  messages.appendChild(wrap);messages.scrollTop=messages.scrollHeight;return wrap;
}

async function sendMessage(text){
  const delegation=await getDelegationToken();
  const headers={'Content-Type':'application/json'};
  if(delegation)headers['X-Acenvers-Core-Delegation']=delegation;
  const response=await fetch('/v1/chat',{method:'POST',headers,body:JSON.stringify({message:text,context:{workspace:document.body.dataset.workspace||null,object_type:document.body.dataset.objectType||null,object_id:document.body.dataset.objectId||null,jurisdiction:document.body.dataset.jurisdiction||null,sector:document.body.dataset.sector||null,framework:document.body.dataset.framework||null,language:document.documentElement.lang||null}})});
  const data=await response.json();
  if(!response.ok)throw new Error(data.detail||'Request failed');
  return data;
}

(async()=>{
  try{
    const config=await getConfig();
    contextLabel.textContent=config.core_delegation_url?'Context: authorized Acenvers-Core + research':'Context: research only until authorized Core context is available';
  }catch(_){
    contextLabel.textContent='Context: safe foundation mode';
  }
})();

form.addEventListener('submit',async e=>{
  e.preventDefault();const text=input.value.trim();if(!text)return;
  addBubble(text,'user');input.value='';
  const typing=addBubble('Acenvers AI is checking authorized context…','ai');typing.classList.add('typing');
  try{
    const data=await sendMessage(text);typing.remove();
    addBubble(`${data.answer}\n\nConfidence: ${(data.confidence*100).toFixed(0)}%\nFreshness: ${data.freshness}`,'ai',data.evidence||[]);
  }catch(err){typing.remove();addBubble(`Saya tidak dapat menyelesaikan permintaan ini dengan aman. ${err.message}`,'ai')}
});
