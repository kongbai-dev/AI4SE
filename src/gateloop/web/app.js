const $ = (s) => document.querySelector(s);
let selectedTask = null;
async function api(path, options={}) { const res=await fetch(path,{headers:{'Content-Type':'application/json'},...options}); const data=await res.json().catch(()=>({})); if(!res.ok) throw new Error(data.detail||`HTTP ${res.status}`); return data; }
function esc(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function refresh(){const tasks=await api('/api/tasks');$('#tasks').innerHTML=tasks.length?tasks.map(t=>`<div class="task" data-id="${t.id}"><div class="row"><b>${esc(t.goal.slice(0,65))}</b><span class="status ${t.status}">${t.status}</span></div><small>${t.id} · ${t.step_count}/${t.max_steps} steps</small></div>`).join(''):'<p class="muted">尚无任务</p>';document.querySelectorAll('.task').forEach(el=>el.onclick=()=>showTask(el.dataset.id));}
async function showTask(id){selectedTask=id;const t=await api(`/api/tasks/${id}`);$('#selected').textContent=`${t.id} · ${t.status}`;let html='';if(t.status==='waiting_approval'){html+=`<div class="approval"><b>需要人工审批</b><p>${esc(JSON.stringify(t.pending_action))}</p><button onclick="approve(true)">批准并继续</button> <button class="danger" onclick="approve(false)">拒绝</button></div>`;}html+=t.events.map(e=>`<div class="event"><strong>${esc(e.kind)}</strong> <small>${esc(e.created_at)}</small><pre>${esc(JSON.stringify(e.payload,null,2))}</pre></div>`).join('');$('#timeline').innerHTML=html;}
async function approve(approved){try{await api(`/api/tasks/${selectedTask}/approval`,{method:'POST',body:JSON.stringify({approved})});await refresh();await showTask(selectedTask);}catch(e){$('#notice').textContent=e.message;}}
window.approve=approve;
$('#run').onclick=async()=>{try{$('#notice').textContent='运行中…';const t=await api('/api/tasks',{method:'POST',body:JSON.stringify({goal:$('#goal').value})});$('#notice').textContent=`任务 ${t.status}`;await refresh();await showTask(t.id);}catch(e){$('#notice').textContent=e.message;}};
$('#demo').onclick=async()=>{try{$('#notice').textContent='演示运行中…';const t=await api('/api/demo',{method:'POST'});$('#notice').textContent='离线演示完成';await refresh();await showTask(t.id);}catch(e){$('#notice').textContent=e.message;}};
$('#refresh').onclick=refresh;
$('#save-key').onclick=async()=>{try{const r=await api('/api/credentials/openai',{method:'PUT',body:JSON.stringify({secret:$('#secret').value})});$('#secret').value='';$('#key-status').textContent=r.status;}catch(e){$('#key-status').textContent=e.message;}};
$('#delete-key').onclick=async()=>{const r=await api('/api/credentials/openai',{method:'DELETE'});$('#key-status').textContent=r.status;};
Promise.all([api('/health'),api('/api/credentials/openai')]).then(([h,c])=>{$('#health').textContent=h.status;$('#health').classList.add('ok');$('#key-status').textContent=c.status;refresh();}).catch(e=>{$('#health').textContent='offline';});

