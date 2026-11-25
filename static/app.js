const $=s=>document.querySelector(s), esc=x=>String(x??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[m]));
let opts={},winCount=0,currentPage='dashboard',me=null;
async function api(url,opt={}){let r=await fetch(url,opt);if(r.status===401){showLogin();throw Error('Authentication required. Please sign in again.')}if(r.status===428){if(me)openMyProfile(true);throw Error('Password change required before continuing.')}if(!r.ok){let msg='Request failed ('+r.status+')';try{const d=await r.json();msg=d.detail||msg}catch(_){try{msg=await r.text()||msg}catch(__){}}throw Error(msg)}return r.headers.get('content-type')?.includes('application/json')?r.json():r.blob()}
async function loadOptions(){opts=await api('/api/options')}
const pagePermissions={dashboard:'dashboard.view',candidates:'candidates.view',clients:'clients.view',jobs:'jobs.view',interviews:'interviews.view',offers:'offers.view',contracts:'contracts.view',placements:'placements.view',tasks:'tasks.view',communications:'communications.view',reports:'reports.view',documents:'documents.view',importexport:'candidates.import',alerts:'alerts.view',audit:'audit.view',settings:'settings.view',telegram:'telegram.view',admin:'users.manage'};
function hasPerm(p){return !!me?.permissions?.includes(p) || me?.role==='admin' || me?.role==='superadmin'}
function applyPermissions(){document.querySelectorAll('nav button[data-page]').forEach(b=>{const p=b.dataset.page; b.style.display=hasPerm(pagePermissions[p])?'':'none'});$('#adminNav').style.display=hasPerm('users.manage')?'':'none';$('#currentUserBadge').textContent=me?`${me.full_name||me.username} • ${me.role}`:''}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>showPage(b.dataset.page));
const pages={dashboard:['Dashboard','RecruitIQ control center'],candidates:['Candidates','Search, filter and manage the talent pool'],clients:['Clients','Client CRM and contacts'],jobs:['Jobs / Requirements','Requirements and candidate pipeline'],interviews:['Interviews','Interview schedule and feedback'],offers:['Offers','Offer tracking and joining'],contracts:['Contracts','Contract lifecycle and renewal monitoring'],placements:['Placements','Placements, invoices and guarantee periods'],tasks:['Tasks','Follow-ups, assignments and due dates'],communications:['Communications','Candidate, client and job communication history'],reports:['Reports','Recruitment, funnel and operational analytics'],documents:['Documents','Central document vault'],importexport:['Import / Export','Migration, templates and filtered exports'],alerts:['Alerts','Automation and notifications'],audit:['Audit Log','System activity and accountability'],settings:['Settings','System, database, storage and Telegram'],telegram:['Telegram','Private users, groups, channels and message history'],admin:['Administration','Users, roles, permissions and security']};
function showPage(p){if(!pages[p]||typeof window[p]!=='function'){alert('This section is not available in the current build.');return}if(!hasPerm(pagePermissions[p])){alert('You do not have permission to open this section.');return}currentPage=p;document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x.dataset.page===p));$('#title').textContent=pages[p][0];$('#subtitle').textContent=pages[p][1];try{const r=window[p]();if(r&&typeof r.catch==='function')r.catch(e=>{console.error(e);$('#content').innerHTML='<div class="card"><h3>Could not load '+esc(p)+'</h3><div class="danger-text">'+esc(e.message||e)+'</div></div>'})}catch(e){console.error(e);$('#content').innerHTML='<div class="card"><h3>Could not load '+esc(p)+'</h3><div class="danger-text">'+esc(e.message||e)+'</div></div>'}}
function showLogin(message=''){if($('#appShell'))$('#appShell').style.display='none';if($('#loginScreen'))$('#loginScreen').style.display='flex';if($('#loginError'))$('#loginError').textContent=message;document.body.classList.remove('authenticated');}
function showApp(){if($('#loginScreen'))$('#loginScreen').style.display='none';if($('#appShell'))$('#appShell').style.display='flex';document.body.classList.add('authenticated');applyPermissions();}
async function loginUser(e){
  if(e && e.preventDefault) e.preventDefault();
  const u=(document.getElementById('loginUsername')?.value||'').trim();
  const p=document.getElementById('loginPass')?.value||'';
  const errEl=document.getElementById('loginError');
  if(errEl) errEl.textContent='Signing in…';
  try{
    const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify({username:u,password:p})});
    const data=await r.json().catch(()=>({detail:'Login failed'}));
    if(!r.ok) throw Error(data.detail||'Invalid username or password');
    me=data.user;
    showApp();
    if(data.must_change_password){ showPasswordChangeRequired(); }
    else { await loadOptions(); try{applyCompanyBrand(await api('/api/company-profile'));}catch(_){} showPage('dashboard'); }
  }catch(err){
    if(errEl) errEl.textContent=err.message||'Login failed';
    else alert(err.message||'Login failed');
  }
  return false;
}

function showPasswordChangeRequired(){const content=$('#content');currentPage='settings';document.querySelectorAll('nav button').forEach(x=>x.classList.remove('active'));$('#title').textContent='Security Setup';$('#subtitle').textContent='Change the bootstrap administrator password before continuing';content.innerHTML=`<div class="card password-setup"><h2>Administrator Password Setup</h2><p class="muted">You are signed in with the initial administrator credential. Set a new password to continue.</p><form id="bootstrapPasswordForm" class="formgrid" style="max-width:640px">${inp('current_password','Current Password','','password',true)}${inp('new_password','New Password (minimum 8 characters)','', 'password',true)}${inp('confirm_password','Confirm New Password','','password',true)}<div class="actions full"><button class="primary">Save New Password</button></div><div id="bootstrapResult" class="field full"></div></form></div>`;$('#bootstrapPasswordForm').onsubmit=async ev=>{ev.preventDefault();const f=new FormData(ev.target);const result=$('#bootstrapResult');if(f.get('new_password')!==f.get('confirm_password')){result.innerHTML='<span class="danger-text">Passwords do not match.</span>';return}try{await api('/api/auth/change-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({current_password:f.get('current_password'),new_password:f.get('new_password')})});result.innerHTML='<span class="change-pill">Password changed. Loading RecruitIQ…</span>';setTimeout(async()=>{await loadOptions();showPage('dashboard')},300)}catch(err){result.innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}
async function logout(){try{await api('/api/auth/logout',{method:'POST'})}catch(_){}for(const k of Object.keys(window.recruitiqWindows||{})){try{if(!window.recruitiqWindows[k].closed)window.recruitiqWindows[k].close()}catch(_){}}me=null;showLogin();$('#loginPass').value='';$('#loginUsername').focus()}
function openMyProfile(force=false){if(window.myProfileWindow&&!window.myProfileWindow.closed){window.myProfileWindow.focus();return;}const w=rememberWindow(makeWindow('My Profile','Profile'));if(!w)return;window.myProfileWindow=w.win;w.win.addEventListener('beforeunload',()=>{window.myProfileWindow=null});w.body.innerHTML=`<div class="card"><h3>My Profile</h3><div class="meta-line">${esc(me?.full_name||me?.username)} • ${esc(me?.role)} • ${esc(me?.email||'')}</div><form id="profileForm" class="formgrid" style="margin-top:10px">${inp('current_password','Current Password','','password',true)}${inp('new_password','New Password (minimum 8)','', 'password',true)}${inp('confirm_password','Confirm New Password','','password',true)}<div class="actions full"><button class="primary">Change Password</button></div><div id="profileResult" class="field full"></div></form></div>`;w.body.querySelector('#profileForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);if(f.get('new_password')!==f.get('confirm_password')){w.body.querySelector('#profileResult').innerHTML='<span class="danger-text">Passwords do not match.</span>';return}try{await api('/api/auth/change-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({current_password:f.get('current_password'),new_password:f.get('new_password')})});w.body.querySelector('#profileResult').innerHTML='<span class="change-pill">Password changed successfully.</span>';if(force)setTimeout(()=>{w.win.close();showPage('dashboard')},400)}catch(err){w.body.querySelector('#profileResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}
function optsSelect(name,label,value,items,add=true){return `<div class="field"><label>${label}</label><div class="selectrow"><select name="${name}"><option value="">Select ${label}</option>${(items||[]).map(x=>`<option value="${esc(x)}" ${String(value||'')===String(x)?'selected':''}>${esc(x)}</option>`).join('')}</select>${add?`<button type="button" class="small secondary" onclick="addOption('${name}',this)">+</button>`:''}</div></div>`}
function inp(n,l,v='',type='text',req=false){return `<div class="field"><label>${l}</label><input name="${n}" type="${type}" value="${esc(v)}" ${req?'required':''}></div>`}
function optsSelect(name,label,value,items,add=true){return `<div class="field"><label>${label}</label><div class="selectrow"><select name="${name}"><option value="">Select ${label}</option>${(items||[]).map(x=>`<option value="${esc(x)}" ${String(value||'')===String(x)?'selected':''}>${esc(x)}</option>`).join('')}</select>${add?`<button type="button" class="small secondary" onclick="addOption('${name}',this)">+</button>`:''}</div></div>`}
function inp(n,l,v='',type='text',req=false){return `<div class="field"><label>${l}</label><input name="${n}" type="${type}" value="${esc(v)}" ${req?'required':''}></div>`}
async function addOption(cat,button=null){let v=prompt('Add new '+cat.replaceAll('_',' '));if(!v||!v.trim())return;v=v.trim();await api('/api/options/'+cat,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({value:v})});await loadOptions();let doc=button?.ownerDocument||document;doc.querySelectorAll('select[name="'+cat+'"]').forEach(sel=>{if(![...sel.options].some(o=>o.value===v)){let o=doc.createElement('option');o.value=v;o.textContent=v;sel.appendChild(o)}sel.value=v});}
function qstr(form){let o={};new FormData(form).forEach((v,k)=>{if(v!=='')o[k]=v});return new URLSearchParams(o).toString()}
async function dashboard(){let d=await api('/api/dashboard');$('#content').innerHTML=`<div class="grid metrics"><div class="card clickable" onclick="showPage('candidates')"><span>Candidates</span><b>${d.candidates.toLocaleString()}</b></div><div class="card clickable" onclick="showPage('jobs')"><span>Open Requirements</span><b>${d.jobs}</b></div><div class="card clickable" onclick="showPage('clients')"><span>Clients</span><b>${d.clients}</b></div><div class="card clickable" onclick="showPage('documents')"><span>Documents</span><b>${d.documents.toLocaleString()}</b></div><div class="card clickable" onclick="showPage('interviews')"><span>Upcoming Interviews</span><b>${d.interviews}</b></div><div class="card clickable" onclick="showPage('offers')"><span>Pending Offers</span><b>${d.offers}</b></div><div class="card clickable" onclick="openDashboardContracts()"><span>Contracts ≤30 days</span><b class="danger-text">${d.contracts_30}</b></div><div class="card clickable" onclick="openDashboardFollowups()"><span>Follow-ups due</span><b class="danger-text">${d.followups}</b></div><div class="card clickable" onclick="showPage('placements')"><span>Placements</span><b>${d.placements}</b></div><div class="card"><span>Recruitment fees</span><b>₹${Number(d.revenue||0).toLocaleString('en-IN')}</b></div></div><div class="grid"><div class="card"><h3>Quick Actions</h3><div class="actions"><button class="primary" onclick="openCandidate()">+ Candidate</button><button class="secondary" onclick="openClient()">+ Client</button><button class="secondary" onclick="openJob()">+ Requirement</button><button class="secondary" onclick="showPage('importexport')">Import Data</button><button class="secondary" onclick="runAlerts()">Run Alerts</button></div></div><div class="card"><h3>Today's Operations</h3><div class="muted">Use the cards above to drill into contracts and follow-ups. All dates are server-local.</div></div></div>`}
async function candidates(){await loadOptions();const hidden=localStorage.getItem('recruitiq.candidateFiltersHidden')==='1';$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Candidate Filters</h3><div class="muted">Combine as many criteria as required. Filters can be hidden when you need more table space.</div></div><div class="actions"><button type="button" class="secondary" id="toggleCandidateFilters">${hidden?'Show Filters':'Hide Filters'}</button><button class="primary" onclick="openCandidate()">+ Candidate</button></div></div><div id="candidateFilterPanel" class="filter-panel ${hidden?'collapsed':''}"><form id="cf" class="filters">${inp('q','Search text')}${optsSelect('status','Status','',opts.candidate_status)}${optsSelect('employment_type','Employment Type','',opts.employment_type)}${optsSelect('availability','Availability','',opts.availability)}${optsSelect('source','Source','',opts.source)}${inp('recruiter','Recruiter')}${inp('city','City')}${inp('state','State')}${inp('current_company','Company')}${inp('experience_min','Min Experience','', 'number')}${inp('experience_max','Max Experience','', 'number')}${inp('notice_max','Max Notice Days','', 'number')}${inp('ctc_min','Min CTC LPA','', 'number')}${inp('ctc_max','Max CTC LPA','', 'number')}${inp('contract_after','Contract From','', 'date')}${inp('contract_before','Contract Until','', 'date')}<div class="field"><label>Follow-ups</label><select name="followup_due"><option value="">All</option><option value="true">Due / overdue</option></select></div><div class="actions full"><button class="primary">Apply</button><button type="button" class="secondary" onclick="document.getElementById('cf').reset();loadCandidateResults()">Clear</button><button type="button" class="secondary" onclick="exportFiltered('xlsx')">Export XLSX</button><button type="button" class="secondary" onclick="exportFiltered('csv')">Export CSV</button></div></form></div></div><div id="candidateResults"></div>`;$('#toggleCandidateFilters').onclick=()=>toggleCandidateFilters();$('#cf').onsubmit=e=>{e.preventDefault();loadCandidateResults()};loadCandidateResults()}
function toggleCandidateFilters(){const panel=$('#candidateFilterPanel');if(!panel)return;const hidden=panel.classList.toggle('collapsed');localStorage.setItem('recruitiq.candidateFiltersHidden',hidden?'1':'0');$('#toggleCandidateFilters').textContent=hidden?'Show Filters':'Hide Filters'}
async function loadCandidateResults(){let qs=qstr($('#cf'));let rows=await api('/api/candidates?limit=10000&'+qs);$('#candidateResults').innerHTML=`<div class="toolbar"><span class="muted">${rows.length} records</span></div><div class="table-wrap candidate-table-wrap"><table><thead><tr><th>ID</th><th>Candidate</th><th>Email</th><th>Company</th><th>Designation</th><th>Exp</th><th>CTC</th><th>Notice</th><th>Employment Status</th><th>Availability</th><th>Contract End</th><th>Status</th><th>Updated By</th><th></th></tr></thead><tbody>${rows.map(c=>`<tr><td>${esc(c.candidate_code)}</td><td><b class="link" onclick="viewCandidate(${c.id})">${esc(c.name)}</b></td><td>${esc(c.email)}</td><td>${esc(c.company)}</td><td>${esc(c.designation)}</td><td>${c.experience??''}</td><td>${c.current_ctc??''}</td><td>${c.notice_period??''}</td><td>${esc(c.employment_type)}</td><td>${esc(c.availability)}</td><td class="${c.contract_end&&new Date(c.contract_end)<=new Date(Date.now()+30*864e5)?'danger-text':''}">${esc(c.contract_end)}</td><td><span class="badge">${esc(c.status)}</span></td><td>${esc(c.updated_by||'')}</td><td><button class="secondary" onclick="viewCandidate(${c.id})">Open</button></td></tr>`).join('')||'<tr><td colspan="14">No candidates match.</td></tr>'}</tbody></table></div>`}
function exportFiltered(fmt){window.location='/api/export/candidates.'+fmt+'?'+qstr($('#cf'))}
async function searchGlobal(){let v=$('#globalSearch').value;let f=$('#cf')?.querySelector('[name=q]');if(f){f.value=v;loadCandidateResults()}}
function localTheme(){return {theme:localStorage.getItem('recruitiq.theme')||'light',font:localStorage.getItem('recruitiq.font')||'Inter'}}
function applyTheme(){
  const t=localTheme();
  document.documentElement.dataset.theme=t.theme;
  const isReader = t.theme === 'reader';
  document.body.classList.toggle('reader-mode', isReader);
  document.documentElement.style.setProperty('--app-font',t.font);
  document.body.style.fontFamily=isReader?'var(--font-reader, Georgia, serif)':`${t.font}, Segoe UI, Arial, sans-serif`;
  const darkBtn = document.getElementById('themeToggleDark');
  if (darkBtn) {
    const isDark = t.theme === 'dark';
    darkBtn.classList.toggle('active', isDark);
    const lbl = darkBtn.querySelector('.theme-label');
    if (lbl) lbl.textContent = isDark ? 'Light' : 'Dark';
    const icon = darkBtn.querySelector('.theme-icon');
    if (icon) icon.textContent = isDark ? '☀️' : '🌙';
  }
  const readerBtn = document.getElementById('themeToggleReader');
  if (readerBtn) {
    readerBtn.classList.toggle('active', isReader);
    const lbl = readerBtn.querySelector('.theme-label');
    if (lbl) lbl.textContent = isReader ? 'Exit Reader' : 'Reader';
  }
  const quickSelect = document.getElementById('themeSelectQuick');
  if (quickSelect) quickSelect.value = t.theme;
  let banner = document.getElementById('readerModeBanner');
  if (isReader) {
    if (!banner) {
      banner = document.createElement('div');
      banner.id = 'readerModeBanner';
      banner.className = 'reader-banner';
      banner.innerHTML = '<span>📖 <b>Reader Mode Active:</b> Distraction-free, comfortable reading view for profiles, resumes, and documentation.</span> <button type="button" class="secondary small" onclick="toggleReaderMode()">Exit Reader Mode</button>';
      const content = document.getElementById('content');
      if (content && content.parentNode) content.parentNode.insertBefore(banner, content);
    }
  } else if (banner) {
    banner.remove();
  }
  for(const k of Object.keys(window.recruitiqWindows||{})){
    const w=window.recruitiqWindows[k];
    try{
      if(w&&!w.closed){
        w.document.documentElement.dataset.theme=t.theme;
        w.document.body.classList.toggle('reader-mode', isReader);
        w.document.documentElement.style.setProperty('--app-font',t.font);
        w.document.body.style.fontFamily=isReader?'var(--font-reader, Georgia, serif)':`${t.font}, Segoe UI, Arial, sans-serif`;
      }
    }catch(_){}
  }
}
function setTheme(theme,font){
  localStorage.setItem('recruitiq.theme',theme);
  if(font) localStorage.setItem('recruitiq.font',font);
  applyTheme();
}
function toggleDarkMode(){
  const cur = localTheme().theme;
  setTheme(cur === 'dark' ? 'light' : 'dark');
}
function toggleReaderMode(){
  const cur = localTheme().theme;
  setTheme(cur === 'reader' ? 'light' : 'reader');
}
window.toggleDarkMode = toggleDarkMode;
window.toggleReaderMode = toggleReaderMode;
function exportTableCSV(filename,headers,rows){const q=v=>`"${String(v??'').replaceAll('"','""')}"`;const csv=[headers.map(q).join(','),...rows.map(r=>r.map(q).join(','))].join('\n');const blob=new Blob([csv],{type:'text/csv;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
function filterRows(rows,terms){const t=String(terms||'').toLowerCase().trim();if(!t)return rows;return rows.filter(r=>Object.values(r).some(v=>String(v??'').toLowerCase().includes(t)))}
function summaryText(rows,title){return `${title}\n\n${rows.map((r,i)=>`${i+1}. ${r}`).join('\n')}`}
function makeWindow(title, windowName='RecruitIQ'){
  winCount++;
  const id=winCount;
  const overlay=document.createElement('div');
  overlay.className='recruitiq-modal-backdrop';
  overlay.dataset.windowId=String(id);
  overlay.innerHTML='<section class="recruitiq-modal" role="dialog" aria-modal="true" aria-label="'+esc(title)+'"><header class="recruitiq-modal-header"><div><div class="child-header-title">'+esc(title)+'</div><div class="child-header-sub">RecruitIQ • '+esc(windowName)+'</div></div><button type="button" class="secondary small" aria-label="Close">Close</button></header><main id="childBody" class="child-main"></main></section>';
  document.body.appendChild(overlay);
  const handlers={beforeunload:[]};
  const virtualWindow={
    closed:false,
    document:document,
    opener:window,
    focus(){overlay.querySelector('.recruitiq-modal')?.focus();},
    alert:window.alert.bind(window),
    confirm:window.confirm.bind(window),
    prompt:window.prompt.bind(window),
    addEventListener(type,listener){if(handlers[type])handlers[type].push(listener);},
    close(){
      if(this.closed)return;
      this.closed=true;
      handlers.beforeunload.forEach(listener=>{try{listener();}catch(_){}});
      overlay.remove();
      delete window.recruitiqWindows?.[id];
    }
  };
  overlay.querySelector('[aria-label="Close"]').onclick=()=>virtualWindow.close();
  overlay.addEventListener('click',event=>{if(event.target===overlay)virtualWindow.close();});
  return {id,body:overlay.querySelector('#childBody'),win:virtualWindow};
}
function minWin(id){ const w=window.recruitiqWindows?.[id]; if(w&&!w.closed) { try{w.resizeTo(700,110)}catch(_){} } }
function closeWin(id){ const w=window.recruitiqWindows?.[id]; if(w&&!w.closed) w.close(); }
window.recruitiqWindows={};applyTheme();
function rememberWindow(w){ if(w) window.recruitiqWindows[w.id]=w.win; return w; }
async function saveWithFeedback(e,url,method,onSuccess){e.preventDefault();let btn=e.submitter;let old=btn?.textContent;if(btn){btn.disabled=true;btn.textContent='Saving…'}try{let r=await api(url,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});onSuccess(r)}catch(err){console.error(err);alert('Could not save.\n\n'+String(err.message||err))}finally{if(btn){btn.disabled=false;btn.textContent=old}}}
async function openCandidate(id=null){
  const w=rememberWindow(makeWindow((id?'Edit':'New')+' Candidate','Candidate'));
  if(!w)return;
  try{
    await loadOptions();
    let c=id?await api('/api/candidates/'+id):{first_name:'',last_name:'',phone:'',email:'',city:'',state:'',country:'India',address:'',company:'',designation:'',experience:'',relevant_experience:'',current_ctc:'',expected_ctc:'',notice_period:'',joining_date:'',contract_start:'',contract_end:'',employment_type:opts.employment_type[0],availability:opts.availability[0],source:opts.source[0],recruiter:'',status:opts.candidate_status[0],tags:'',remarks:'',consent_status:'',do_not_contact:false,last_verified:''};
    w.body.innerHTML=`<div class="meta-line">${id?`Created by: <b>${esc(c.created_by||'Unknown')}</b> • Last updated by: <b>${esc(c.updated_by||c.created_by||'Unknown')}</b> • Updated: ${esc(c.updated_at||'')}`:'New candidate — created/updated user will be recorded automatically.'}</div><form id="candidateForm" class="formgrid">${inp('first_name','First Name',c.first_name,'text',true)}${inp('last_name','Last Name',c.last_name)}${inp('phone','Phone',c.phone)}${inp('email','Email',c.email,'email')}${inp('city','City',c.city)}${inp('state','State',c.state)}${inp('country','Country',c.country)}${inp('address','Address',c.address)}${inp('current_company','Current Company',c.company)}${inp('designation','Designation',c.designation)}${inp('total_experience','Total Experience',c.experience,'number')}${inp('relevant_experience','Relevant Experience',c.relevant_experience,'number')}${inp('current_ctc','Current CTC LPA',c.current_ctc,'number')}${inp('expected_ctc','Expected CTC LPA',c.expected_ctc,'number')}${inp('notice_period','Notice Days',c.notice_period,'number')}${inp('joining_date','Joining Date',c.joining_date,'date')}${inp('contract_start','Contract Start',c.contract_start,'date')}${inp('contract_end','Contract End',c.contract_end,'date')}${optsSelect('employment_type','Employment Type',c.employment_type,opts.employment_type)}${optsSelect('availability','Availability',c.availability,opts.availability)}${optsSelect('source','Source',c.source,opts.source)}${inp('recruiter','Recruiter',c.recruiter)}${optsSelect('status','Status',c.status,opts.candidate_status)}${inp('linkedin','LinkedIn',c.linkedin)}${inp('github','GitHub',c.github)}${inp('tags','Tags',c.tags)}${inp('consent_status','Consent Status',c.consent_status)}<div class="field"><label><input type="checkbox" name="do_not_contact" ${c.do_not_contact?'checked':''}> Do not contact</label></div>${inp('last_verified','Last Verified',c.last_verified,'date')}<div class="field full"><label>Remarks</label><textarea name="remarks">${esc(c.remarks)}</textarea></div><div class="actions full"><button class="primary">${id?'Save Changes':'Create Candidate'}</button>${id?`<button type="button" class="danger" id="deleteCandidateBtn">Delete</button>`:''}</div></form>`;
    const form=w.body.querySelector('#candidateForm');
    form.onsubmit=async e=>{e.preventDefault();let fd=new FormData(form),o={};fd.forEach((v,k)=>o[k]=k==='do_not_contact'?v==='on':v);['total_experience','relevant_experience','current_ctc','expected_ctc','notice_period'].forEach(k=>{o[k]=(o[k]===undefined||String(o[k]).trim()==='')?null:Number(o[k]);});try{let r=await api(id?'/api/candidates/'+id:'/api/candidates',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.alert('Candidate saved: '+r.candidate_code);w.win.close();if(currentPage==='candidates')loadCandidateResults()}catch(err){console.error(err);w.win.alert('Could not save candidate.\n\n'+String(err.message||err))}};
    if(id)w.body.querySelector('#deleteCandidateBtn').onclick=()=>deleteCandidate(id,w.id);
  }catch(err){w.win.alert('Could not load candidate.\n\n'+String(err.message||err));w.win.close()}
}
async function deleteCandidate(id,wid){if(!window.confirm('Delete this candidate and associated records/documents? This cannot be undone.'))return;try{await api('/api/candidates/'+id,{method:'DELETE'});closeWin(wid);if(currentPage==='candidates')await loadCandidateResults();}catch(err){window.alert('Could not delete this candidate. '+(err.message||err));}}
async function openEntityHistory(entity,id){const w=rememberWindow(makeWindow(entity+' History','EntityHistory'));if(!w)return;try{const rows=await api('/api/audit/entity/'+encodeURIComponent(entity)+'/'+id);w.body.innerHTML=`<h3>${esc(entity)} #${id} History</h3>${rows.map(r=>`<div class="card"><div><b>${esc(r.action)}</b> — ${esc(r.username)} <span class="muted">${esc(r.created_at)}</span></div><div class="audit-changes">${fmtAuditDetails(r.details)}</div></div>`).join('')||'<div class="notice">No history found.</div>'}`}catch(err){w.win.alert(String(err.message||err));w.win.close()}}
async function openCandidateSkill(skillId,candidateId){const w=rememberWindow(makeWindow((skillId?'Edit':'Add')+' Skill','CandidateSkill'));if(!w)return;try{const rows=await api('/api/candidates/'+candidateId+'/skills');const old=skillId?rows.find(x=>x.id===skillId):{skill:'',years:'',skill_type:'Primary'};w.body.innerHTML=`<div class="card"><h3>${skillId?'Edit Skill':'Add Skill'}</h3><div class="muted">Skills are used in candidate matching and client profiles.</div></div><form id="skillForm" class="formgrid">${inp('skill','Skill',old.skill,'text',true)}${inp('years','Years',old.years,'number')}${optsSelect('skill_type','Type',old.skill_type,['Primary','Secondary','Domain','Tool','Language','Other'],false)}<div class="actions full"><button class="primary">Save Skill</button></div></form>`;w.body.querySelector('#skillForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));o.years=o.years?Number(o.years):null;await api(skillId?'/api/candidate-skills/'+skillId:'/api/candidates/'+candidateId+'/skills',{method:skillId?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();viewCandidate(candidateId)} }catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function deleteCandidateSkill(id,candidateId){if(!confirm('Delete this skill?'))return;await api('/api/candidate-skills/'+id,{method:'DELETE'});viewCandidate(candidateId)}
async function openCandidateEducation(eid,candidateId){const w=rememberWindow(makeWindow((eid?'Edit':'Add')+' Academic Qualification','CandidateEducation'));if(!w)return;try{const rows=await api('/api/candidates/'+candidateId+'/education');const old=eid?rows.find(x=>x.id===eid):{degree:'',specialization:'',institution:'',year:''};w.body.innerHTML=`<div class="card"><h3>${eid?'Edit Academic Qualification':'Add Academic Qualification'}</h3><div class="muted">Add multiple degrees, diplomas, certifications or other qualifications.</div></div><form id="eduForm" class="formgrid">${inp('degree','Degree / Qualification',old.degree,'text',true)}${inp('specialization','Specialization',old.specialization)}${inp('institution','Institution',old.institution)}${inp('year','Year',old.year)}<div class="actions full"><button class="primary">Save Qualification</button></div></form>`;w.body.querySelector('#eduForm').onsubmit=async e=>{e.preventDefault();const o=Object.fromEntries(new FormData(e.target));await api(eid?'/api/candidate-education/'+eid:'/api/candidates/'+candidateId+'/education',{method:eid?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();viewCandidate(candidateId)} }catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function deleteCandidateEducation(id,candidateId){if(!confirm('Delete this academic qualification?'))return;await api('/api/candidate-education/'+id,{method:'DELETE'});viewCandidate(candidateId)}

async function viewCandidate(id){
  const w=rememberWindow(makeWindow('Candidate Profile','Candidate'));if(!w)return;
  try{const c=await api('/api/candidates/'+id);await loadOptions();const photo=c.photo_url||'';
    w.win.document.title=`${c.name} — ${c.candidate_code}`;
    w.body.innerHTML=`<div class="profile-head"><div>${photo?`<img class="profile-photo" src="${photo}?v=${Date.now()}" onerror="this.style.display='none'">`:'<div class="profile-photo profile-placeholder">👤</div>'}</div><div><h2>${esc(c.name)}</h2><div class="muted">${esc(c.candidate_code)} • ${esc(c.designation)} • ${esc(c.company)}</div><div class="actions" style="margin-top:8px"><button class="primary" id="editCandidate">Edit</button><button class="secondary" id="generateClientProfile">Generate Client Profile</button><button class="secondary" id="candidateHistory">Audit History</button><button class="danger" id="deleteCandidate">Delete</button></div></div></div>
    <div class="card"><div class="meta-line">Created by: <b>${esc(c.created_by||'Unknown')}</b> • Last updated by: <b>${esc(c.updated_by||c.created_by||'Unknown')}</b> • ${esc(c.updated_at||'')}</div><div class="kpi-grid"><div class="mini-card">Experience<br><b>${c.experience??'-'} yrs</b></div><div class="mini-card">Current CTC<br><b>${c.current_ctc??'-'}</b></div><div class="mini-card">Notice<br><b>${c.notice_period??'-'} days</b></div><div class="mini-card">Availability<br><b>${esc(c.availability)}</b></div><div class="mini-card">Status<br><b>${esc(c.status)}</b></div><div class="mini-card">Contract End<br><b>${esc(c.contract_end||'-')}</b></div></div></div>
    <div class="card"><div class="toolbar"><h3>Profile Picture</h3></div><form id="photoForm" class="formgrid"><div class="field"><label>Upload / Replace Picture</label><input name="file" type="file" accept=".png,.jpg,.jpeg,.webp" required></div><div class="actions"><button class="primary">Save Picture</button></div></form></div>
    <div class="card"><div class="toolbar"><h3>Employment History</h3><button class="primary small" id="addEmployment">+ Add Employer</button></div><div id="employmentHistoryBox">Loading...</div></div>
    <div class="grid"><div class="card"><div class="toolbar"><h3>Skills</h3><button class="primary small" id="addSkill">+ Add Skill</button></div><div id="skillsBox">Loading...</div></div><div class="card"><div class="toolbar"><h3>Academic Qualifications</h3><button class="primary small" id="addEducation">+ Add Qualification</button></div><div id="educationBox">Loading...</div></div></div>
    <div class="card"><div class="toolbar"><h3>Interview History — Arranged by RecruitIQ</h3><button class="secondary small" id="newInterview">+ Arrange Interview</button></div><div id="interviewHistoryBox">Loading...</div></div>
    <div class="card"><h3>Recruitment & Commercial History</h3><div class="actions" id="candidate360Actions"><button class="secondary" id="openCandidateJobs">Jobs</button><button class="secondary" id="openCandidateOffers">Offers</button><button class="secondary" id="openCandidateContracts">Contracts</button><button class="secondary" id="openCandidatePlacements">Placements</button></div><div id="candidate360Box" class="notice">Loading...</div></div>
    <div class="card"><div class="toolbar"><h3>Documents</h3></div><form id="candidateDocumentForm" class="formgrid"><div class="field"><label>File</label><input name="file" type="file" accept=".pdf,.doc,.docx,.txt,.png,.jpg,.jpeg,.xlsx" required></div><div class="field"><label>Category</label><select name="category">${(opts.document_category||['Resume','Education','Experience','Certification','Other']).map(x=>`<option>${esc(x)}</option>`).join('')}</select></div><div class="field"><label>Expiry date (optional)</label><input name="expiry_date" type="date"></div><div class="actions"><button class="primary">Upload Document</button></div><div class="full muted" id="candidateDocumentResult"></div></form><div class="table-wrap"><table><thead><tr><th>File</th><th>Category</th><th>Version</th><th>Expiry</th><th></th></tr></thead><tbody id="candidateDocumentsBody">${(c.documents||[]).map(d=>`<tr><td>${esc(d.filename)}</td><td>${esc(d.category)}</td><td>v${d.version}</td><td>${esc(d.expiry_date)}</td><td><a class="secondary small" href="/api/documents/${d.id}/download" target="_blank">Open</a></td></tr>`).join('')||'<tr><td colspan="5">No documents</td></tr>'}</tbody></table></div></div>`;
    w.body.querySelector('#editCandidate').onclick=()=>{w.win.close();openCandidate(id)};w.body.querySelector('#candidateHistory').onclick=()=>openEntityHistory('Candidate',id);w.body.querySelector('#deleteCandidate').onclick=()=>deleteCandidate(id,w.id);w.body.querySelector('#newInterview').onclick=()=>openInterview();
    w.body.querySelector('#photoForm').onsubmit=async e=>{e.preventDefault();try{await api('/api/candidates/'+id+'/photo',{method:'POST',body:new FormData(e.target)});w.win.close();viewCandidate(id)}catch(err){w.win.alert(String(err.message||err))}};
    w.body.querySelector('#candidateDocumentForm').onsubmit=async e=>{e.preventDefault();const form=e.target,result=w.body.querySelector('#candidateDocumentResult');result.textContent='Uploading…';try{const fd=new FormData(form);fd.append('entity_type','candidate');fd.append('entity_id',String(id));const saved=await api('/api/documents/upload',{method:'POST',body:fd});const fresh=await api('/api/candidates/'+id);const body=w.body.querySelector('#candidateDocumentsBody');body.innerHTML=(fresh.documents||[]).map(d=>`<tr><td>${esc(d.filename)}</td><td>${esc(d.category)}</td><td>v${d.version}</td><td>${esc(d.expiry_date)}</td><td><a class="secondary small" href="/api/documents/${d.id}/download" target="_blank">Open</a></td></tr>`).join('')||'<tr><td colspan="5">No documents</td></tr>';form.reset();result.textContent=saved.duplicate?'This document already exists.':'Document uploaded.';}catch(err){result.innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
    w.body.querySelector('#generateClientProfile').onclick=()=>window.open('/api/candidates/'+id+'/client-profile','_blank','noopener');
    async function renderSkills(){const rows=await api('/api/candidates/'+id+'/skills');w.body.querySelector('#skillsBox').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Skill</th><th>Years</th><th>Type</th><th>Actions</th></tr></thead><tbody>${rows.map(x=>`<tr><td><b>${esc(x.skill)}</b></td><td>${x.years??''}</td><td>${esc(x.skill_type)}</td><td><button class="secondary small" onclick="openCandidateSkill(${x.id},${id})">Edit</button><button class="danger small" onclick="deleteCandidateSkill(${x.id},${id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="4">No skills added.</td></tr>'}</tbody></table></div>`}
    async function renderEducation(){const rows=await api('/api/candidates/'+id+'/education');w.body.querySelector('#educationBox').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Degree</th><th>Specialization</th><th>Institution</th><th>Year</th><th>Actions</th></tr></thead><tbody>${rows.map(x=>`<tr><td>${esc(x.degree)}</td><td>${esc(x.specialization)}</td><td>${esc(x.institution)}</td><td>${esc(x.year)}</td><td><button class="secondary small" onclick="openCandidateEducation(${x.id},${id})">Edit</button><button class="danger small" onclick="deleteCandidateEducation(${x.id},${id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="5">No academic qualifications added.</td></tr>'}</tbody></table></div>`}
    w.body.querySelector('#addSkill').onclick=()=>openCandidateSkill(null,id);w.body.querySelector('#addEducation').onclick=()=>openCandidateEducation(null,id);window.openCandidateSkill=window.openCandidateSkill||openCandidateSkill;window.deleteCandidateSkill=window.deleteCandidateSkill||deleteCandidateSkill;window.openCandidateEducation=window.openCandidateEducation||openCandidateEducation;window.deleteCandidateEducation=window.deleteCandidateEducation||deleteCandidateEducation;await renderSkills();await renderEducation();
    async function renderEmployment(){const rows=await api('/api/candidates/'+id+'/employment-history');w.body.querySelector('#employmentHistoryBox').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Employer</th><th>Designation</th><th>Start</th><th>End</th><th>Type</th><th>Location</th><th>CTC</th><th>Reason Leaving</th><th>Actions</th></tr></thead><tbody>${rows.map(e=>`<tr><td>${esc(e.company)}</td><td>${esc(e.designation)}</td><td>${esc(e.start_date)}</td><td>${esc(e.end_date)}</td><td>${esc(e.employment_type)}</td><td>${esc(e.location)}</td><td>${e.ctc??''}</td><td>${esc(e.reason_leaving)}</td><td><button class="secondary small" onclick="openEmployment(${e.id},${id})">Edit</button><button class="danger small" onclick="deleteEmployment(${e.id},${id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="9">No employment history. Add previous/current employers here.</td></tr>'}</tbody></table></div>`}
    w.body.querySelector('#addEmployment').onclick=()=>openEmployment(null,id);window.openEmployment=window.openEmployment||openEmployment;window.deleteEmployment=window.deleteEmployment||deleteEmployment;await renderEmployment();
const ih=await api('/api/candidates/'+id+'/interview-history');const statusEvents=hasPerm('interviews.view')?await api('/api/candidates/'+id+'/interview-status-history'):[];w.body.querySelector('#interviewHistoryBox').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Date</th><th>Company</th><th>Requirement</th><th>Round</th><th>Interviewer</th><th>Status</th><th>Score</th><th>Feedback</th><th>Actions</th></tr></thead><tbody>${ih.map(x=>`<tr><td>${esc(x.scheduled_at)}</td><td>${esc(x.company||'-')}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job)}</span></td><td>${esc(x.round)}</td><td>${esc(x.interviewer)}</td><td>${esc(x.status)}</td><td>${x.score??''}</td><td>${esc(x.feedback)}</td><td><button class="secondary small" onclick="openInterview(${x.id})">Edit</button><button class="secondary small" onclick="openInterviewSummary(${x.id})">Summary</button></td></tr>`).join('')||'<tr><td colspan="9">No interviews arranged yet.</td></tr>'}</tbody></table></div>${hasPerm('interviews.view')?interviewStatusHistoryTable(statusEvents):''}`;
    const d=await api('/api/candidates/'+id+'/360');w.body.querySelector('#candidate360Box').innerHTML=`<b>Jobs</b>: ${d.jobs.length} • <b>Offers</b>: ${d.offers.length} • <b>Contracts</b>: ${d.contracts.length} • <b>Placements</b>: ${d.placements.length}<div style="margin-top:8px">${d.jobs.map(x=>`<div class="notice"><span class="link" onclick="openJob(${x.job_id})">${esc(x.job)}</span> • ${esc(x.client)} • ${esc(x.stage)}</div>`).join('')}${d.offers.map(x=>`<div class="notice">Offer: <button class="linkbtn" onclick="openOffer(${x.id})">${esc(x.job)}</button> • ${esc(x.client)} • ${esc(x.status)}</div>`).join('')}${d.contracts.map(x=>`<div class="notice">Contract: <button class="linkbtn" onclick="openContract(${x.id})">${esc(x.job||'-')}</button> • ${esc(x.client)} • Profit ₹${Number(x.monthly_profit||0).toLocaleString('en-IN')}</div>`).join('')}${d.placements.map(x=>`<div class="notice">Placement: <button class="linkbtn" onclick="openPlacement(${x.id})">${esc(x.job||'-')}</button> • ${esc(x.client)} • Invoice ${esc(x.invoice_number||'-')}</div>`).join('')}</div>`;
    w.body.querySelector('#openCandidateJobs').onclick=()=>{d.jobs.forEach(x=>openJob(x.job_id))};w.body.querySelector('#openCandidateOffers').onclick=()=>{d.offers.forEach(x=>openOffer(x.id))};w.body.querySelector('#openCandidateContracts').onclick=()=>{d.contracts.forEach(x=>openContract(x.id))};w.body.querySelector('#openCandidatePlacements').onclick=()=>{d.placements.forEach(x=>openPlacement(x.id))};
  }catch(err){w.win.alert('Could not load candidate.\\n\\n'+String(err.message||err));w.win.close()}
}
async function openEmployment(id,candidateId){const w=rememberWindow(makeWindow((id?'Edit':'Add')+' Employment History','Employment'));if(!w)return;try{const rows=await api('/api/candidates/'+candidateId+'/employment-history');const e=id?(rows.find(x=>x.id===id)||{}):{};w.body.innerHTML=`<div class="card"><h3>${id?'Edit Employer':'Add Employer'}</h3><div class="muted">Candidate: ${esc(candidateId)} • Add as many employers as required.</div></div><form id="employmentForm" class="formgrid">${inp('company','Company',e.company||'','text',true)}${inp('designation','Designation',e.designation||'')}${inp('start_date','Start Date',e.start_date||'','date')}${inp('end_date','End Date',e.end_date||'','date')}${optsSelect('employment_type','Employment Type',e.employment_type||'',opts.employment_type)}${inp('location','Location',e.location||'')}${inp('ctc','CTC',e.ctc??'','number')}${inp('reason_leaving','Reason for Leaving',e.reason_leaving||'')}<div class="actions full"><button class="primary">${id?'Save Changes':'Add Employer'}</button>${id?'<button type="button" class="danger" id="deleteEmploymentBtn">Delete</button>':''}</div></form>`;w.body.querySelector('#employmentForm').onsubmit=async ev=>{ev.preventDefault();const f=Object.fromEntries(new FormData(ev.target));f.ctc=f.ctc?Number(f.ctc):null;await api(id?'/api/employment-history/'+id:'/api/candidates/'+candidateId+'/employment-history',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(f)});w.win.close();viewCandidate(candidateId)};if(id)w.body.querySelector('#deleteEmploymentBtn').onclick=()=>deleteEmployment(id,candidateId)}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function deleteEmployment(id,candidateId){if(!confirm('Delete this employment record?'))return;await api('/api/employment-history/'+id,{method:'DELETE'});viewCandidate(candidateId)}
function tableRows(rows,cols,openFn=''){return `<div class="table-wrap"><table><thead><tr>${cols.map(c=>`<th>${c[1]}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(c=>`<td>${c[0]==='name'&&openFn?`<span class="link" onclick="${openFn}(${r.id})">${esc(r[c[0]])}</span>`:esc(r[c[0]])}</td>`).join('')}</tr>`).join('')||'<tr><td colspan="20">No records.</td></tr>'}</tbody></table></div>`}
async function clients(){let rows=await api('/api/clients');$('#content').innerHTML=`<div class="card"><div class="toolbar"><input id="clientQ" placeholder="Search client" oninput="loadClients()"><button class="primary" onclick="openClient()">+ Client</button></div><div id="clientTable">${tableRows(rows,[['name','Client'],['industry','Industry'],['city','City'],['account_manager','Account Manager'],['contacts','Contacts'],['jobs','Jobs'],['status','Status']],'openClient')}</div></div>`}
async function loadClients(){let rows=await api('/api/clients?q='+encodeURIComponent($('#clientQ').value));$('#clientTable').innerHTML=tableRows(rows,[['name','Client'],['industry','Industry'],['city','City'],['account_manager','Account Manager'],['contacts','Contacts'],['jobs','Jobs'],['status','Status']],'openClient')}
async function openClient(id=null){
  const w=rememberWindow(makeWindow((id?'Client Profile / Edit':'New Client'),'Client'));if(!w)return;
  try{let rows=await api('/api/clients'),c=id?rows.find(x=>x.id===id):{name:'',industry:'',city:'',account_manager:'',status:'Active',remarks:''};
    w.body.innerHTML=`${id?`<div class="meta-line">Created by: <b>${esc(c.created_by||'Unknown')}</b> • Last updated by: <b>${esc(c.updated_by||c.created_by||'Unknown')}</b> • ${esc(c.updated_at||'')}</div>`:'<div class="meta-line">New client — creator and updater recorded automatically.</div>'}<form id="clientForm" class="formgrid">${inp('name','Company Name',c.name,'text',true)}${inp('industry','Industry',c.industry)}${inp('website','Website',c.website||'')}${inp('city','City',c.city)}${inp('state','State',c.state||'')}${inp('account_manager','Account Manager',c.account_manager)}${inp('payment_terms','Payment Terms',c.payment_terms||'')}${inp('status','Status',c.status)}<div class="field full"><label>Remarks</label><textarea name="remarks">${esc(c.remarks)}</textarea></div><div class="actions full"><button class="primary">Save Client</button>${id?'<button type="button" class="danger" id="deleteClientBtn">Delete</button>':''}</div></form>${id?`<div class="card"><div class="toolbar"><h3>Client Operations</h3><div class="actions"><button class="primary small" id="addClientJob">+ Job</button><button class="primary small" id="addClientContract">+ Contract</button><button class="primary small" id="addClientPlacement">+ Placement</button></div></div><div class="muted">Create and manage every related recruitment record directly from this client profile.</div></div><div class="card"><h3>Requirement Users / Contacts</h3><div id="contactList">Loading...</div></div><div id="client360Box">Loading client 360°...</div>`:''}`;
    const form=w.body.querySelector('#clientForm');form.onsubmit=async e=>{e.preventDefault();const o=Object.fromEntries(new FormData(form));await api(id?'/api/clients/'+id:'/api/clients',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();clients()};
    if(!id)return;
    w.body.querySelector('#deleteClientBtn').onclick=async()=>{if(!confirm('Delete client and linked records?'))return;await api('/api/clients/'+id,{method:'DELETE'});w.win.close();clients()};
    w.body.querySelector('#addClientJob').onclick=()=>openJob(null,id);w.body.querySelector('#addClientContract').onclick=()=>openContract(null,id);w.body.querySelector('#addClientPlacement').onclick=()=>openPlacement(null,id);
    const contacts=await api('/api/clients/'+id+'/contacts');w.body.querySelector('#contactList').innerHTML=contacts.map(x=>`<div class="notice"><b>${esc(x.name)}</b> • ${esc(x.designation||'')} • ${esc(x.email||'')} • ${esc(x.phone||'')}</div>`).join('')||'<div class="muted">No contacts.</div>';
    const d=await api('/api/clients/'+id+'/360');w.body.querySelector('#client360Box').innerHTML=`<div class="card"><h3>Client 360°</h3><div class="kpi-grid"><div class="mini-card">Jobs<br><b>${d.jobs.length}</b></div><div class="mini-card">Contracts<br><b>${d.contracts.length}</b></div><div class="mini-card">Placements<br><b>${d.placements.length}</b></div><div class="mini-card">Communications<br><b>${d.communications.length}</b></div></div><h4>Jobs / Requirements</h4>${d.jobs.map(x=>`<div class="notice"><span class="link" onclick="openJob(${x.id})">${esc(x.job_code)} — ${esc(x.title)}</span> • ${esc(x.status)} <button class="secondary small" onclick="openJob(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No jobs.</div>'}<h4>Contracts</h4>${d.contracts.map(x=>`<div class="notice"><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span> • <span class="link" onclick="openJob(${x.job_id})">${esc(x.job||'-')}</span> • ${esc(x.start_date)} to ${esc(x.end_date)} • Profit ₹${Number(x.monthly_profit||0).toLocaleString('en-IN')} <button class="secondary small" onclick="openContract(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No contracts.</div>'}<h4>Placements / Invoices</h4>${d.placements.map(x=>`<div class="notice"><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span> • <span class="link" onclick="openJob(${x.job_id})">${esc(x.job||'-')}</span> • Invoice ${esc(x.invoice_number||'-')} • ₹${Number(x.billing_amount||0).toLocaleString('en-IN')} • ${esc(x.payment_status)} <button class="secondary small" onclick="openPlacement(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No placements/invoices.</div>'}</div>`;
  }catch(e){w.win.alert(String(e.message||e));w.win.close()}
}
async function jobs(){
  await loadOptions();
  let rows=await api('/api/jobs');
  $('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Jobs / Requirements</h3><div class="muted">Open posted jobs, manage requirements and find suitable candidates directly from each job.</div></div><div class="actions"><input id="jobQ" placeholder="Search jobs..."><select id="jobStatus"><option value="">All Status</option>${opts.job_status.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')}</select><button class="primary" onclick="openJob()">+ Requirement</button></div></div><div id="jobTable">${jobTable(rows)}</div></div>`;
  $('#jobQ').oninput=loadJobs;
  $('#jobStatus').onchange=loadJobs;
}
async function loadJobs(){
  let q=encodeURIComponent($('#jobQ')?.value||''),status=encodeURIComponent($('#jobStatus')?.value||'');
  let rows=await api('/api/jobs?q='+q+'&status='+status);$('#jobTable').innerHTML=jobTable(rows);
}
function jobTable(rows){
  return `<div class="table-wrap"><table><tr><th>Job</th><th>Client</th><th>Location</th><th>Experience</th><th>Skills</th><th>Openings</th><th>Target Closure</th><th>Priority</th><th>Status</th><th>Actions</th></tr>${rows.map(j=>`<tr><td><b class="link" onclick="openJob(${j.id})">${esc(j.title)}</b><br><span class="muted">${esc(j.job_code)}</span></td><td>${esc(j.client)}</td><td>${esc(j.location)}</td><td>${j.min_experience??''}${j.max_experience!=null?' - '+j.max_experience:''}</td><td>${esc(j.required_skills)}</td><td>${j.openings??''}</td><td>${esc(j.target_closure)}</td><td>${esc(j.priority)}</td><td><span class="badge">${esc(j.status)}</span></td><td><div class="actions"><button class="primary small" onclick="openJob(${j.id})">Open</button><button class="secondary small" onclick="openJobAndMatch(${j.id})">Find Candidates</button></div></td></tr>`).join('')||'<tr><td colspan="10">No jobs found.</td></tr>'}</table></div>`;
}
async function openJobAndMatch(id){
  await openJob(id);
}
function jobMatchFiltersHTML(j,w){
  const types=opts.employment_type||[], avs=opts.availability||[], sts=opts.candidate_status||[], flags=opts.candidate_flag||[];
  return `<div class="card match-card"><div class="toolbar"><div><h3>Find Suitable Candidates</h3><div class="muted">Job criteria are the defaults. Filter, flag, shortlist, export or email candidates from this window.</div></div><span class="badge">${esc(j.job_code)}</span></div><form id="matchForm" class="filters">${inp('q','Keyword / Skill')}${inp('location','Location',j.location||'')}${inp('experience_min','Min Experience',j.min_experience??'','number')}${inp('experience_max','Max Experience',j.max_experience??'','number')}${inp('notice_max','Max Notice Days',j.notice_requirement??'','number')}${inp('ctc_max','Max Current CTC LPA',j.max_ctc??'','number')}${optsSelect('employment_type','Employment Type',j.employment_type||'',types,false)}${optsSelect('availability','Availability','',avs,false)}${optsSelect('status','Candidate Status','',sts,false)}<div class="field"><label>Include already linked</label><select name="include_linked"><option value="false">No</option><option value="true">Yes</option></select></div><div class="actions full"><button class="primary">Find Suitable Candidates</button><button type="button" class="secondary" id="filterNotWorking">Only Not Working</button><button type="button" class="secondary" id="selectNotWorking">Select Not Working</button><button type="button" class="secondary" id="selectAllMatches">Select All</button><button type="button" class="secondary" id="clearAllMatches">Clear Selection</button><button type="button" class="secondary" id="addSelectedMatches">Add Selected</button><button type="button" class="primary" id="emailSelectedMatches">Email Selected</button><button type="button" class="secondary" id="exportSelectedMatches">Export Selected</button><button type="button" class="secondary" id="exportFlaggedMatches">Export Flagged</button><button type="button" class="secondary" id="exportShortlistedMatches">Export Shortlisted</button><button type="button" class="secondary" id="packSelectedMatches">Submission Pack</button><button type="button" class="secondary" id="openSubmissionHistory">Submission History</button></div></form><div id="matchSummary" class="muted"></div><div id="matchResults"><div class="notice">Run the search to find candidates.</div></div></div>`;
}
function flagOptionsHTML(selected=''){
  const flags=opts.candidate_flag||[];
  return `<select class="match-flag" data-id="" aria-label="Candidate flag"><option value="">No Flag</option>${flags.map(x=>`<option value="${esc(x)}" ${selected===x?'selected':''}>${esc(x)}</option>`).join('')}<option value="__ADD__">+ Add New Flag</option></select>`;
}
function selectedMatchIds(w){return [...w.body.querySelectorAll('.match-check:checked')].map(x=>Number(x.value));}
async function saveMatchMeta(jobId,candidateId,patch,w){
  try{
    const selectedBefore=selectedMatchIds(w);
    const existing=w.matchRows?.find(x=>x.id===Number(candidateId))||{};
    await api('/api/jobs/'+jobId+'/candidate-selection',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_id:Number(candidateId),flag:patch.flag!==undefined?patch.flag:(existing.flag||''),shortlisted:patch.shortlisted!==undefined?patch.shortlisted:!!existing.shortlisted,do_not_submit:patch.do_not_submit!==undefined?patch.do_not_submit:!!existing.do_not_submit,notes:patch.notes||''})});
    Object.assign(existing,patch);
    renderJobMatches(w,w.matchRows||[]);
    selectedBefore.forEach(id=>{const box=w.body.querySelector('.match-check[value="'+id+'"]');if(box&&!box.disabled)box.checked=true;});
  }catch(err){w.win.alert('Could not save candidate flag/shortlist.\n\n'+String(err.message||err));}
}
function triggerChildDownload(win,url){const a=win.document.createElement('a');a.href=url;a.target='_self';a.style.display='none';win.document.body.appendChild(a);a.click();setTimeout(()=>a.remove(),500);}
function jobMatchQuery(w,extra={}){const form=w.body.querySelector('#matchForm');const data=form?Object.fromEntries(new FormData(form)):{};Object.entries(extra).forEach(([k,v])=>{data[k]=v});const qs=new URLSearchParams();Object.entries(data).forEach(([k,v])=>{if(v!==''&&v!=null)qs.set(k,v)});return qs.toString();}
function exportJobMatches(w,jobId,fmt='xlsx',mode='all',ids=[]){let qs=jobMatchQuery(w,{include_linked:'true',candidate_ids:(ids||[]).join(','),view:mode});triggerChildDownload(w.win,'/api/jobs/'+jobId+'/matching-candidates.'+fmt+'?'+qs);}
async function createSubmissionPackFromMatch(w,jobId,ids){if(!ids.length){w.win.alert('Select at least one candidate.');return}try{const r=await fetch('/api/jobs/'+jobId+'/submission-pack',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_ids:ids})});if(!r.ok)throw Error(await r.text());const blob=await r.blob();const url=URL.createObjectURL(blob);triggerChildDownload(w.win,url);setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(e){w.win.alert('Could not create submission pack.\n\n'+String(e.message||e))}}
function findMatchCandidateIds(w,mode){const rows=w.matchRows||[];if(mode==='flagged')return rows.filter(x=>x.flag).map(x=>x.id);if(mode==='shortlisted')return rows.filter(x=>x.shortlisted).map(x=>x.id);return selectedMatchIds(w);}
function renderJobMatches(w,rows){
  const el=w.body.querySelector('#matchResults'); if(!el)return;
  w.matchRows=rows;
  const flags=opts.candidate_flag||[];
  el.innerHTML=`<div class="table-wrap"><table><tr><th></th><th>Match</th><th>Candidate</th><th>Flag</th><th>Shortlist</th><th>Do Not Submit</th><th>Company</th><th>Designation</th><th>Exp</th><th>Notice</th><th>CTC</th><th>Location</th><th>Availability</th><th>Matched Skills / Reason</th><th>Unmatched Skills / Gaps</th><th></th></tr>${rows.map(c=>`<tr class="${c.shortlisted?'row-shortlisted':''}"><td><input class="match-check" type="checkbox" value="${c.id}" ${c.already_linked?'disabled':''}></td><td><span class="match-score">${c.match_score}%</span></td><td><span class="link" onclick="viewCandidate(${c.id})">${esc(c.name)}</span><br><span class="muted">${esc(c.candidate_code)}</span></td><td><select class="match-flag" data-id="${c.id}"><option value="">No Flag</option>${flags.map(x=>`<option value="${esc(x)}" ${c.flag===x?'selected':''}>${esc(x)}</option>`).join('')}<option value="__ADD__">+ Add New Flag</option></select></td><td><input class="match-shortlist" data-id="${c.id}" type="checkbox" ${c.shortlisted?'checked':''}></td><td><input class="match-dns" data-id="${c.id}" type="checkbox" ${c.do_not_submit?'checked':''}></td><td>${esc(c.company)}</td><td>${esc(c.designation)}</td><td>${c.experience??''}</td><td>${c.notice_period??''}</td><td>${c.current_ctc??''}</td><td>${esc(c.city)}</td><td>${esc(c.availability)}</td><td>${esc(c.match_reason)}</td><td>${esc(c.unmatched_skills||'')}</td><td><button class="secondary small" onclick="viewCandidate(${c.id})">Open</button></td></tr>`).join('')||'<tr><td colspan="16">No suitable candidates found with these criteria.</td></tr>'}</table></div>`;
  const eligible=rows.filter(x=>!x.already_linked&&!x.do_not_submit).length;
  const avState=w.body.querySelector('[name=availability]')?.value||'';const filterBtn=w.body.querySelector('#filterNotWorking');if(filterBtn)filterBtn.textContent=String(avState).toLowerCase()==='not working'?'Clear Not Working Filter':'Only Not Working';w.body.querySelector('#matchSummary').textContent=`${rows.length} candidates found • ${eligible} submit-eligible • ${rows.filter(x=>x.shortlisted).length} shortlisted • ${rows.filter(x=>x.flag).length} flagged • linked candidates remain visible only when requested`;
  w.body.querySelector('#filterNotWorking').onclick=()=>{const av=w.body.querySelector('[name=availability]');if(av){av.value='Not Working';}runJobMatch(w,w.jobId);};
  w.body.querySelector('#selectNotWorking').onclick=()=>w.body.querySelectorAll('.match-check:not(:disabled)').forEach(x=>{const r=(w.matchRows||[]).find(y=>y.id===Number(x.value));if(r && String(r.availability||'').toLowerCase()==='not working')x.checked=true;});
  w.body.querySelector('#selectAllMatches').onclick=()=>w.body.querySelectorAll('.match-check:not(:disabled)').forEach(x=>x.checked=true);
  w.body.querySelector('#clearAllMatches').onclick=()=>w.body.querySelectorAll('.match-check').forEach(x=>x.checked=false);
  w.body.querySelector('#addSelectedMatches').onclick=async()=>{await w.bulkAddJobCandidates(w.jobId);const linked=w.body.querySelector('[name=include_linked]');if(linked)linked.value='true';await runJobMatch(w,w.jobId)};
  w.body.querySelector('#emailSelectedMatches').onclick=()=>{const ids=selectedMatchIds(w).filter(id=>!(w.matchRows.find(x=>x.id===id)?.do_not_submit));if(!ids.length){w.win.alert('Select at least one submit-eligible candidate.');return}w.openSubmissionEmail(w.jobId,ids);};
  w.body.querySelector('#exportSelectedMatches').onclick=()=>exportJobMatches(w,w.jobId,'xlsx','all',selectedMatchIds(w));
  w.body.querySelector('#exportFlaggedMatches').onclick=()=>exportJobMatches(w,w.jobId,'xlsx','flagged',findMatchCandidateIds(w,'flagged'));
  w.body.querySelector('#exportShortlistedMatches').onclick=()=>exportJobMatches(w,w.jobId,'xlsx','shortlisted',findMatchCandidateIds(w,'shortlisted'));
  w.body.querySelector('#packSelectedMatches').onclick=()=>createSubmissionPackFromMatch(w,w.jobId,selectedMatchIds(w));
  w.body.querySelector('#openSubmissionHistory').onclick=()=>openSubmissionHistory(w,w.jobId);
  w.body.querySelectorAll('.match-flag').forEach(sel=>sel.onchange=async()=>{let v=sel.value;if(v==='__ADD__'){await addOption('candidate_flag',null);await loadOptions();renderJobMatches(w,w.matchRows);return}await saveMatchMeta(w.jobId,Number(sel.dataset.id),{flag:v},w);});
  w.body.querySelectorAll('.match-shortlist').forEach(ch=>ch.onchange=()=>saveMatchMeta(w.jobId,Number(ch.dataset.id),{shortlisted:ch.checked},w));
  w.body.querySelectorAll('.match-dns').forEach(ch=>ch.onchange=()=>saveMatchMeta(w.jobId,Number(ch.dataset.id),{do_not_submit:ch.checked},w));
}
async function runJobMatch(w,jobId){try{const form=w.body.querySelector('#matchForm');if(!form)return;const qs=jobMatchQuery(w);const rows=await api('/api/jobs/'+jobId+'/matching-candidates?'+qs);renderJobMatches(w,rows);}catch(err){w.win.alert('Could not find suitable candidates.\n\n'+String(err.message||err))}}
async function addJobCandidateFromWindow(w,jobId,candidateId){try{await api('/api/jobs/'+jobId+'/candidates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_id:Number(candidateId),stage:'Sourced'})});w.win.alert('Candidate added to job');await runJobMatch(w,jobId);}catch(err){w.win.alert(String(err.message||err))}}
async function bulkAddJobCandidates(w,jobId){const ids=selectedMatchIds(w);if(!ids.length){w.win.alert('Select at least one candidate.');return}let added=0,failed=0;for(const id of ids){try{await api('/api/jobs/'+jobId+'/candidates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_id:id,stage:'Sourced'})});added++;}catch(_){failed++;}}w.win.alert(`Added ${added} candidate(s) to the job.${failed?`\nSkipped ${failed} candidate(s).`:''}`);await runJobMatch(w,jobId);}
async function openSubmissionHistory(parentW,jobId){const w=rememberWindow(makeWindow('Submission History','SubmissionHistory'));if(!w)return;try{const rows=await api('/api/jobs/'+jobId+'/submissions');w.body.innerHTML='<h3>Submission History</h3>'+rows.map(x=>'<div class=\"card\"><div><b>'+esc(x.subject)+'</b> <span class=\"badge\">'+esc(x.status)+'</span></div><div class=\"muted\">'+esc(x.created_at)+' • To: '+esc(x.to)+'</div><div class=\"muted\">Candidates: '+x.candidates.map(c=>esc(c.candidate)).join(', ')+'</div>'+(x.error?'<div class=\"danger-text\">'+esc(x.error)+'</div>':'')+'</div>').join('')||'<div class=\"notice\">No submission history for this requirement.</div>'; }catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function openSubmissionEmail(parentW,jobId,candidateIds){
  const w=rememberWindow(makeWindow('Email Candidate Submission','SubmissionEmail'));if(!w)return;
  try{
    const job=await api('/api/jobs/'+jobId),contacts=job.client_id?await api('/api/clients/'+job.client_id+'/contacts'):[];
    const rows=(parentW.matchRows||[]).filter(c=>candidateIds.includes(c.id));
    const subject=`${job.title} – Candidate Submissions`;
    w.body.innerHTML=`<form id="emailSubmissionForm" class="formgrid"><div class="field full"><label>Requirement</label><input value="${esc(job.title)} (${esc(job.job_code)})" disabled></div><div class="field full"><label>To — Requirement Users</label><div class="contact-box">${contacts.length?contacts.map(c=>`<label class="checkline"><input type="checkbox" name="contact_id" value="${c.id}" ${c.email?'':'disabled'}> ${esc(c.name)} — ${esc(c.designation)} — ${esc(c.email||'No email')}</label>`).join(''):'<span class="muted">No client contacts with email addresses. You can add recipients below.</span>'}</div></div>${inp('to_emails','Additional To Emails')}${inp('cc_emails','CC Emails')}${inp('subject','Subject',subject)}<div class="field full"><label>Message</label><textarea name="body" rows="9">Dear Team,\n\nPlease find below the shortlisted candidates for the ${esc(job.title)} requirement.\n\nKindly review and share your feedback / interview availability.\n\nRegards,\n${esc(job.recruiter||settingsCompanyFallback())}</textarea></div><div class="field"><label><input type="checkbox" name="attach_resumes" checked> Attach latest resumes</label></div><div class="field full"><label>Selected Candidates (${rows.length})</label><div class="notice">${rows.map(c=>`${esc(c.name)} — ${c.match_score}%${c.flag?' • '+esc(c.flag):''}${c.shortlisted?' • Shortlisted':''}`).join('<br>')}</div></div><div class="actions full"><button class="primary">Send Email</button><button type="button" class="secondary" id="previewEmail">Preview</button></div><div id="emailResult"></div></form>`;
    w.body.querySelector('#previewEmail').onclick=()=>w.win.alert(w.body.querySelector('[name="body"]').value);
    w.body.querySelector('#emailSubmissionForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);const contact_ids=[...w.body.querySelectorAll('[name="contact_id"]:checked')].map(x=>Number(x.value));const payload={contact_ids,to_emails:String(f.get('to_emails')||'').split(/[;,\\n]+/).map(x=>x.trim()).filter(Boolean),cc_emails:String(f.get('cc_emails')||'').split(/[;,\\n]+/).map(x=>x.trim()).filter(Boolean),candidate_ids:candidateIds,subject:f.get('subject'),body:f.get('body'),attach_resumes:f.get('attach_resumes')==='on'};try{const r=await api('/api/jobs/'+jobId+'/submissions/email',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});w.body.querySelector('#emailResult').innerHTML=`<div class="notice">Email sent to ${esc(r.sent_to.join(', '))}. Candidates sent: ${r.candidates_sent}.${r.blocked?.length?` Blocked: ${esc(r.blocked.join(', '))}`:''}</div>`;}catch(err){w.body.querySelector('#emailResult').innerHTML=`<div class="notice danger-text">${esc(err.message||err)}</div>`}};
  }catch(e){w.win.alert(String(e.message||e));w.win.close();}
}
function settingsCompanyFallback(){return 'RecruitIQ Recruitment Team'}

async function openJob(id=null,clientId=null){
  const w=rememberWindow(makeWindow((id?'Edit':'New')+' Requirement','Requirement'));
  if(!w)return;
  try{
    await loadOptions();
    let clientsRows=await api('/api/clients'),jobsRows=await api('/api/jobs');
    let j=id?jobsRows.find(x=>x.id===id):{client_id:clientId||'',title:'',department:'',location:'',work_mode:'Hybrid',min_experience:'',max_experience:'',required_skills:'',preferred_skills:'',min_ctc:'',max_ctc:'',openings:1,target_closure:'',employment_type:'Permanent',contract_duration:'',notice_requirement:'',recruiter:'',priority:'Medium',status:'Open',description:'',remarks:''};
    w.body.innerHTML=`${id?`<div class="actions"><button class="secondary" id="jobHistoryBtn">History</button></div><div class="meta-line">Created by: <b>${esc(j.created_by||'Unknown')}</b> • Last updated by: <b>${esc(j.updated_by||j.created_by||'Unknown')}</b> • ${esc(j.updated_at||'')}</div>`:'<div class="meta-line">New requirement — creator and updater will be recorded automatically.</div>'}<form id="jobForm" class="formgrid"><div class="field"><label>Client</label><select name="client_id"><option value="">No client / select later</option>${clientsRows.map(c=>`<option value="${c.id}" ${String(j.client_id)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div>${inp('title','Job Title',j.title,'text',true)}${inp('department','Department',j.department)}${inp('location','Location',j.location)}${optsSelect('work_mode','Work Mode',j.work_mode,opts.work_mode)}${inp('min_experience','Min Experience',j.min_experience,'number')}${inp('max_experience','Max Experience',j.max_experience,'number')}${inp('required_skills','Required Skills',j.required_skills)}${inp('preferred_skills','Preferred Skills',j.preferred_skills)}${inp('min_ctc','Min CTC LPA',j.min_ctc,'number')}${inp('max_ctc','Max CTC LPA',j.max_ctc,'number')}${inp('openings','Openings',j.openings,'number')}${inp('open_date','Open Date',j.open_date,'date')}${inp('target_closure','Target Closure',j.target_closure,'date')}${optsSelect('employment_type','Employment Type',j.employment_type,opts.employment_type)}${inp('contract_duration','Contract Duration',j.contract_duration)}${inp('notice_requirement','Notice Requirement',j.notice_requirement,'number')}${inp('recruiter','Recruiter',j.recruiter)}${optsSelect('priority','Priority',j.priority,opts.priority)}${optsSelect('status','Status',j.status,opts.job_status)}<div class="field full"><label>Description</label><textarea name="description">${esc(j.description||'')}</textarea></div><div class="field full"><label>Remarks</label><textarea name="remarks">${esc(j.remarks||'')}</textarea></div><div class="actions full"><button class="primary">Save</button>${id?`<button type="button" class="danger" id="deleteJobBtn">Delete</button>`:''}</div></form>${id?`<h3>Pipeline</h3><div id="pipeline">Loading...</div>${jobMatchFiltersHTML(j,w)}`:''}`;
    const form=w.body.querySelector('#jobForm');
    form.onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(form));o.client_id=o.client_id?Number(o.client_id):null;['min_experience','max_experience','min_ctc','max_ctc','openings','notice_requirement'].forEach(k=>{o[k]=(o[k]===undefined||o[k]==='')?null:Number(o[k])});try{await api(id?'/api/jobs/'+id:'/api/jobs',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.alert('Requirement saved');w.win.close();jobs()}catch(err){w.win.alert('Could not save requirement.\n\n'+String(err.message||err))}};
    if(id){w.jobId=id;w.body.querySelector('#deleteJobBtn').onclick=()=>deleteJob(id,w.id);w.body.querySelector('#jobHistoryBtn').onclick=()=>openEntityHistory('Job',id);let rows=await api('/api/jobs/'+id+'/candidates');w.body.querySelector('#pipeline').innerHTML=tableRows(rows,[['candidate','Candidate'],['stage','Stage'],['submitted_at','Submitted'],['feedback','Feedback']],'viewCandidate');const related=await api('/api/jobs/'+id+'/360');w.body.querySelector('#pipeline').insertAdjacentHTML('beforebegin',`<div class="card"><h3>Requirement 360°</h3><div class="kpi-grid"><div class="mini-card">Candidates<br><b>${related.candidates.length}</b></div><div class="mini-card">Interviews<br><b>${related.interviews.length}</b></div><div class="mini-card">Offers<br><b>${related.offers.length}</b></div><div class="mini-card">Contracts<br><b>${related.contracts.length}</b></div><div class="mini-card">Placements<br><b>${related.placements.length}</b></div></div><h4>Interviews</h4>${related.interviews.map(x=>`<div class="notice"><span class="link" onclick="viewCandidate(${x.candidate_id||0})">${esc(x.candidate)}</span> • ${esc(x.round)} • ${esc(x.status)} <button class="secondary small" onclick="openInterview(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No interviews.</div>'}<h4>Offers</h4>${related.offers.map(x=>`<div class="notice"><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span> • ${esc(x.company||'')} • ${esc(x.status)} <button class="secondary small" onclick="openOffer(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No offers.</div>'}<h4>Contracts</h4>${related.contracts.map(x=>`<div class="notice"><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span> • Profit ₹${Number(x.monthly_profit||0).toLocaleString('en-IN')} <button class="secondary small" onclick="openContract(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No contracts.</div>'}<h4>Placements / Invoices</h4>${related.placements.map(x=>`<div class="notice"><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span> • Invoice ${esc(x.invoice_number||'-')} • ${esc(x.payment_status)} <button class="secondary small" onclick="openPlacement(${x.id})">View / Edit</button></div>`).join('')||'<div class="muted">No placements.</div>'}</div>`);const mf=w.body.querySelector('#matchForm');if(mf){mf.onsubmit=e=>{e.preventDefault();runJobMatch(w,id)};}}
  }catch(err){w.win.alert('Could not load requirement.\n\n'+String(err.message||err));w.win.close()}
}
async function deleteJob(id,wid){if(confirm('Delete requirement?')){await api('/api/jobs/'+id,{method:'DELETE'});closeWin(wid);jobs()}}
async function interviews(){let rows=await api('/api/interviews');$('#content').innerHTML=`<div class="card"><h3>Interviews</h3>${tableRows(rows,[['candidate','Candidate'],['job','Job'],['scheduled_at','Scheduled'],['round','Round'],['interviewer','Interviewer'],['status','Status'],['feedback','Feedback']],'viewCandidate')}</div>`}
async function offers(){let rows=await api('/api/offers');$('#content').innerHTML=`<div class="card"><h3>Offers</h3>${tableRows(rows,[['candidate','Candidate'],['job','Job'],['offer_date','Offer Date'],['salary','Salary'],['joining_date','Joining'],['status','Status'],['decline_reason','Decline Reason']],'viewCandidate')}</div>`}
async function contracts(){const rows=await api('/api/contracts');$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Contract Lifecycle</h3><div class="muted">Full lifecycle, client/company, job, candidate, profit and history.</div></div><button class="primary" onclick="openContract()">+ Contract</button></div><div class="filters"><div class="field"><label>Filter</label><input id="contractFilter" placeholder="Candidate / Company / Job / Status"></div><div class="field"><label>Status</label><select id="contractStatusFilter"><option value="">All</option>${['Active','Expiring Soon','Expired','Closed'].map(x=>`<option>${x}</option>`).join('')}</select></div><div class="actions"><button class="secondary" id="exportContracts">Export CSV</button></div></div><div id="contractTable"></div></div>`;const render=()=>{let r=filterRows(rows,$('#contractFilter').value);if($('#contractStatusFilter').value)r=r.filter(x=>x.status===$('#contractStatusFilter').value);$('#contractTable').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Candidate</th><th>Company</th><th>Job</th><th>Start</th><th>End</th><th>Salary</th><th>Billing</th><th>Monthly Profit</th><th>Skills</th><th>Education</th><th>Renewal</th><th>Status</th><th>Actions</th></tr></thead><tbody>${r.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span></td><td>${esc(x.client)}</td><td>${x.job_id?`<span class="link" onclick="openJob(${x.job_id})">${esc(x.job)}</span>`:'-'}</td><td>${esc(x.start_date)}</td><td>${esc(x.end_date)}</td><td>${x.salary??''}</td><td>${x.billing_rate??''}</td><td>₹${Number(x.monthly_profit||0).toLocaleString('en-IN')}</td><td>${esc(x.skills||'-')}</td><td>${esc(x.education||'-')}</td><td>${esc(x.renewal_status)}</td><td>${esc(x.status)}</td><td><button class="secondary small" onclick="openContract(${x.id})">View / Edit</button><button class="secondary small" onclick="openContractProfit(${x.id})">Profit</button><button class="danger small" onclick="deleteContract(${x.id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="11">No contracts.</td></tr>'}</tbody></table></div>`};$('#contractFilter').oninput=render;$('#contractStatusFilter').onchange=render;$('#exportContracts').onclick=()=>exportTableCSV('RecruitIQ_Contracts.csv',['Candidate','Company','Job','Start','End','Salary','Billing','Monthly Profit','Renewal','Status'],rows.map(x=>[x.candidate,x.client,x.job,x.start_date,x.end_date,x.salary,x.billing_rate,x.monthly_profit,x.renewal_status,x.status]));render()}
async function deleteContract(id){if(!confirm('Delete this contract and lifecycle history?'))return;await api('/api/contracts/'+id,{method:'DELETE'});contracts()}
async function openContract(id=null,clientId=null){const w=rememberWindow(makeWindow((id?'View / Edit ':'New ')+'Contract','Contract'));if(!w)return;try{await loadOptions();const [cs,cls,js,rows]=await Promise.all([api('/api/candidates'),api('/api/clients'),api('/api/jobs'),api('/api/contracts')]);const old=id?(rows.find(x=>x.id===id)||await api('/api/contracts/'+id)):{};const d=id?await api('/api/contracts/'+id):{};const x={...old,...d};w.body.innerHTML=`<div class="card"><h3>${id?'Contract Lifecycle':'New Contract'}</h3><div class="muted">Candidate, company, job, dates, renewal, bench and profitability.</div></div><form id="contractForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id" required>${cs.map(c=>`<option value="${c.id}" ${String(x.candidate_id)===String(c.id)?'selected':''}>${esc(c.name)} — ${esc(c.candidate_code)}</option>`).join('')}</select></div><div class="field"><label>Company / Client</label><select name="client_id"><option value="">None</option>${cls.map(c=>`<option value="${c.id}" ${String(x.client_id??clientId)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Job</label><select name="job_id"><option value="">None</option>${js.map(j=>`<option value="${j.id}" ${String(x.job_id)===String(j.id)?'selected':''}>${esc(j.job_code)} — ${esc(j.title)}</option>`).join('')}</select></div>${inp('start_date','Start',x.start_date||'','date')}${inp('end_date','End',x.end_date||'','date')}${inp('salary','Salary',x.salary??'','number')}${inp('billing_rate','Billing Rate',x.billing_rate??'','number')}${inp('notice_period','Notice',x.notice_period??'','number')}${inp('renewal_date','Renewal Date',x.renewal_date||'','date')}${optsSelect('renewal_status','Renewal Status',x.renewal_status||'Not Started',['Not Started','Discussing','Renewal Confirmed','Renewal Rejected','Candidate Leaving'],false)}${optsSelect('status','Status',x.status||'Active',['Active','Expiring Soon','Expired','Closed'],false)}${optsSelect('bench_status','Bench Status',x.bench_status||'Not Bench',['Not Bench','On Bench','Redeployment Pending','Redeployed'],false)}${optsSelect('resource_status','Resource Status',x.resource_status||'Active',['Active','Notice','Available','Bench','Exited'],false)}${inp('exit_date','Exit Date',x.exit_date||'','date')}${inp('exit_reason','Exit Reason',x.exit_reason||'')}<div class="field full"><label>Notes</label><textarea name="notes">${esc(x.notes||'')}</textarea></div><div class="actions full"><button class="primary">Save Contract</button>${id?'<button type="button" class="secondary" id="profitBtn">Profit</button><button type="button" class="danger" id="deleteContractBtn">Delete</button>':''}</div></form>${id?`<div class="card"><h3>Lifecycle History</h3>${(x.history||[]).map(h=>`<div class="notice"><b>${esc(h.event_type)}</b> • ${esc(h.event_date)} • ${esc(h.old_status)} → ${esc(h.new_status)}<br>${esc(h.notes)}</div>`).join('')||'<div class="muted">No history.</div>'}</div>`:''}`;w.body.querySelector('#contractForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));['candidate_id','client_id','job_id','salary','billing_rate','notice_period'].forEach(k=>{o[k]=o[k]?Number(o[k]):null});await api(id?'/api/contracts/'+id:'/api/contracts',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();contracts()};if(id){w.body.querySelector('#profitBtn').onclick=()=>openContractProfit(id);w.body.querySelector('#deleteContractBtn').onclick=()=>deleteContract(id)}}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function openContractProfit(id){const x=await api('/api/contracts/'+id+'/profit');const w=rememberWindow(makeWindow('Contract Profitability','ContractProfit'));if(!w)return;w.body.innerHTML=`<h2>Contract Profitability</h2><div class="grid"><div class="mini-card">Candidate<br><b>${esc(x.candidate)}</b></div><div class="mini-card">Company<br><b>${esc(x.client)}</b></div><div class="mini-card">Job<br><b>${esc(x.job)}</b></div><div class="mini-card">Monthly Profit<br><b>₹${Number(x.monthly_profit||0).toLocaleString('en-IN')}</b></div><div class="mini-card">Annual Profit<br><b>₹${Number(x.annual_profit||0).toLocaleString('en-IN')}</b></div></div>`}

async function openContract(){
  const w=rememberWindow(makeWindow('New Contract','Contract'));if(!w)return;
  try{await loadOptions();let cs=await api('/api/candidates'),cls=await api('/api/clients');w.body.innerHTML=`<form id="contractForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id" required>${cs.map(c=>`<option value="${c.id}">${esc(c.name)} — ${esc(c.candidate_code)}</option>`).join('')}</select></div><div class="field"><label>Client</label><select name="client_id"><option value="">None</option>${cls.map(c=>`<option value="${c.id}">${esc(c.name)}</option>`).join('')}</select></div>${inp('start_date','Start','', 'date')}${inp('end_date','End','', 'date')}${inp('salary','Salary','','number')}${inp('billing_rate','Billing Rate','','number')}${inp('notice_period','Notice','','number')}${inp('renewal_date','Renewal Date','','date')}${inp('renewal_status','Renewal Status','Not Started')}${inp('status','Status','Active')}<div class="field full"><label>Notes</label><textarea name="notes"></textarea></div><div class="actions full"><button class="primary">Save</button></div></form>`;w.body.querySelector('#contractForm').onsubmit=async e=>{e.preventDefault();try{let o=Object.fromEntries(new FormData(e.target));['candidate_id','client_id','salary','billing_rate','notice_period'].forEach(k=>{o[k]=(o[k]===undefined||o[k]==='')?null:Number(o[k])});await api('/api/contracts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.alert('Contract saved');w.win.close();contracts()}catch(err){w.win.alert('Could not save contract.\n\n'+String(err.message||err))}}}catch(err){w.win.alert(String(err.message||err));w.win.close()}}
async function placements(){const rows=await api('/api/placements');$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Placements & Revenue</h3><div class="muted">Candidate, company, job, invoice, payment, guarantee and replacement details.</div></div><button class="primary" onclick="openPlacement()">+ Placement</button></div><div class="filters"><div class="field"><label>Filter</label><input id="placementFilter" placeholder="Candidate / Company / Job / Invoice / Status"></div><div class="field"><label>Payment</label><select id="placementPayment"><option value="">All</option>${['Pending','Part Paid','Paid','Overdue'].map(x=>`<option>${x}</option>`).join('')}</select></div><div class="actions"><button class="secondary" id="exportPlacements">Export CSV</button></div></div><div id="placementTable"></div></div>`;const render=()=>{let r=filterRows(rows,$('#placementFilter').value);if($('#placementPayment').value)r=r.filter(x=>x.payment_status===$('#placementPayment').value);$('#placementTable').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Candidate</th><th>Company</th><th>Job</th><th>Joining</th><th>Salary</th><th>Billing</th><th>Fee</th><th>Skills</th><th>Education</th><th>Invoice</th><th>Payment</th><th>Guarantee</th><th>Actions</th></tr></thead><tbody>${r.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span></td><td>${esc(x.client)}</td><td>${x.job_id?`<span class="link" onclick="openJob(${x.job_id})">${esc(x.job)}</span>`:'-'}</td><td>${esc(x.joining_date)}</td><td>${x.salary??''}</td><td>${x.billing_amount??''}</td><td>${x.recruitment_fee??''}</td><td>${esc(x.skills||'-')}</td><td>${esc(x.education||'-')}</td><td>${esc(x.invoice_number||'-')}</td><td>${esc(x.payment_status)}</td><td>${esc(x.guarantee_end)}</td><td><button class="secondary small" onclick="openPlacement(${x.id})">View / Edit</button><button class="danger small" onclick="deletePlacement(${x.id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="11">No placements.</td></tr>'}</tbody></table></div>`};$('#placementFilter').oninput=render;$('#placementPayment').onchange=render;$('#exportPlacements').onclick=()=>exportTableCSV('RecruitIQ_Placements.csv',['Candidate','Company','Job','Joining','Salary','Billing','Fee','Invoice','Payment','Guarantee'],rows.map(x=>[x.candidate,x.client,x.job,x.joining_date,x.salary,x.billing_amount,x.recruitment_fee,x.invoice_number,x.payment_status,x.guarantee_end]));render()}
async function deletePlacement(id){if(!confirm('Delete this placement and invoice record?'))return;await api('/api/placements/'+id,{method:'DELETE'});placements()}
async function openPlacement(id=null,clientId=null){const w=rememberWindow(makeWindow((id?'View / Edit ':'New ')+'Placement','Placement'));if(!w)return;try{await loadOptions();const [cs,cls,js,rows]=await Promise.all([api('/api/candidates'),api('/api/clients'),api('/api/jobs'),api('/api/placements')]);const old=id?(rows.find(x=>x.id===id)||await api('/api/placements/'+id)):{};const x={...old,...(id?await api('/api/placements/'+id):{})};w.body.innerHTML=`<div class="card"><h3>${id?'Placement / Invoice Details':'New Placement'}</h3><div class="muted">Candidate, company, job, invoice, billing, payment, guarantee and replacement.</div></div><form id="placementForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id" required>${cs.map(c=>`<option value="${c.id}" ${String(x.candidate_id)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Company / Client</label><select name="client_id"><option value="">None</option>${cls.map(c=>`<option value="${c.id}" ${String(x.client_id??clientId)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Job</label><select name="job_id"><option value="">None</option>${js.map(j=>`<option value="${j.id}" ${String(x.job_id)===String(j.id)?'selected':''}>${esc(j.job_code)} — ${esc(j.title)}</option>`).join('')}</select></div>${inp('joining_date','Joining',x.joining_date||'','date')}${inp('salary','Salary',x.salary??'','number')}${inp('billing_amount','Billing Amount',x.billing_amount??'','number')}${inp('recruitment_fee','Recruitment Fee',x.recruitment_fee??'','number')}${inp('invoice_number','Invoice Number',x.invoice_number||'')}${inp('invoice_date','Invoice Date',x.invoice_date||'','date')}${inp('payment_due_date','Payment Due',x.payment_due_date||'','date')}${optsSelect('payment_status','Payment Status',x.payment_status||'Pending',opts.payment_status,false)}${inp('guarantee_end','Guarantee End',x.guarantee_end||'','date')}${inp('replacement_status','Replacement Status',x.replacement_status||'Not Applicable')}<div class="field full"><label>Remarks</label><textarea name="remarks">${esc(x.remarks||'')}</textarea></div><div class="actions full"><button class="primary">${id?'Save Changes':'Save Placement'}</button>${id?'<button type="button" class="danger" id="deletePlacementBtn">Delete</button>':''}</div></form>`;w.body.querySelector('#placementForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));['candidate_id','client_id','job_id','salary','billing_amount','recruitment_fee'].forEach(k=>{o[k]=o[k]?Number(o[k]):null});await api(id?'/api/placements/'+id:'/api/placements',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();placements()};if(id)w.body.querySelector('#deletePlacementBtn').onclick=()=>deletePlacement(id)}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function openPlacement(id=null,clientId=null){const w=rememberWindow(makeWindow((id?'View / Edit ':'New ')+'Placement','Placement'));if(!w)return;try{await loadOptions();const [cs,cls,js,rows]=await Promise.all([api('/api/candidates'),api('/api/clients'),api('/api/jobs'),api('/api/placements')]);const old=id?(rows.find(x=>x.id===id)||await api('/api/placements/'+id)):{};const x={...old,...(id?await api('/api/placements/'+id):{})};w.body.innerHTML=`<div class="card"><h3>${id?'Placement / Invoice Details':'New Placement'}</h3><div class="muted">Candidate, company, job, invoice, billing, payment, guarantee and replacement.</div></div><form id="placementForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id" required>${cs.map(c=>`<option value="${c.id}" ${String(x.candidate_id)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Company / Client</label><select name="client_id"><option value="">None</option>${cls.map(c=>`<option value="${c.id}" ${String(x.client_id??clientId)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Job</label><select name="job_id"><option value="">None</option>${js.map(j=>`<option value="${j.id}" ${String(x.job_id)===String(j.id)?'selected':''}>${esc(j.job_code)} — ${esc(j.title)}</option>`).join('')}</select></div>${inp('joining_date','Joining',x.joining_date||'','date')}${inp('salary','Salary',x.salary??'','number')}${inp('billing_amount','Billing Amount',x.billing_amount??'','number')}${inp('recruitment_fee','Recruitment Fee',x.recruitment_fee??'','number')}${inp('invoice_number','Invoice Number',x.invoice_number||'')}${inp('invoice_date','Invoice Date',x.invoice_date||'','date')}${inp('payment_due_date','Payment Due',x.payment_due_date||'','date')}${optsSelect('payment_status','Payment Status',x.payment_status||'Pending',opts.payment_status,false)}${inp('guarantee_end','Guarantee End',x.guarantee_end||'','date')}${inp('replacement_status','Replacement Status',x.replacement_status||'Not Applicable')}<div class="field full"><label>Remarks</label><textarea name="remarks">${esc(x.remarks||'')}</textarea></div><div class="actions full"><button class="primary">${id?'Save Changes':'Save Placement'}</button>${id?'<button type="button" class="danger" id="deletePlacementBtn">Delete</button>':''}</div></form>`;w.body.querySelector('#placementForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));['candidate_id','client_id','job_id','salary','billing_amount','recruitment_fee'].forEach(k=>{o[k]=o[k]?Number(o[k]):null});await api(id?'/api/placements/'+id:'/api/placements',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();placements()};if(id)w.body.querySelector('#deletePlacementBtn').onclick=()=>deletePlacement(id)}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function documents(){let rows=await api('/api/documents');$('#content').innerHTML=`<div class="card"><div class="toolbar"><h3>Document Vault</h3><input id="dq" placeholder="Search filename" oninput="loadDocs()"></div><div id="docs">${documentTable(rows)}</div></div>`}
async function loadDocs(){let rows=await api('/api/documents?q='+encodeURIComponent($('#dq').value));$('#docs').innerHTML=documentTable(rows)}
function documentTable(rows){return `<div class="table-wrap"><table><tr><th>Document</th><th>Candidate</th><th>Category</th><th>Version</th><th>Expiry</th><th>Size</th><th></th></tr>${rows.map(d=>`<tr><td>${esc(d.filename)}</td><td class="link" onclick="viewCandidate(${d.candidate_id})">${esc(d.candidate)}</td><td>${esc(d.category)}</td><td>v${d.version}</td><td>${esc(d.expiry_date)}</td><td>${(d.size/1024).toFixed(1)} KB</td><td><a class="secondary" href="/api/documents/${d.id}/download">Open</a></td></tr>`).join('')||'<tr><td colspan="7">No documents.</td></tr>'}</table></div>`}
async function importexport(){let s=await api('/api/settings');$('#content').innerHTML=`<div class="grid"><div class="card"><h3>Candidate Import</h3><input id="imp" type="file" accept=".xlsx,.csv"><div class="actions"><button class="primary" onclick="previewImport()">Preview</button></div><div id="impResult"></div></div><div class="card"><h3>Templates</h3>${['candidates','jobs','clients','contracts','placements','interviews'].map(x=>`<p><a class="secondary" href="/api/templates/${x}.xlsx">Download ${x} template</a></p>`).join('')}</div><div class="card"><h3>Backup</h3><p class="muted">Database + document storage.</p><button class="primary" onclick="backup()">Create Backup</button></div></div>`}
async function previewImport(){let f=$('#imp').files[0];if(!f)return alert('Select file');let fd=new FormData();fd.append('file',f);let r=await api('/api/import/candidates/preview',{method:'POST',body:fd});window.importFile=f;$('#impResult').innerHTML=`<div class="notice">Rows: ${r.rows}<br>Detected mapping: ${Object.entries(r.mapping).map(x=>x[0]+' → '+x[1]).join(', ')}</div><button class="primary" onclick="doImport()">Import</button>`}
async function doImport(){let fd=new FormData();fd.append('file',window.importFile);let r=await api('/api/import/candidates',{method:'POST',body:fd});$('#impResult').innerHTML=`<div class="notice">Created: ${r.created} | Updated: ${r.updated} | Errors: ${r.errors}</div>`}
async function backup(){let r=await api('/api/backup',{method:'POST'});alert('Backup: '+r.filename)}
async function alerts(){let rows=await api('/api/alerts');$('#content').innerHTML=`<div class="card"><div class="toolbar"><h3>Alert Center</h3><button class="primary" onclick="runAlerts()">Run Alert Check</button></div>${tableRows(rows,[['type','Type'],['candidate','Candidate'],['date','Date'],['days','Days Remaining'],['document','Document'],['action','Action']],'viewCandidate')}</div>`}
async function runAlerts(){let r=await api('/api/alerts/run',{method:'POST'});alert('Alert check complete. Telegram sent: '+r.sent)}
async function openDashboardContracts(){let w=rememberWindow(makeWindow('Contracts expiring ≤30 days','Contracts'));if(!w)return;try{let rows=await api('/api/dashboard/contracts');w.body.innerHTML=tableRows(rows,[['name','Candidate'],['company','Company'],['contract_end','Contract End'],['employment_type','Employment'],['status','Status']],'viewCandidate')}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function openDashboardFollowups(){let w=rememberWindow(makeWindow('Follow-ups Due','Followups'));if(!w)return;try{let rows=await api('/api/dashboard/followups');w.body.innerHTML=tableRows(rows.map(x=>({id:x.candidate_id,name:x.candidate,action:x.next_action,date:x.date,recruiter:x.recruiter,notes:x.notes})),[['name','Candidate'],['action','Action'],['date','Due'],['recruiter','Recruiter'],['notes','Notes']],'viewCandidate')}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function audit(){let rows=await api('/api/audit');const users=[...new Set(rows.map(r=>r.username).filter(Boolean))];$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Audit Log</h3><div class="muted">Who changed what, when, and from which LAN address. Field-level changes are retained for business records.</div></div><div class="actions"><select id="auditUser"><option value="">All Users</option>${users.map(u=>`<option>${esc(u)}</option>`).join('')}</select><input id="auditQ" placeholder="Entity / action" oninput="filterAudit()"></div></div><div class="table-wrap"><table><thead><tr><th>Time</th><th>User</th><th>Action</th><th>Entity</th><th>ID</th><th>Changes / Details</th><th>IP</th></tr></thead><tbody id="auditBody">${auditRowsHtml(rows)}</tbody></table></div></div>`;window._auditRows=rows;}
function auditRowsHtml(rows){return rows.map(r=>`<tr><td>${esc(r.created_at)}</td><td><b>${esc(r.username)}</b></td><td><span class="badge">${esc(r.action)}</span></td><td>${esc(r.entity)}</td><td>${esc(r.entity_id)}</td><td><div class="audit-changes">${fmtAuditDetails(r.details)}</div></td><td>${esc(r.ip_address)}</td></tr>`).join('')||'<tr><td colspan="7">No audit records.</td></tr>'}
function filterAudit(){const u=$('#auditUser').value.toLowerCase(),q=$('#auditQ').value.toLowerCase();let rows=(window._auditRows||[]).filter(r=>(!u||r.username.toLowerCase()===u)&&(!q||`${r.entity} ${r.action} ${r.details}`.toLowerCase().includes(q)));$('#auditBody').innerHTML=auditRowsHtml(rows)}
async function openInterviewSummary(id){const w=rememberWindow(makeWindow('Interview History & Summary','InterviewSummary'));if(!w)return;try{const x=await api('/api/interviews/'+id+'/summary');const statusEvents=await api('/api/interviews/'+id+'/status-history');const body=`Interview Summary\nCandidate: ${x.candidate}\nCompany: ${x.company||'-'}\nRequirement: ${x.job||'-'}\n\n${x.rounds.map((r,i)=>`Round ${i+1}: ${r.round} | ${r.scheduled_at} | ${r.interviewer} | ${r.status} | Score ${r.score??'-'}\n${r.feedback||''}\nClient: ${r.client_feedback||''}\nCandidate: ${r.candidate_feedback||''}`).join('\n\n')}`;w.body.innerHTML=`<div class="card"><h2>Interview History & Summary</h2><p><b>Candidate:</b> ${esc(x.candidate)} • <b>Company:</b> ${esc(x.company||'-')} • <b>Job:</b> ${esc(x.job||'-')}</p></div><div class="table-wrap"><table><thead><tr><th>Round</th><th>Date</th><th>Interviewer</th><th>Status</th><th>Score</th><th>Feedback</th></tr></thead><tbody>${x.rounds.map(r=>`<tr><td>${esc(r.round)}</td><td>${esc(r.scheduled_at)}</td><td>${esc(r.interviewer)}</td><td>${esc(r.status)}</td><td>${r.score??''}</td><td>${esc(r.feedback||r.client_feedback||'')}</td></tr>`).join('')}</tbody></table></div>${interviewStatusHistoryTable(statusEvents)}<div class="actions"><button class="secondary" id="copySummary">Copy Summary</button><button class="primary" id="sendSummary">Send to Candidate / Company</button></div><div id="summaryResult" class="muted"></div>`;w.body.querySelector('#copySummary').onclick=async()=>{await navigator.clipboard.writeText(body);w.body.querySelector('#summaryResult').textContent='Summary copied.'};w.body.querySelector('#sendSummary').onclick=()=>openSummaryEmail(w,id,x,body)}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function openSummaryEmail(parent,id,x,body){const w=rememberWindow(makeWindow('Send Interview Summary','SummaryEmail'));if(!w)return;w.body.innerHTML=`<form id="summaryEmailForm" class="formgrid"><div class="field full"><label>Recipient Email(s)</label><input name="to" value="${esc(x.candidate_email||'')}" placeholder="candidate@...; hr@company.com" required></div>${inp('subject','Subject',`Interview Summary - ${x.candidate} - ${x.job}`)}<div class="field full"><label>Summary</label><textarea name="body" rows="16">${esc(body)}</textarea></div><div class="actions full"><button class="primary">Send Summary</button></div><div id="sendResult" class="muted"></div></form>`;w.body.querySelector('#summaryEmailForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{const r=await api('/api/interviews/'+id+'/summary/email',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({to:f.get('to'),subject:f.get('subject'),body:f.get('body')})});w.body.querySelector('#sendResult').textContent='Sent to '+r.sent_to.join(', ')}catch(err){w.body.querySelector('#sendResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}
async function settings(){
  let s=await api('/api/settings');
  $('#content').innerHTML=`<div class="grid">
    <div class="card"><h3>System</h3><p>Database: <b>${esc(s.database)}</b></p><p>Document Storage: <b>${esc(s.document_root)}</b></p><p>Backup: <b>${esc(s.backup_root)}</b></p><p>Company: <b>${esc(s.company_name)}</b></p></div>
    <div class="card"><h3>Telegram</h3><form id="tg"><label><input type="checkbox" name="enabled" ${s.telegram_enabled?'checked':''}> Enabled</label>${inp('bot_token','Bot Token','','password')}${inp('chat_id','Chat ID','')}<div class="actions"><button class="primary">Save</button><button type="button" class="secondary" onclick="testTelegram()">Test</button></div></form></div>
    <div class="card"><h3>Email / SMTP</h3><form id="smtp">
      <div class="field"><label>Enabled</label><select name="enabled"><option value="false" ${!s.smtp_enabled?'selected':''}>No</option><option value="true" ${s.smtp_enabled?'selected':''}>Yes</option></select></div>
      ${inp('host','SMTP Host',s.smtp_host||'')}${inp('port','SMTP Port',s.smtp_port||587,'number')}${inp('username','SMTP Username',s.smtp_username||'')}${inp('password','SMTP Password','','password')}${inp('from_email','From Email',s.smtp_from_email||'')}
      <div class="field"><label>Use TLS</label><select name="use_tls"><option value="true" ${s.smtp_use_tls?'selected':''}>Yes</option><option value="false" ${!s.smtp_use_tls?'selected':''}>No</option></select></div>
      <div class="field"><label>Use SSL</label><select name="use_ssl"><option value="false" ${!s.smtp_use_ssl?'selected':''}>No</option><option value="true" ${s.smtp_use_ssl?'selected':''}>Yes</option></select></div>
      <div class="actions full"><button class="primary">Save Email Settings</button></div>
      <div class="muted">Configure SMTP here to enable candidate submission emails from the Job Candidate Workspace.</div>
    </form></div>
    <div class="card"><h3>Master Data</h3><p class="muted">Dropdown values are database-backed. Candidate and job forms provide + buttons to add new values, including candidate flags.</p></div>
  </div>`;
  $('#tg').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);await api('/api/settings/telegram',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:f.get('enabled')==='on',bot_token:f.get('bot_token'),chat_id:f.get('chat_id')})});alert('Telegram settings saved')};
  $('#smtp').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);await api('/api/settings/email',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:f.get('enabled')==='true',host:f.get('host'),port:Number(f.get('port')||587),username:f.get('username'),password:f.get('password'),from_email:f.get('from_email'),use_tls:f.get('use_tls')==='true',use_ssl:f.get('use_ssl')==='true'})});alert('Email settings saved')};
}
  // This legacy settings hook can run after any page navigation. Appearance
  // controls are only present on the Settings page, so guard them before use.
  const ap=localTheme();
  const themeSelect=$('#themeSelect'), fontSelect=$('#fontSelect'), saveAppearance=$('#saveAppearance');
  if(themeSelect && fontSelect && saveAppearance){
    themeSelect.value=ap.theme;
    fontSelect.value=ap.font;
    saveAppearance.onclick=()=>{setTheme(themeSelect.value,fontSelect.value);alert('Appearance saved')};
  }
  applyTheme();
async function testTelegram(){let r=await api('/api/settings/telegram/test',{method:'POST'});alert(r.ok?'Telegram test sent':'Telegram not configured / failed')}
function telegramTypeLabel(t){return t==='private'?'Private User':t==='group'?'Group':'Channel'}
async function telegram(){
  const [s,recipients,logs]=await Promise.all([api('/api/settings'),api('/api/telegram/recipients'),api('/api/telegram/messages')]);
  $('#content').innerHTML=`<div class="grid">
    <div class="card"><div class="toolbar"><div><h3>Telegram Gateway</h3><div class="muted">Send operational messages to registered private chats, groups or channels.</div></div><span class="badge">${s.telegram_configured?'Configured':'Not configured'}</span></div>
      <div class="notice"><b>Important:</b> A Telegram Bot API bot cannot send directly to an arbitrary phone number. A private user must first interact with/start the bot so RecruitIQ can learn the user's Telegram <b>chat ID</b>. Store the phone number only as your internal reference. Groups/channels must be known to the bot and the bot must have permission to post.</div>
      <div class="actions"><button class="primary" id="syncTelegramChats">Sync Chats from Telegram</button><button class="secondary" onclick="openTelegramRecipient()">+ Recipient</button><button class="secondary" onclick="testTelegram()">Test Bot</button></div>
      <div id="tgSyncResult" class="muted" style="margin-top:8px"></div>
    </div>
    <div class="card"><h3>Send Message</h3><form id="tgSendForm">
      <div class="field full"><label>Recipients</label><div class="tg-recipient-list" id="tgRecipientList">${recipients.filter(r=>r.active).map(r=>`<label class="permission-item"><input type="checkbox" name="recipient" value="${r.id}"> <b>${esc(r.name)}</b> <span class="badge">${esc(telegramTypeLabel(r.recipient_type))}</span> <span class="muted">${esc(r.username?('@'+r.username):r.chat_id)}</span></label>`).join('')||'<div class="muted">No active recipients. Sync chats or add one manually.</div>'}</div></div>
      <div class="field full"><label>Message</label><textarea name="message" rows="7" required placeholder="Type your Telegram message..."></textarea></div>
      <div class="field"><label><input type="checkbox" name="disable_notification"> Silent notification</label></div>
      <div class="actions full"><button class="primary" type="submit">Send Message</button></div><div id="tgSendResult" class="muted"></div>
    </form></div>
  </div>
  <div class="card"><div class="toolbar"><div><h3>Telegram Recipients</h3><div class="muted">Private users, groups and channels saved for repeat messaging.</div></div></div>
    <div class="table-wrap"><table><thead><tr><th>Name</th><th>Type</th><th>Chat ID</th><th>Username</th><th>Phone / Reference</th><th>Status</th><th>Actions</th></tr></thead><tbody>${recipients.map(r=>`<tr><td><b>${esc(r.name)}</b><br><span class="muted">${esc(r.title||'')}</span></td><td>${esc(telegramTypeLabel(r.recipient_type))}</td><td>${esc(r.chat_id)}</td><td>${r.username?'@'+esc(r.username):''}</td><td>${esc(r.phone_number||'')}</td><td>${r.active?'<span class="change-pill">Active</span>':'<span class="danger-text">Inactive</span>'}</td><td><div class="actions"><button class="secondary small" onclick="openTelegramRecipient(${r.id})">Edit</button><button class="danger small" onclick="deleteTelegramRecipient(${r.id})">Delete</button></div></td></tr>`).join('')||'<tr><td colspan="7">No Telegram recipients.</td></tr>'}</tbody></table></div>
  </div>
  <div class="card"><h3>Message History</h3><div class="table-wrap"><table><thead><tr><th>Time</th><th>Recipient</th><th>Type</th><th>Message</th><th>Status</th><th>Error</th></tr></thead><tbody>${logs.map(l=>`<tr><td>${esc(l.created_at)}</td><td>${esc(l.recipient_name)}</td><td>${esc(telegramTypeLabel(l.recipient_type))}</td><td><div class="audit-changes">${esc(l.message)}</div></td><td>${l.status==='sent'?'<span class="change-pill">Sent</span>':'<span class="danger-text">Failed</span>'}</td><td>${esc(l.error||'')}</td></tr>`).join('')||'<tr><td colspan="6">No messages sent yet.</td></tr>'}</tbody></table></div></div>`;
  $('#syncTelegramChats').onclick=async()=>{const out=$('#tgSyncResult');out.textContent='Syncing…';try{const r=await api('/api/telegram/sync',{method:'POST'});out.innerHTML=`<span class="change-pill">Found ${r.found}, added ${r.added}, updated ${r.updated}.</span>`;setTimeout(telegram,500)}catch(e){out.innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}};
  $('#tgSendForm').onsubmit=async e=>{e.preventDefault();const ids=[...document.querySelectorAll('#tgRecipientList input[name="recipient"]:checked')].map(x=>Number(x.value));const f=new FormData(e.target);const out=$('#tgSendResult');try{const r=await api('/api/telegram/send',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({recipient_ids:ids,message:f.get('message'),disable_notification:f.get('disable_notification')==='on'})});out.innerHTML=`<span class="change-pill">Sent: ${r.sent} • Failed: ${r.failed}</span>`;if(r.failed){const fails=r.results.filter(x=>!x.ok);out.innerHTML+=`<div class="alert-box danger-box" style="margin-top:8px"><b>Delivery Failures (${fails.length}):</b><div class="diff-list" style="margin-top:6px">${fails.map(x=>`<div class="diff-row"><span class="diff-field">${esc(x.recipient_name||x.chat_id||'Recipient')}:</span> <span class="danger-text">${esc(x.error||'Delivery failed')}</span></div>`).join('')}</div></div>`;}setTimeout(telegram,700)}catch(e){out.innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}};
}
async function openTelegramRecipient(id=null){
  const w=rememberWindow(makeWindow((id?'Edit':'New')+' Telegram Recipient','TelegramRecipient'));if(!w)return;
  try{const rows=await api('/api/telegram/recipients');const r=id?rows.find(x=>x.id===id):{name:'',recipient_type:'private',chat_id:'',username:'',phone_number:'',title:'',notes:'',active:true};
  w.body.innerHTML=`<div class="notice"><b>Private chat:</b> enter the numeric Telegram chat ID captured by Sync Chats. The Phone / Reference field is for your database only and is not used by the Bot API to address a message.</div><form id="tgRecipientForm" class="formgrid">${inp('name','Display Name',r.name,'text',true)}<div class="field"><label>Type</label><select name="recipient_type"><option value="private" ${r.recipient_type==='private'?'selected':''}>Private User</option><option value="group" ${r.recipient_type==='group'?'selected':''}>Group</option><option value="channel" ${r.recipient_type==='channel'?'selected':''}>Channel</option></select></div>${inp('chat_id','Telegram Chat ID',r.chat_id,'text',true)}${inp('username','Username (optional)',r.username)}${inp('phone_number','Phone / Internal Reference',r.phone_number)}${inp('title','Group / Chat Title',r.title)}${inp('notes','Notes',r.notes)}<div class="field"><label><input type="checkbox" name="active" ${r.active?'checked':''}> Active</label></div><div class="actions full"><button class="primary">${id?'Save Changes':'Add Recipient'}</button></div><div id="tgRecResult" class="field full"></div></form>`;
  const form=w.body.querySelector('#tgRecipientForm');form.onsubmit=async e=>{e.preventDefault();const f=new FormData(form);const payload={name:f.get('name'),recipient_type:f.get('recipient_type'),chat_id:f.get('chat_id'),username:f.get('username'),phone_number:f.get('phone_number'),title:f.get('title'),notes:f.get('notes'),active:f.get('active')==='on'};try{await api(id?'/api/telegram/recipients/'+id:'/api/telegram/recipients',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});w.win.close();if(currentPage==='telegram')telegram()}catch(err){w.body.querySelector('#tgRecResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
  }catch(e){w.win.alert(String(e.message||e));w.win.close()}
}
async function deleteTelegramRecipient(id){if(!confirm('Delete this Telegram recipient? Message history will be retained.'))return;try{await api('/api/telegram/recipients/'+id,{method:'DELETE'});telegram()}catch(e){alert(String(e.message||e))}}

function renderReadableJson(raw) {
  if (!raw) return '<span class="muted">—</span>';
  let data = raw;
  if (typeof data === 'string') {
    const trimmed = data.trim();
    if ((trimmed.startsWith('{') && trimmed.endsWith('}')) || (trimmed.startsWith('[') && trimmed.endsWith(']'))) {
      try { data = JSON.parse(trimmed); } catch (_) { return `<span class="readable-text">${esc(data)}</span>`; }
    } else {
      return `<span class="readable-text">${esc(data)}</span>`;
    }
  }
  if (typeof data !== 'object' || data === null) {
    return `<span class="readable-val">${esc(String(data))}</span>`;
  }
  if (data.changes && typeof data.changes === 'object') {
    const entries = Object.entries(data.changes);
    if (!entries.length) return '<span class="muted">No field changes</span>';
    return `<div class="diff-list">${entries.map(([field, diff]) => {
      const fieldLabel = esc(field.replace(/_/g, ' '));
      const oldVal = diff && typeof diff === 'object' && 'old' in diff ? esc(String(diff.old ?? 'None')) : '—';
      const newVal = diff && typeof diff === 'object' && 'new' in diff ? esc(String(diff.new ?? 'None')) : '—';
      return `<div class="diff-row"><span class="diff-field">${fieldLabel}:</span><div class="diff-values"><del class="diff-old">${oldVal}</del><span class="diff-arrow">→</span><ins class="diff-new">${newVal}</ins></div></div>`;
    }).join('')}</div>`;
  }
  if ((data.before || data.after) && (typeof data.before === 'object' || typeof data.after === 'object')) {
    const before = data.before || {};
    const after = data.after || {};
    const allKeys = [...new Set([...Object.keys(before), ...Object.keys(after)])];
    const changedKeys = allKeys.filter(k => JSON.stringify(before[k]) !== JSON.stringify(after[k]));
    const keysToShow = changedKeys.length ? changedKeys : allKeys;
    if (!keysToShow.length) return '<span class="muted">No changes</span>';
    return `<div class="diff-list">${keysToShow.map(k => {
      const fieldLabel = esc(k.replace(/_/g, ' '));
      const oldVal = k in before ? esc(typeof before[k] === 'object' ? JSON.stringify(before[k]) : String(before[k] ?? 'None')) : '—';
      const newVal = k in after ? esc(typeof after[k] === 'object' ? JSON.stringify(after[k]) : String(after[k] ?? 'None')) : '—';
      return `<div class="diff-row"><span class="diff-field">${fieldLabel}:</span><div class="diff-values"><del class="diff-old">${oldVal}</del><span class="diff-arrow">→</span><ins class="diff-new">${newVal}</ins></div></div>`;
    }).join('')}</div>`;
  }
  if (Array.isArray(data)) {
    if (!data.length) return '<span class="muted">Empty list</span>';
    return `<div class="json-array-list">${data.map(item => `<div class="json-array-item">${renderReadableJson(item)}</div>`).join('')}</div>`;
  }
  const entries = Object.entries(data);
  if (!entries.length) return '<span class="muted">Empty details</span>';
  return `<div class="prop-grid">${entries.map(([k, v]) => {
    const keyLabel = esc(k.replace(/_/g, ' '));
    const valHtml = (v && typeof v === 'object') ? renderReadableJson(v) : `<span class="prop-val">${esc(String(v ?? ''))}</span>`;
    return `<div class="prop-badge"><span class="prop-key">${keyLabel}:</span> ${valHtml}</div>`;
  }).join('')}</div>`;
}

function fmtAuditDetails(raw){
  return renderReadableJson(raw);
}
async function admin(){const [users,roles,perms]=await Promise.all([api('/api/admin/users'),api('/api/admin/roles'),api('/api/admin/permissions')]);$('#content').innerHTML=`<div class="grid"><div class="card"><div class="toolbar"><div><h3>Users</h3><div class="muted">Create, deactivate and manage access.</div></div><button class="primary" onclick="openAdminUser()">+ User</button></div><div class="table-wrap"><table><tr><th>User</th><th>Role</th><th>Status</th><th>Last Login</th><th>Created</th><th></th></tr>${users.map(u=>`<tr><td><b>${esc(u.full_name||u.username)}</b><br><span class="muted">${esc(u.username)}${u.email?' • '+esc(u.email):''}</span></td><td>${esc(u.role)}</td><td>${u.active?'<span class="change-pill">Active</span>':'<span class="danger-text">Inactive</span>'}</td><td>${esc(u.last_login||'Never')}</td><td>${esc(u.created_at||'')}</td><td><button class="secondary" onclick="openAdminUser(${u.id})">Edit</button></td></tr>`).join('')||'<tr><td colspan="6">No users.</td></tr>'}</table></div></div><div class="card"><div class="toolbar"><div><h3>Roles & Permissions</h3><div class="muted">Control exactly what each role can do.</div></div><button class="secondary" onclick="openRoleEditor()">+ Role</button></div>${roles.map(r=>`<div class="notice"><b>${esc(r.display_name)}</b> <span class="badge">${esc(r.name)}</span><br><span class="muted">${esc(r.description||'')} • ${r.permissions.length} permissions</span><div class="actions" style="margin-top:6px"><button class="secondary" onclick="openRolePermissions('${esc(r.name)}')">Edit Permissions</button></div></div>`).join('')}</div></div><div class="card"><h3>Security & Authorization</h3><div class="muted">Permissions are enforced server-side for every API operation. Every create/update/delete/import/export/document action is stamped with the acting user and recorded in the audit history.</div></div>`}
async function openAdminUser(id=null){const w=rememberWindow(makeWindow((id?'Edit':'New')+' User','AdminUser'));if(!w)return;try{const roles=await api('/api/admin/roles');const users=id?await api('/api/admin/users'):[];const u=id?users.find(x=>x.id===id):{username:'',full_name:'',email:'',role:'recruiter',active:true};w.body.innerHTML=`<form id="adminUserForm" class="formgrid">${inp('username','Username',u.username,'text',true)}${inp('full_name','Full Name',u.full_name)}${inp('email','Email',u.email,'email')}<div class="field"><label>Role</label><select name="role">${roles.map(r=>`<option value="${esc(r.name)}" ${r.name===u.role?'selected':''}>${esc(r.display_name)}</option>`).join('')}</select></div>${inp('password',id?'Reset Password (optional)':'Password','', 'password',!id)}<div class="field"><label><input type="checkbox" name="active" ${u.active?'checked':''}> Active</label></div><div class="actions full"><button class="primary">Save User</button>${id?`<button type="button" class="danger" id="deactivateUser">Deactivate</button>`:''}</div><div id="userResult" class="field full"></div></form>`;const form=w.body.querySelector('#adminUserForm');form.onsubmit=async e=>{e.preventDefault();const f=new FormData(form);const payload={username:f.get('username'),full_name:f.get('full_name'),email:f.get('email'),role:f.get('role'),active:f.get('active')==='on',password:f.get('password')||null};try{await api(id?'/api/admin/users/'+id:'/api/admin/users',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});w.win.close();admin()}catch(err){w.body.querySelector('#userResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};if(id)w.body.querySelector('#deactivateUser').onclick=async()=>{try{await api('/api/admin/users/'+id,{method:'DELETE'});w.win.close();admin()}catch(err){w.body.querySelector('#userResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}catch(err){w.win.alert(String(err.message||err));w.win.close()}}
async function openRolePermissions(roleName){const w=rememberWindow(makeWindow('Permissions — '+roleName,'RolePermissions'));if(!w)return;try{const roles=await api('/api/admin/roles'),perms=await api('/api/admin/permissions'),role=roles.find(x=>x.name===roleName);let grouped={};perms.forEach(p=>(grouped[p.category]??=[]).push(p));w.body.innerHTML=`<div class="toolbar"><div><h3>${esc(role?.display_name||roleName)}</h3><div class="muted">Select permissions to grant this role.</div></div><button class="secondary" id="selectAllPerms">Select All</button></div><form id="permForm"><div class="permission-grid">${Object.entries(grouped).map(([cat,ps])=>`<div class="permission-group"><h4>${esc(cat)}</h4>${ps.map(p=>`<label class="permission-item"><input type="checkbox" name="permission" value="${esc(p.code)}" ${role?.permissions.includes(p.code)?'checked':''}> ${esc(p.label)}</label>`).join('')}</div>`).join('')}</div><div class="actions" style="margin-top:10px"><button class="primary">Save Permissions</button></div><div id="permResult" class="muted"></div></form>`;w.body.querySelector('#selectAllPerms').onclick=()=>w.body.querySelectorAll('[name=permission]').forEach(x=>x.checked=true);w.body.querySelector('#permForm').onsubmit=async e=>{e.preventDefault();const permissions=[...w.body.querySelectorAll('[name=permission]:checked')].map(x=>x.value);try{await api('/api/admin/roles/'+encodeURIComponent(roleName)+'/permissions',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:roleName,display_name:role?.display_name||roleName,description:role?.description||'',permissions})});w.body.querySelector('#permResult').textContent='Saved. Refreshing…';setTimeout(()=>{w.win.close();admin()},250)}catch(err){w.body.querySelector('#permResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}catch(err){w.win.alert(String(err.message||err));w.win.close()}}
async function openRoleEditor(){const w=rememberWindow(makeWindow('New Role','Role'));if(!w)return;try{const perms=await api('/api/admin/permissions');let grouped={};perms.forEach(p=>(grouped[p.category]??=[]).push(p));w.body.innerHTML=`<form id="roleForm"><div class="formgrid">${inp('name','Role Name','','text',true)}${inp('display_name','Display Name','','text',true)}${inp('description','Description')}</div><h3>Permissions</h3><div class="permission-grid">${Object.entries(grouped).map(([cat,ps])=>`<div class="permission-group"><h4>${esc(cat)}</h4>${ps.map(p=>`<label class="permission-item"><input type="checkbox" name="permission" value="${esc(p.code)}"> ${esc(p.label)}</label>`).join('')}</div>`).join('')}</div><div class="actions" style="margin-top:10px"><button class="primary">Create Role</button></div><div id="roleResult" class="muted"></div></form>`;w.body.querySelector('#roleForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);const permissions=[...w.body.querySelectorAll('[name=permission]:checked')].map(x=>x.value);try{await api('/api/admin/roles',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:f.get('name'),display_name:f.get('display_name'),description:f.get('description'),permissions})});w.win.close();admin()}catch(err){w.body.querySelector('#roleResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}catch(err){w.win.alert(String(err.message||err));w.win.close()}}

// ===== RecruitIQ v11 enterprise UI additions =====
pages.tasks=['Tasks','Follow-ups, actions and operational work queue'];
pages.communications=['Communications','Candidate and client communication history'];
pages.reports=['Reports','Recruitment funnel, client, recruiter and staffing analytics'];

function navRefreshExtra(){
  document.querySelectorAll('nav button[data-page]').forEach(b=>{const p=b.dataset.page;if(pagePermissions[p])b.style.display=hasPerm(pagePermissions[p])?'':'none'});
}
pagePermissions.tasks='tasks.view';pagePermissions.communications='communications.view';pagePermissions.reports='reports.view';

async function dashboard(){
  const d=await api('/api/dashboard'), h=await api('/api/system/health');
  $('#content').innerHTML=`<div class="kpi-grid">
  <div class="card clickable" onclick="showPage('candidates')"><span>Candidates</span><b>${d.candidates.toLocaleString()}</b></div>
  <div class="card clickable" onclick="showPage('jobs')"><span>Open Requirements</span><b>${d.jobs}</b></div>
  <div class="card clickable" onclick="showPage('clients')"><span>Clients</span><b>${d.clients}</b></div>
  <div class="card clickable" onclick="showPage('documents')"><span>Documents</span><b>${d.documents.toLocaleString()}</b></div>
  <div class="card clickable" onclick="showPage('interviews')"><span>Upcoming Interviews</span><b>${d.interviews}</b></div>
  <div class="card clickable" onclick="showPage('offers')"><span>Pending Offers</span><b>${d.offers}</b></div>
  <div class="card clickable" onclick="openDashboardContracts()"><span>Contracts ≤30 days</span><b class="danger-text">${d.contracts_30}</b></div>
  <div class="card clickable" onclick="openDashboardFollowups()"><span>Follow-ups due</span><b class="danger-text">${d.followups}</b></div>
  <div class="card clickable" onclick="showPage('tasks')"><span>Open Tasks</span><b>${d.tasks_open??0}</b></div>
  <div class="card clickable" onclick="showPage('contracts')"><span>Active Contractors</span><b>${d.active_contracts??0}</b></div>
  <div class="card"><span>Recruitment Fees</span><b>₹${Number(d.revenue||0).toLocaleString('en-IN')}</b></div>
  <div class="card clickable" onclick="showPage('reports')"><span>Disk Free</span><b>${h.disk_free_gb} GB</b></div>
  </div>
  <div class="grid"><div class="card"><h3>Quick Actions</h3><div class="actions"><button class="primary" onclick="openCandidate()">+ Candidate</button><button class="secondary" onclick="openClient()">+ Client</button><button class="secondary" onclick="openJob()">+ Requirement</button><button class="secondary" onclick="openTask()">+ Task</button><button class="secondary" onclick="showPage('importexport')">Import Data</button><button class="secondary" onclick="runAlerts()">Run Alerts</button><button class="secondary" onclick="runWorkflows()">Run Automation</button></div></div>
  <div class="card"><h3>System Status</h3><div class="three-col"><div class="mini-card">Database<br><b>${esc(h.database)}</b></div><div class="mini-card">Telegram<br><b>${h.telegram_configured?'Connected':'Not configured'}</b></div><div class="mini-card">SMTP<br><b>${h.smtp_configured?'Configured':'Not configured'}</b></div></div></div></div>`;
}

async function openJob(id=null,clientId=null){
  const w=rememberWindow(makeWindow((id?'Edit':'New')+' Requirement','Requirement'));if(!w)return;
  try{await loadOptions();const [clientsRows,jobsRows,branches,depts]=await Promise.all([api('/api/clients'),api('/api/jobs'),api('/api/org/branches'),api('/api/org/departments')]);const j=id?jobsRows.find(x=>x.id===id):{client_id:'',title:'',department:'',location:'',work_mode:'Hybrid',min_experience:'',max_experience:'',required_skills:'',preferred_skills:'',min_ctc:'',max_ctc:'',openings:1,open_date:'',target_closure:'',employment_type:'Permanent',contract_duration:'',notice_requirement:'',recruiter:'',priority:'Medium',status:'Open',description:'',remarks:'',sla_submission_hours:24,sla_feedback_hours:24,branch_id:'',department_id:''};
    w.body.innerHTML=`${id?`<div class="meta-line">Created by: <b>${esc(j.created_by||'')}</b> • Updated by: <b>${esc(j.updated_by||'')}</b> • ${esc(j.updated_at||'')}</div>`:'<div class="meta-line">New requirement — provenance is recorded automatically.</div>'}<form id="jobForm" class="formgrid">
    <div class="field"><label>Client</label><select name="client_id"><option value="">No client / select later</option>${clientsRows.map(c=>`<option value="${c.id}" ${String(j.client_id)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div>
    ${inp('title','Job Title',j.title,'text',true)}${inp('department','Department',j.department)}${inp('location','Location',j.location)}${optsSelect('work_mode','Work Mode',j.work_mode,opts.work_mode)}
    <div class="field"><label>Branch</label><select name="branch_id"><option value="">None</option>${branches.map(b=>`<option value="${b.id}" ${String(j.branch_id)===String(b.id)?'selected':''}>${esc(b.name)}</option>`).join('')}</select></div>
    <div class="field"><label>Department Master</label><select name="department_id"><option value="">None</option>${depts.map(d=>`<option value="${d.id}" ${String(j.department_id)===String(d.id)?'selected':''}>${esc(d.name)}</option>`).join('')}</select></div>
    ${inp('min_experience','Min Experience',j.min_experience,'number')}${inp('max_experience','Max Experience',j.max_experience,'number')}${inp('required_skills','Required Skills',j.required_skills)}${inp('preferred_skills','Preferred Skills',j.preferred_skills)}
    ${inp('min_ctc','Min CTC LPA',j.min_ctc,'number')}${inp('max_ctc','Max CTC LPA',j.max_ctc,'number')}${inp('openings','Openings',j.openings,'number')}${inp('notice_requirement','Notice Requirement',j.notice_requirement,'number')}
    ${inp('open_date','Open Date',j.open_date,'date')}${inp('target_closure','Target Closure',j.target_closure,'date')}${optsSelect('employment_type','Employment Type',j.employment_type,opts.employment_type)}${inp('contract_duration','Contract Duration',j.contract_duration)}
    ${inp('recruiter','Recruiter',j.recruiter)}${optsSelect('priority','Priority',j.priority,opts.priority)}${optsSelect('status','Status',j.status,opts.job_status)}${inp('sla_submission_hours','CV Submission SLA (hours)',j.sla_submission_hours,'number')}
    ${inp('sla_feedback_hours','Client Feedback SLA (hours)',j.sla_feedback_hours,'number')}
    <div class="field full"><label>Description</label><textarea name="description">${esc(j.description||'')}</textarea></div><div class="field full"><label>Remarks</label><textarea name="remarks">${esc(j.remarks||'')}</textarea></div>
    <div class="actions full"><button class="primary">Save Requirement</button>${id?`<button type="button" class="danger" id="deleteJobBtn">Delete</button>`:''}</div></form>${id?`<div class="tabbar"><button class="active">Pipeline</button><button type="button" id="openMatchTab">Find Candidates</button><button type="button" id="openJobReportTab">Job Report</button>${j.client_id?`<button type="button" id="openJobClientTab">Client</button>`:''}</div><div id="pipeline">Loading...</div><div id="jobMatchMount">${jobMatchFiltersHTML(j,w)}</div>`:''}`;
    const form=w.body.querySelector('#jobForm');form.onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(form));o.client_id=o.client_id?Number(o.client_id):null;['min_experience','max_experience','min_ctc','max_ctc','openings','notice_requirement','sla_submission_hours','sla_feedback_hours','branch_id','department_id'].forEach(k=>o[k]=(o[k]===''||o[k]==null)?null:Number(o[k]));try{await api(id?'/api/jobs/'+id:'/api/jobs',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.alert('Requirement saved');w.win.close();jobs()}catch(err){w.win.alert('Could not save requirement.\n\n'+String(err.message||err))}};
    if(id){w.jobId=id;w.body.querySelector('#deleteJobBtn').onclick=()=>deleteJob(id,w.id);w.body.querySelector('#jobHistoryBtn')?.remove();const rows=await api('/api/jobs/'+id+'/candidates');w.body.querySelector('#pipeline').innerHTML=`<div class="sticky-table-wrap"><table><thead><tr><th>Candidate</th><th>Stage</th><th>Submitted</th><th>Flag</th><th>Client Response</th><th>Feedback</th></tr></thead><tbody>${rows.map(x=>`<tr><td class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</td><td>${esc(x.stage)}</td><td>${esc(x.submitted_at)}</td><td>${esc(x.flag||'')}</td><td>${esc(x.client_response||'')}</td><td>${esc(x.feedback||'')}</td></tr>`).join('')||'<tr><td colspan="6">No candidates linked yet.</td></tr>'}</tbody></table></div>`;const mf=w.body.querySelector('#matchForm');if(mf)mf.onsubmit=e=>{e.preventDefault();runJobMatch(w,id)};w.body.querySelector('#openMatchTab')?.addEventListener('click',()=>w.body.querySelector('#jobMatchMount')?.scrollIntoView({behavior:'smooth'}));w.body.querySelector('#openJobReportTab')?.addEventListener('click',()=>openJobReport(w,id));w.body.querySelector('#openJobClientTab')?.addEventListener('click',()=>openClient(j.client_id))}
  }catch(err){w.win.alert('Could not load requirement.\n\n'+String(err.message||err));w.win.close()}
}

async function openJobReport(parentW,id){const w=rememberWindow(makeWindow('Requirement Report','JobReport'));if(!w)return;try{const [j,rows,sub]=await Promise.all([api('/api/jobs/'+id),api('/api/jobs/'+id+'/candidates'),api('/api/jobs/'+id+'/submissions')]);w.body.innerHTML=`<h2>${esc(j.title)}</h2><div class="kpi-grid"><div class="mini-card">Openings<br><b>${j.openings}</b></div><div class="mini-card">Pipeline<br><b>${rows.length}</b></div><div class="mini-card">Submissions<br><b>${sub.length}</b></div><div class="mini-card">Target Closure<br><b>${esc(j.target_closure)}</b></div></div><h3 class="section-title">Pipeline</h3>${tableRows(rows,[['candidate','Candidate'],['stage','Stage'],['submitted_at','Submitted'],['client_response','Client Response'],['feedback','Feedback']],'viewCandidate')}<h3 class="section-title">Submission History</h3>${sub.map(x=>`<div class="mini-card"><b>${esc(x.subject)}</b> • ${esc(x.status)}<br>${esc(x.created_at)} • ${esc(x.to)}</div>`).join('')||'<div class="muted">No submission events.</div>'}`}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function interviews(){const rows=await api('/api/interviews'),statuses=['Scheduled','Confirmed','Feedback Pending','Completed','Qualified','On Hold','Selected','Joined','Rejected','No Show','Cancelled','Withdrawn'];$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Interviews</h3><div class="muted">Complete interview history, all rounds, candidate/job/company links, editing, summaries and export.</div></div><button class="primary" onclick="openInterview()">+ Interview</button></div><div class="filters"><div class="field"><label>Filter</label><input id="interviewFilter" placeholder="Candidate / Company / Job / Round / Status"></div><div class="field"><label>Round</label><select id="interviewRound"><option value="">All rounds</option>${['Screening','HR Round','Technical Round','Manager Round','Client Round','Final Round','Interview'].map(x=>`<option>${x}</option>`).join('')}</select></div><div class="field"><label>Status</label><select id="interviewStatus"><option value="">All</option>${statuses.map(x=>`<option>${x}</option>`).join('')}</select></div><div class="actions"><button class="secondary" id="exportInterviews">Export CSV</button></div></div><div id="interviewTable"></div></div>`;const render=()=>{let r=filterRows(rows,$('#interviewFilter').value);if($('#interviewRound').value)r=r.filter(x=>x.round===$('#interviewRound').value);if($('#interviewStatus').value)r=r.filter(x=>x.status===$('#interviewStatus').value);$('#interviewTable').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Date</th><th>Candidate</th><th>Company</th><th>Job</th><th>Round</th><th>Interviewer</th><th>Mode</th><th>Status</th><th>Score</th><th>Skills</th><th>Education</th><th>Feedback</th><th>Actions</th></tr></thead><tbody>${r.map(x=>`<tr><td>${esc(x.scheduled_at)}</td><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span></td><td>${esc(x.company)}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job)}</span></td><td>${esc(x.round)}</td><td>${esc(x.interviewer)}</td><td>${esc(x.mode)}</td><td>${esc(x.status)}</td><td>${x.score??''}</td><td>${esc(x.skills||'-')}</td><td>${esc(x.education||'-')}</td><td>${esc(x.feedback||x.client_feedback||'')}</td><td><button class="secondary small" onclick="openInterview(${x.id})">Edit</button><button class="secondary small" onclick="openInterviewSummary(${x.id})">History / Summary</button><button class="danger small" onclick="deleteInterview(${x.id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="11">No interviews.</td></tr>'}</tbody></table></div>`};$('#interviewFilter').oninput=render;$('#interviewRound').onchange=render;$('#interviewStatus').onchange=render;$('#exportInterviews').onclick=()=>exportTableCSV('RecruitIQ_Interviews.csv',['Date','Candidate','Company','Job','Round','Interviewer','Mode','Status','Score','Feedback'],rows.map(x=>[x.scheduled_at,x.candidate,x.company,x.job,x.round,x.interviewer,x.mode,x.status,x.score,x.feedback||x.client_feedback]));render()}
async function deleteInterview(id){if(!confirm('Delete this interview?'))return;await api('/api/interviews/'+id,{method:'DELETE'});interviews()}

async function openInterview(id=null){const w=rememberWindow(makeWindow((id?'Edit':'New')+' Interview','Interview'));if(!w)return;try{const jcs=[];for(const j of await api('/api/jobs')){for(const x of await api('/api/jobs/'+j.id+'/candidates'))jcs.push({...x,job_id:j.id,job:j.title,client:j.company||''})}let old=id?(await api('/api/interviews')).find(x=>x.id===id)||{}:{};const rounds=['Screening','HR Round','Technical Round','Manager Round','Client Round','Final Round','Interview'],statuses=['Scheduled','Confirmed','Feedback Pending','Completed','Qualified','On Hold','Selected','Joined','Rejected','No Show','Cancelled','Withdrawn'];w.body.innerHTML=`<div class="card"><h3>${id?'Edit Interview':'Arrange Interview'}</h3><div class="muted">Linked candidate, requirement and company are retained in the interview history.</div></div><form id="interviewForm" class="formgrid"><div class="field full"><label>Candidate / Requirement / Company</label><select name="job_candidate_id" required>${jcs.map(x=>`<option value="${x.id}" ${String(old.job_candidate_id)===String(x.id)?'selected':''}>${esc(x.candidate)} — ${esc(x.company||'-')} — ${esc(x.job)}</option>`).join('')}</select></div>${inp('scheduled_at','Scheduled At',old.scheduled_at?String(old.scheduled_at).slice(0,16):'','datetime-local',true)}${optsSelect('round','Round',old.round||'Interview',rounds,false)}${inp('interviewer','Interviewer',old.interviewer||'')}${optsSelect('mode','Mode',old.mode||'Online',['Online','Offline','Phone','Video','Client Office'],false)}${inp('location','Location / Meeting Room',old.location||'')}${inp('meeting_link','Meeting Link',old.meeting_link||'')}${inp('score','Score',old.score??'','number')}${optsSelect('status','Status',old.status||'Scheduled',statuses,false)}<div class="field full"><label>General Feedback</label><textarea name="feedback">${esc(old.feedback||'')}</textarea></div><div class="field full"><label>Client Feedback</label><textarea name="client_feedback">${esc(old.client_feedback||'')}</textarea></div><div class="field full"><label>Candidate Feedback</label><textarea name="candidate_feedback">${esc(old.candidate_feedback||'')}</textarea></div><div class="field full"><label>Internal Notes</label><textarea name="notes">${esc(old.notes||'')}</textarea></div><div class="actions full"><button class="primary">${id?'Save Changes':'Save Interview'}</button>${id?`<button type="button" class="secondary" id="summaryBtn">History / Summary</button><button type="button" class="danger" id="deleteInterviewBtn">Delete</button>`:''}</div></form>`;w.body.querySelector('#interviewForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));o.job_candidate_id=Number(o.job_candidate_id);o.score=o.score?Number(o.score):null;await api(id?'/api/interviews/'+id:'/api/interviews',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();interviews()};if(id){w.body.querySelector('#summaryBtn').onclick=()=>openInterviewSummary(id);w.body.querySelector('#deleteInterviewBtn').onclick=()=>deleteInterview(id)}}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function offers(){const rows=await api('/api/offers');$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Offers</h3><div class="muted">Candidate, company, requirement, offer and joining details with View/Edit/Delete.</div></div><button class="primary" onclick="openOffer()">+ Offer</button></div><div class="filters"><div class="field"><label>Filter</label><input id="offerFilter" placeholder="Candidate / Company / Job / Status"></div><div class="field"><label>Status</label><select id="offerStatusFilter"><option value="">All</option>${['Pending','Accepted','Declined','Withdrawn'].map(x=>`<option>${x}</option>`).join('')}</select></div><div class="actions"><button class="secondary" id="exportOffers">Export CSV</button></div></div><div id="offerTable"></div></div>`;const render=()=>{let r=filterRows(rows,$('#offerFilter').value);if($('#offerStatusFilter').value)r=r.filter(x=>x.status===$('#offerStatusFilter').value);$('#offerTable').innerHTML=`<div class="table-wrap"><table><thead><tr><th>Candidate</th><th>Company</th><th>Job</th><th>Skills</th><th>Education</th><th>Offer Date</th><th>Salary</th><th>Joining</th><th>Status</th><th>Actions</th></tr></thead><tbody>${r.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span></td><td>${esc(x.company)}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job)}</span></td><td>${esc(x.skills||'-')}</td><td>${esc(x.education||'-')}</td><td>${esc(x.offer_date)}</td><td>${x.salary??''}</td><td>${esc(x.joining_date)}</td><td>${esc(x.status)}</td><td><button class="secondary small" onclick="openOffer(${x.id})">View / Edit</button><button class="danger small" onclick="deleteOffer(${x.id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="8">No offers.</td></tr>'}</tbody></table></div>`};$('#offerFilter').oninput=render;$('#offerStatusFilter').onchange=render;$('#exportOffers').onclick=()=>exportTableCSV('RecruitIQ_Offers.csv',['Candidate','Company','Job','Offer Date','Salary','Joining','Status'],rows.map(x=>[x.candidate,x.company,x.job,x.offer_date,x.salary,x.joining_date,x.status]));render()}
async function deleteOffer(id){if(!confirm('Delete this offer?'))return;await api('/api/offers/'+id,{method:'DELETE'});offers()}

async function openOffer(id=null){const w=rememberWindow(makeWindow((id?'View / Edit ':'New ')+'Offer','Offer'));if(!w)return;try{const jcs=[];for(const j of await api('/api/jobs')){for(const x of await api('/api/jobs/'+j.id+'/candidates'))jcs.push({...x,job_id:j.id,job:j.title,company:x.company||''})}const old=id?await api('/api/offers/'+id):{};w.body.innerHTML=`<div class="card"><h3>${id?'Offer Details':'Create Offer'}</h3><div class="muted">Company name is linked automatically from the requirement.</div></div><form id="offerForm" class="formgrid"><div class="field full"><label>Candidate / Company / Requirement</label><select name="job_candidate_id" required>${jcs.map(x=>`<option value="${x.id}" ${String(old.job_candidate_id)===String(x.id)?'selected':''}>${esc(x.candidate)} — ${esc(x.company||'-')} — ${esc(x.job)}</option>`).join('')}</select></div>${inp('offer_date','Offer Date',old.offer_date||'','date')}${inp('salary','Salary',old.salary??'','number')}${inp('joining_date','Joining Date',old.joining_date||'','date')}${optsSelect('status','Status',old.status||'Pending',['Pending','Accepted','Declined','Withdrawn'],false)}${inp('decline_reason','Decline Reason',old.decline_reason||'')}<div class="field full"><label>Notes</label><textarea name="notes">${esc(old.notes||'')}</textarea></div><div class="field full"><label>Company</label><input value="${esc(old.company||'')}" disabled></div><div class="actions full"><button class="primary">${id?'Save Changes':'Save Offer'}</button>${id?'<button type="button" class="danger" id="deleteOfferBtn">Delete</button>':''}</div></form>`;w.body.querySelector('#offerForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));o.job_candidate_id=Number(o.job_candidate_id);o.salary=o.salary?Number(o.salary):null;await api(id?'/api/offers/'+id:'/api/offers',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();offers()};if(id)w.body.querySelector('#deleteOfferBtn').onclick=()=>deleteOffer(id)}catch(e){w.win.alert(String(e.message||e));w.win.close()}}


async function openContract(id=null,clientId=null){const w=rememberWindow(makeWindow((id?'View / Edit ':'New ')+'Contract','Contract'));if(!w)return;try{await loadOptions();const [cs,cls,js,rows]=await Promise.all([api('/api/candidates'),api('/api/clients'),api('/api/jobs'),api('/api/contracts')]);const old=id?(rows.find(x=>x.id===id)||await api('/api/contracts/'+id)):{};const d=id?await api('/api/contracts/'+id):{};const x={...old,...d};w.body.innerHTML=`<div class="card"><h3>${id?'Contract Lifecycle':'New Contract'}</h3><div class="muted">Candidate, company, job, dates, renewal, bench and profitability.</div></div><form id="contractForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id" required>${cs.map(c=>`<option value="${c.id}" ${String(x.candidate_id)===String(c.id)?'selected':''}>${esc(c.name)} — ${esc(c.candidate_code)}</option>`).join('')}</select></div><div class="field"><label>Company / Client</label><select name="client_id"><option value="">None</option>${cls.map(c=>`<option value="${c.id}" ${String(x.client_id??clientId)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Job</label><select name="job_id"><option value="">None</option>${js.map(j=>`<option value="${j.id}" ${String(x.job_id)===String(j.id)?'selected':''}>${esc(j.job_code)} — ${esc(j.title)}</option>`).join('')}</select></div>${inp('start_date','Start',x.start_date||'','date')}${inp('end_date','End',x.end_date||'','date')}${inp('salary','Salary',x.salary??'','number')}${inp('billing_rate','Billing Rate',x.billing_rate??'','number')}${inp('notice_period','Notice',x.notice_period??'','number')}${inp('renewal_date','Renewal Date',x.renewal_date||'','date')}${optsSelect('renewal_status','Renewal Status',x.renewal_status||'Not Started',['Not Started','Discussing','Renewal Confirmed','Renewal Rejected','Candidate Leaving'],false)}${optsSelect('status','Status',x.status||'Active',['Active','Expiring Soon','Expired','Closed'],false)}${optsSelect('bench_status','Bench Status',x.bench_status||'Not Bench',['Not Bench','On Bench','Redeployment Pending','Redeployed'],false)}${optsSelect('resource_status','Resource Status',x.resource_status||'Active',['Active','Notice','Available','Bench','Exited'],false)}${inp('exit_date','Exit Date',x.exit_date||'','date')}${inp('exit_reason','Exit Reason',x.exit_reason||'')}<div class="field full"><label>Notes</label><textarea name="notes">${esc(x.notes||'')}</textarea></div><div class="actions full"><button class="primary">Save Contract</button>${id?'<button type="button" class="secondary" id="profitBtn">Profit</button><button type="button" class="danger" id="deleteContractBtn">Delete</button>':''}</div></form>${id?`<div class="card"><h3>Lifecycle History</h3>${(x.history||[]).map(h=>`<div class="notice"><b>${esc(h.event_type)}</b> • ${esc(h.event_date)} • ${esc(h.old_status)} → ${esc(h.new_status)}<br>${esc(h.notes)}</div>`).join('')||'<div class="muted">No history.</div>'}</div>`:''}`;w.body.querySelector('#contractForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));['candidate_id','client_id','job_id','salary','billing_rate','notice_period'].forEach(k=>{o[k]=o[k]?Number(o[k]):null});await api(id?'/api/contracts/'+id:'/api/contracts',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();contracts()};if(id){w.body.querySelector('#profitBtn').onclick=()=>openContractProfit(id);w.body.querySelector('#deleteContractBtn').onclick=()=>deleteContract(id)}}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function tasks(){const rows=await api('/api/tasks');$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Tasks & Follow-ups</h3><div class="muted">All follow-ups, escalations and operational actions.</div></div><div class="actions"><select id="taskStatus"><option value="">All</option><option>Pending</option><option>Completed</option><option>Cancelled</option></select><button class="primary" onclick="openTask()">+ Task</button></div></div><div id="taskTable">${taskTable(rows)}</div></div>`;$('#taskStatus').onchange=async()=>{const r=await api('/api/tasks?status='+encodeURIComponent($('#taskStatus').value));$('#taskTable').innerHTML=taskTable(r)}}
function taskEntityLink(t){if(!t.entity_id)return esc(t.entity_type||'-');const et=String(t.entity_type||'').toLowerCase();if(et==='candidate')return `<span class="link" onclick="viewCandidate(${t.entity_id})">Candidate #${t.entity_id}</span>`;if(et==='client')return `<span class="link" onclick="openClient(${t.entity_id})">Company #${t.entity_id}</span>`;if(et==='job')return `<span class="link" onclick="openJob(${t.entity_id})">Job #${t.entity_id}</span>`;if(et==='contract')return `<span class="link" onclick="openContract(${t.entity_id})">Contract #${t.entity_id}</span>`;if(et==='placement')return `<span class="link" onclick="openPlacement(${t.entity_id})">Placement #${t.entity_id}</span>`;return `${esc(t.entity_type)} #${t.entity_id}`}
function taskTable(rows){return `<div class="sticky-table-wrap"><table class="compact-table"><thead><tr><th>Due</th><th>Task</th><th>Priority</th><th>Status</th><th>Assigned</th><th>Linked Record</th><th>Actions</th></tr></thead><tbody>${rows.map(t=>`<tr><td class="${t.due_at&&new Date(t.due_at)<new Date()&&t.status!=='Completed'?'danger-text':''}">${esc(t.due_at||'')}</td><td><b>${esc(t.title)}</b><br><span class="muted">${esc(t.description)}</span></td><td>${esc(t.priority)}</td><td><span class="badge">${esc(t.status)}</span></td><td>${esc(t.assigned_to||'')}</td><td>${taskEntityLink(t)}</td><td><button class="secondary small" onclick="openTask(${t.id})">Edit</button><button class="danger small" onclick="deleteTask(${t.id})">Delete</button></td></tr>`).join('')||'<tr><td colspan="7">No tasks.</td></tr>'}</tbody></table></div>`}
async function openTask(id=null){const w=rememberWindow(makeWindow((id?'Edit':'New')+' Task','Task'));if(!w)return;try{const [rows,users,cs,cls,js]=await Promise.all([id?api('/api/tasks'):Promise.resolve([]),api('/api/admin/users').catch(()=>[]),api('/api/candidates'),api('/api/clients'),api('/api/jobs')]);const t=id?rows.find(x=>x.id===id):{title:'',description:'',due_at:'',priority:'Medium',status:'Pending',assigned_user_id:'',entity_type:'',entity_id:''};const entityType=t.entity_type||'';w.body.innerHTML=`<div class="card"><h3>${id?'Edit Task':'New Task'}</h3><div class="muted">Tasks can be linked directly to a candidate, company, job, contract or placement.</div></div><form id="taskForm" class="formgrid">${inp('title','Task',t.title,'text',true)}${inp('due_at','Due Date/Time',t.due_at?new Date(t.due_at).toISOString().slice(0,16):'','datetime-local')}${optsSelect('priority','Priority',t.priority,['Low','Medium','High','Urgent'],false)}${optsSelect('status','Status',t.status,['Pending','Completed','Cancelled'],false)}<div class="field"><label>Assign To</label><select name="assigned_user_id"><option value="">Me</option>${users.map(u=>`<option value="${u.id}" ${String(t.assigned_user_id)===String(u.id)?'selected':''}>${esc(u.full_name||u.username)}</option>`).join('')}</select></div>${optsSelect('entity_type','Linked Entity Type',entityType,['candidate','client','job','contract','placement'],false)}<div class="field"><label>Linked Record ID</label><input name="entity_id" type="number" value="${esc(t.entity_id??'')}"></div><div class="field full"><label>Description</label><textarea name="description">${esc(t.description)}</textarea></div><div class="actions full"><button class="primary">Save Task</button>${id?'<button type="button" class="danger" id="deleteTask">Delete</button>':''}</div><div id="taskResult" class="muted"></div></form>`;const f=w.body.querySelector('#taskForm');f.onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(f));o.assigned_user_id=o.assigned_user_id?Number(o.assigned_user_id):me?.id||null;o.entity_id=o.entity_id?Number(o.entity_id):null;await api(id?'/api/tasks/'+id:'/api/tasks',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();tasks()};if(id)w.body.querySelector('#deleteTask').onclick=async()=>{await deleteTask(id)}}catch(e){w.win.alert(String(e.message||e));w.win.close()}}
async function deleteTask(id){if(!confirm('Delete this task?'))return;await api('/api/tasks/'+id,{method:'DELETE'});tasks()}


async function communications(){const rows=await api('/api/communications');$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Communication History</h3><div class="muted">Every communication linked to candidate, company and job.</div></div><button class="primary" onclick="openCommunication()">+ Log Communication</button></div><div class="filters"><div class="field"><label>Filter</label><input id="commFilter" placeholder="Recipient / subject / candidate / company / job"></div><div class="field"><label>Channel</label><select id="commChannel"><option value="">All</option>${['Call','Email','WhatsApp','Telegram','SMS','Meeting','Note'].map(x=>`<option>${x}</option>`).join('')}</select></div><div class="actions"><button class="secondary" id="exportComms">Export CSV</button></div></div><div id="commTable"></div></div>`;const render=()=>{let r=filterRows(rows,$('#commFilter').value);if($('#commChannel').value)r=r.filter(x=>x.channel===$('#commChannel').value);$('#commTable').innerHTML=`<div class="sticky-table-wrap"><table class="compact-table"><thead><tr><th>Time</th><th>Channel</th><th>Direction</th><th>Recipient</th><th>Subject</th><th>Message</th><th>Links / Actions</th></tr></thead><tbody>${r.map(x=>`<tr><td>${esc(x.created_at)}</td><td>${esc(x.channel)}</td><td>${esc(x.direction)}</td><td>${esc(x.recipient)}</td><td>${esc(x.subject)}</td><td>${esc(x.message)}</td><td><div class="actions"><button class="secondary small" onclick="openCommunication(${x.id})">Edit</button>${x.candidate_id?`<button class="secondary small" onclick="viewCandidate(${x.candidate_id})">Candidate</button>`:''}${x.client_id?`<button class="secondary small" onclick="openClient(${x.client_id})">Company</button>`:''}${x.job_id?`<button class="secondary small" onclick="openJob(${x.job_id})">Job</button>`:''}<button class="danger small" onclick="deleteCommunication(${x.id})">Delete</button></div></td></tr>`).join('')||'<tr><td colspan="7">No communications.</td></tr>'}</tbody></table></div>`};$('#commFilter').oninput=render;$('#commChannel').onchange=render;$('#exportComms').onclick=()=>exportTableCSV('RecruitIQ_Communications.csv',['Time','Channel','Direction','Recipient','Subject','Message'],rows.map(x=>[x.created_at,x.channel,x.direction,x.recipient,x.subject,x.message]));render()}
async function deleteCommunication(id){if(!confirm('Delete this communication?'))return;await api('/api/communications/'+id,{method:'DELETE'});communications()}

async function openCommunication(id=null){const w=rememberWindow(makeWindow((id?'View / Edit ':'Log ')+'Communication','Communication'));if(!w)return;try{const [cs,cls,js]=await Promise.all([api('/api/candidates'),api('/api/clients'),api('/api/jobs')]);const old=id?(await api('/api/communications')).find(x=>x.id===id)||{}:{};w.body.innerHTML=`<div class="card"><h3>${id?'Communication Details':'Log Communication'}</h3><div class="muted">Link this communication to the candidate, company and requirement so it is visible from every related profile.</div></div><form id="commForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id"><option value="">None</option>${cs.map(c=>`<option value="${c.id}" ${String(old.candidate_id)===String(c.id)?'selected':''}>${esc(c.name)} — ${esc(c.candidate_code)}</option>`).join('')}</select></div><div class="field"><label>Company</label><select name="client_id"><option value="">None</option>${cls.map(c=>`<option value="${c.id}" ${String(old.client_id)===String(c.id)?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div><div class="field"><label>Job</label><select name="job_id"><option value="">None</option>${js.map(j=>`<option value="${j.id}" ${String(old.job_id)===String(j.id)?'selected':''}>${esc(j.job_code)} — ${esc(j.title)}</option>`).join('')}</select></div>${optsSelect('channel','Channel',old.channel||'Note',['Call','Email','WhatsApp','Telegram','SMS','Meeting','Note'],false)}${optsSelect('direction','Direction',old.direction||'outbound',['outbound','inbound'],false)}${inp('recipient','Recipient',old.recipient||'')}${inp('subject','Subject',old.subject||'')}<div class="field full"><label>Message / Summary</label><textarea name="message" rows="10">${esc(old.message||'')}</textarea></div><div class="actions full"><button class="primary">${id?'Save Changes':'Save Communication'}</button>${id?'<button type="button" class="danger" id="deleteCommBtn">Delete</button>':''}</div></form>`;w.body.querySelector('#commForm').onsubmit=async e=>{e.preventDefault();let o=Object.fromEntries(new FormData(e.target));['candidate_id','client_id','job_id'].forEach(k=>o[k]=o[k]?Number(o[k]):null);await api(id?'/api/communications/'+id:'/api/communications',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();communications()};if(id)w.body.querySelector('#deleteCommBtn').onclick=()=>deleteCommunication(id)}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function reports(){const [s,r,c,f]=await Promise.all([api('/api/reports/summary'),api('/api/reports/recruiter'),api('/api/reports/client'),api('/api/reports/funnel')]);$('#content').innerHTML=`<div class="kpi-grid">${[['Candidates',s.candidates],['Active Candidates',s.active_candidates],['Open Jobs',s.open_jobs],['Clients',s.clients],['Interviews',s.interviews],['Pending Feedback',s.pending_feedback],['Offers',s.offers],['Placements',s.placements],['Active Contracts',s.active_contracts],['Contracts ≤30d',s.contract_expiring_30],['Revenue',`₹${Number(s.revenue).toLocaleString('en-IN')}`],['Outstanding',`₹${Number(s.outstanding).toLocaleString('en-IN')}`]].map(x=>`<div class="card"><span>${esc(x[0])}</span><b>${esc(x[1])}</b></div>`).join('')}</div><div class="grid"><div class="card"><h3>Recruiter Overview</h3>${tableRows(r,[['recruiter','Recruiter'],['candidates','Candidates'],['jobs','Jobs'],['placements','Placements']])}</div><div class="card"><h3>Client Overview</h3>${tableRows(c,[['client','Client'],['jobs','Jobs'],['placements','Placements'],['revenue','Revenue']])}</div></div><div class="card"><h3>Recruitment Funnel</h3>${tableRows(f,[['stage','Stage'],['count','Count']])}</div>`}

async function settings(){
  const [s,cp,h,branches,depts,teams,templates,rules,scheduled]=await Promise.all([api('/api/settings'),api('/api/company-profile'),api('/api/system/health'),api('/api/org/branches'),api('/api/org/departments'),api('/api/org/teams'),api('/api/email-templates'),api('/api/workflow-rules'),api('/api/scheduled-exports')]);
  $('#content').innerHTML=`<div class="grid"><div class="card"><h3>Company Profile & Branding</h3><div class="brand-preview">${cp.logo_path?`<img src="/company-logo">`:''}<div><b>${esc(cp.display_name||cp.legal_name||'Company not configured')}</b><br><span class="muted">${esc(cp.website)}</span></div></div><div class="actions" style="margin-top:10px"><button class="primary" onclick="openCompanyProfile()">Configure Company</button></div></div><div class="card"><h3>System Health</h3><p>Database: <b>${esc(h.database)}</b></p><p>Documents: <b>${h.documents}</b></p><p>Disk Free: <b>${h.disk_free_gb} GB</b></p><p>Last Backup: <b>${esc(h.backup_last)}</b></p><button class="secondary" onclick="showSystemHealth()">Details</button></div></div>
  <div class="grid"><div class="card"><h3>Telegram</h3><form id="tg"><label><input type="checkbox" name="enabled" ${s.telegram_enabled?'checked':''}> Enabled</label>${inp('bot_token','Bot Token','','password')}${inp('chat_id','Default Chat ID',s.telegram_chat_id||'')}<div class="actions"><button class="primary">Save</button><button type="button" class="secondary" onclick="testTelegram()">Test</button></div></form></div>
  <div class="card"><h3>Email / SMTP</h3><form id="smtp"><div class="field"><label>Enabled</label><select name="enabled"><option value="false" ${!s.smtp_enabled?'selected':''}>No</option><option value="true" ${s.smtp_enabled?'selected':''}>Yes</option></select></div>${inp('host','SMTP Host',s.smtp_host||'')}${inp('port','SMTP Port',s.smtp_port||587,'number')}${inp('username','SMTP Username',s.smtp_username||'')}${inp('password','SMTP Password','','password')}${inp('from_email','From Email',s.smtp_from_email||'')}<div class="actions full"><button class="primary">Save Email Settings</button></div></form></div></div>
  <div class="grid"><div class="card"><div class="toolbar"><div><h3>Organization</h3><div class="muted">${branches.length} branches • ${depts.length} departments • ${teams.length} teams</div></div><button class="secondary" onclick="openOrgManager()">Manage</button></div></div><div class="card"><div class="toolbar"><div><h3>Automation & Workflow</h3><div class="muted">${rules.length} workflow rules • scheduled exports: ${scheduled.length}</div></div><button class="secondary" onclick="openWorkflowManager()">Manage</button></div><button class="secondary" onclick="runWorkflows()">Run Automation Now</button></div><div class="card"><div class="toolbar"><div><h3>Email Templates</h3><div class="muted">${templates.length} templates</div></div><button class="secondary" onclick="openEmailTemplateManager()">Manage</button></div></div></div>
  <div class="grid"><div class="card"><h3>Appearance</h3><div class="formgrid"><div class="field"><label>Theme</label><select id="themeSelect"><option value="light">Light</option><option value="dark">Dark</option><option value="blue">Blue</option><option value="slate">Slate</option></select></div><div class="field"><label>Font</label><select id="fontSelect"><option>Inter</option><option>Segoe UI</option><option>Arial</option><option>Roboto</option><option>Verdana</option><option>Tahoma</option></select></div></div><div class="actions" style="margin-top:8px"><button class="primary" id="saveAppearance">Apply Appearance</button></div></div></div><div class="card"><h3>Backup & Restore</h3><div class="actions"><button class="primary" onclick="backup()">Create Backup</button><button class="secondary" onclick="openRestoreBackup()">Restore SQLite Backup</button></div><div class="muted">Always create a safety backup before restoring.</div></div>`;
  $('#tg').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);await api('/api/settings/telegram',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:f.get('enabled')==='on',bot_token:f.get('bot_token'),chat_id:f.get('chat_id')})});alert('Telegram settings saved')};
  $('#smtp').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);await api('/api/settings/email',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:f.get('enabled')==='true',host:f.get('host'),port:Number(f.get('port')||587),username:f.get('username'),password:f.get('password'),from_email:f.get('from_email'),use_tls:true,use_ssl:false})});alert('Email settings saved')};
}

async function openCompanyProfile(){const w=rememberWindow(makeWindow('Company Profile','CompanyProfile'));if(!w)return;try{const c=await api('/api/company-profile');w.body.innerHTML=`<form id="companyForm" class="formgrid">${inp('legal_name','Legal Company Name',c.legal_name)}${inp('display_name','Display Name',c.display_name,'text',true)}${inp('address','Address',c.address)}${inp('city','City',c.city)}${inp('state','State',c.state)}${inp('country','Country',c.country)}${inp('pin','PIN',c.pin)}${inp('phone','Phone',c.phone)}${inp('email','Email',c.email,'email')}${inp('website','Website',c.website)}${inp('gst_number','GST / Tax Number',c.gst_number)}${inp('pan_number','PAN / Tax ID',c.pan_number)}${inp('registration_number','Registration Number',c.registration_number)}${inp('currency','Currency',c.currency)}${inp('timezone','Timezone',c.timezone)}${inp('date_format','Date Format',c.date_format)}${inp('financial_year','Financial Year',c.financial_year)}${inp('primary_contact_name','Primary Contact',c.primary_contact_name)}${inp('primary_contact_email','Primary Contact Email',c.primary_contact_email,'email')}${inp('primary_contact_phone','Primary Contact Phone',c.primary_contact_phone)}<div class="field full"><label>Email Signature</label><textarea name="email_signature">${esc(c.email_signature)}</textarea></div><div class="field full"><label>Telegram Signature</label><textarea name="telegram_signature">${esc(c.telegram_signature)}</textarea></div><div class="field full"><label>Report Footer</label><textarea name="footer_text">${esc(c.footer_text)}</textarea></div>${inp('brand_color','Brand Color',c.brand_color)}${inp('secondary_color','Secondary Brand Color',c.secondary_color)}<div class="actions full"><button class="primary">Save Company Profile</button></div></form><hr><h3>Logo</h3><form id="logoForm"><input name="file" type="file" accept=".png,.jpg,.jpeg,.webp,.svg" required><button class="secondary">Upload Logo</button></form><div id="companyResult" class="muted"></div>`;w.body.querySelector('#companyForm').onsubmit=async e=>{e.preventDefault();const o=Object.fromEntries(new FormData(e.target));try{await api('/api/company-profile',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});applyCompanyBrand(o);if(w.win.opener&&!w.win.opener.closed&&typeof w.win.opener.applyCompanyBrand==='function'){w.win.opener.applyCompanyBrand(o);}w.body.querySelector('#companyResult').textContent='Company profile saved.';setTimeout(()=>w.win.close(),500)}catch(err){w.body.querySelector('#companyResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};w.body.querySelector('#logoForm').onsubmit=async e=>{e.preventDefault();const fd=new FormData(e.target);const r=await api('/api/company-profile/logo',{method:'POST',body:fd});w.body.querySelector('#companyResult').textContent='Logo uploaded.'}}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function openOrgManager(){const w=rememberWindow(makeWindow('Organization','Organization'));if(!w)return;try{const [b,d,t,u]=await Promise.all([api('/api/org/branches'),api('/api/org/departments'),api('/api/org/teams'),api('/api/admin/users').catch(()=>[])]);w.body.innerHTML=`<h3>Branches</h3><div class="actions"><button class="primary" id="addBranch">+ Branch</button></div>${tableRows(b,[['name','Name'],['code','Code'],['city','City'],['state','State'],['active','Active']])}<h3>Departments</h3><div class="actions"><button class="primary" id="addDept">+ Department</button></div>${tableRows(d,[['name','Name'],['code','Code'],['active','Active']])}<h3>Teams</h3><div class="actions"><button class="primary" id="addTeam">+ Team</button></div>${tableRows(t,[['name','Team'],['department','Department'],['branch','Branch'],['manager','Manager'],['active','Active']])}`;w.body.querySelector('#addBranch').onclick=async()=>{const name=w.win.prompt('Branch name');if(!name)return;const code=w.win.prompt('Code','');await api('/api/org/branches',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,code})});w.win.close();openOrgManager()};w.body.querySelector('#addDept').onclick=async()=>{const name=w.win.prompt('Department name');if(!name)return;const code=w.win.prompt('Code','');await api('/api/org/departments',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,code})});w.win.close();openOrgManager()};w.body.querySelector('#addTeam').onclick=async()=>{const name=w.win.prompt('Team name');if(!name)return;await api('/api/org/teams',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name})});w.win.close();openOrgManager()}}catch(e){w.win.alert(String(e.message||e));w.win.close()}}

async function openEmailTemplateManager(){const w=rememberWindow(makeWindow('Email Templates','EmailTemplates'));if(!w)return;const rows=await api('/api/email-templates');w.body.innerHTML=`<div class="toolbar"><h3>Email Templates</h3><button class="primary" id="newTemplate">+ Template</button></div>${rows.map(x=>`<div class="card"><b>${esc(x.name)}</b><br><span class="muted">${esc(x.subject)}</span><div class="actions" style="margin-top:5px"><button class="secondary small" onclick="openEmailTemplate(${x.id})">Edit</button></div></div>`).join('')||'<div class="muted">No templates.</div>'}`;w.body.querySelector('#newTemplate').onclick=()=>openEmailTemplate()}
async function openEmailTemplate(id=null){const w=rememberWindow(makeWindow((id?'Edit':'New')+' Email Template','EmailTemplate'));if(!w)return;const rows=await api('/api/email-templates'),x=id?rows.find(r=>r.id===id):{name:'',subject:'',body:'',active:true};w.body.innerHTML=`<form id="tplForm"><div class="formgrid">${inp('name','Name',x.name,'text',true)}${inp('subject','Subject',x.subject,'text',true)}<div class="field full"><label>Body</label><textarea name="body" rows="14">${esc(x.body)}</textarea></div><div class="field"><label><input type="checkbox" name="active" ${x.active?'checked':''}> Active</label></div></div><div class="actions"><button class="primary">Save</button>${id?'<button type="button" class="danger" id="deleteTpl">Delete</button>':''}</div></form>`;w.body.querySelector('#tplForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);const o={name:f.get('name'),subject:f.get('subject'),body:f.get('body'),active:f.get('active')==='on'};await api(id?'/api/email-templates/'+id:'/api/email-templates',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();openEmailTemplateManager()};if(id)w.body.querySelector('#deleteTpl').onclick=async()=>{await api('/api/email-templates/'+id,{method:'DELETE'});w.win.close();openEmailTemplateManager()}}

async function openWorkflowManager(){const w=rememberWindow(makeWindow('Workflow Automation','WorkflowRules'));if(!w)return;const [rows,sched]=await Promise.all([api('/api/workflow-rules'),api('/api/scheduled-exports')]);w.body.innerHTML=`<h3>Workflow Rules</h3><div class="actions"><button class="primary" id="newRule">+ Rule</button><button class="secondary" id="runRules">Run Now</button></div>${rows.map(x=>`<div class="card"><b>${esc(x.name)}</b> <span class="badge">${esc(x.event_type)}</span><br>${esc(x.action_type)} • condition: ${esc(x.condition_value)} • ${x.active?'Active':'Inactive'}<div class="actions"><button class="secondary small" onclick="openWorkflowRule(${x.id})">Edit</button></div></div>`).join('')||'<div class="muted">No workflow rules.</div>'}<h3>Scheduled Candidate Exports</h3><div class="actions"><button class="primary" id="newSched">+ Schedule</button></div>${sched.map(x=>`<div class="card"><b>${esc(x.name)}</b> • ${esc(x.entity)} • ${esc(x.frequency)} at ${String(x.hour).padStart(2,'0')}:${String(x.minute).padStart(2,'0')} • ${esc(x.destination_type)} • ${x.active?'Active':'Inactive'}<div class="actions"><button class="secondary small" onclick="runScheduledExport(${x.id})">Run</button><button class="secondary small" onclick="openScheduledExport(${x.id})">Edit</button></div></div>`).join('')||'<div class="muted">No scheduled exports.</div>'}`;w.body.querySelector('#newRule').onclick=()=>openWorkflowRule();w.body.querySelector('#runRules').onclick=()=>runWorkflows();w.body.querySelector('#newSched').onclick=()=>openScheduledExport()}
async function openWorkflowRule(id=null){const w=rememberWindow(makeWindow((id?'Edit':'New')+' Workflow Rule','WorkflowRule'));if(!w)return;const rows=await api('/api/workflow-rules'),x=id?rows.find(r=>r.id===id):{name:'',event_type:'contract_expiry_days',condition_value:'30',action_type:'create_task',action_config:{},active:true};w.body.innerHTML=`<form id="ruleForm" class="formgrid">${inp('name','Rule Name',x.name,'text',true)}<div class="field"><label>Event</label><select name="event_type"><option value="contract_expiry_days">Contract expiry exactly N days</option><option value="document_expiry_days">Document expiry exactly N days</option><option value="followup_overdue_days">Follow-up overdue N days</option><option value="requirement_age_days">Open requirement age N days</option><option value="interview_feedback_hours">Interview feedback pending N hours</option></select></div>${inp('condition_value','Condition',x.condition_value)}<div class="field"><label>Action</label><select name="action_type"><option value="create_task">Create Task</option><option value="telegram">Telegram Alert</option></select></div>${inp('message','Telegram Message / Task Title',(x.action_config||{}).message||(x.action_config||{}).title||'')}${inp('priority','Task Priority',(x.action_config||{}).priority||'Medium')}<div class="field"><label><input type="checkbox" name="active" ${x.active?'checked':''}> Active</label></div><div class="actions full"><button class="primary">Save Rule</button>${id?'<button type="button" class="danger" id="deleteRule">Delete</button>':''}</div></form>`;w.body.querySelector('#ruleForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target),cfg={title:f.get('message'),message:f.get('message'),priority:f.get('priority')};const o={name:f.get('name'),event_type:f.get('event_type'),condition_value:f.get('condition_value'),action_type:f.get('action_type'),action_config:cfg,active:f.get('active')==='on'};await api(id?'/api/workflow-rules/'+id:'/api/workflow-rules',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});w.win.close();openWorkflowManager()};if(id)w.body.querySelector('#deleteRule').onclick=async()=>{await api('/api/workflow-rules/'+id,{method:'DELETE'});w.win.close();openWorkflowManager()}}
async function runWorkflows(){const r=await api('/api/workflows/run',{method:'POST'});alert(`Automation completed. Tasks created: ${r.tasks_created?.length||0}`)}
async function openScheduledExport(id=null){
  const w=rememberWindow(makeWindow((id?'Edit':'New')+' Scheduled Export','ScheduledExport'));if(!w)return;
  try{
    const rows=await api('/api/scheduled-exports');
    const x=id?(rows.find(r=>r.id===id)||{}):{name:'',entity:'candidates',filter_json:{},frequency:'daily',hour:9,minute:0,destination_type:'local',destination:'',active:true};
    const entities=['candidates','clients','jobs','interviews','contracts','placements'];
    w.body.innerHTML=`<form id="schedForm" class="formgrid">${inp('name','Name',x.name,'text',true)}<div class="field"><label>Entity</label><select name="entity">${entities.map(e=>`<option value="${e}" ${x.entity===e?'selected':''}>${e}</option>`).join('')}</select></div>${inp('hour','Hour',x.hour??9,'number')}${inp('minute','Minute',x.minute??0,'number')}<div class="field"><label>Frequency</label><select name="frequency"><option value="daily" ${x.frequency==='daily'?'selected':''}>Daily</option><option value="weekly" ${x.frequency==='weekly'?'selected':''}>Weekly</option></select></div><div class="field"><label>Destination</label><select name="destination_type"><option value="local" ${x.destination_type==='local'?'selected':''}>Save to local backup folder</option><option value="email" ${x.destination_type==='email'?'selected':''}>Email as attachment</option><option value="telegram" ${x.destination_type==='telegram'?'selected':''}>Telegram document</option></select></div>${inp('destination','Destination (comma-separated emails or chat IDs)',x.destination||'')}<div class="field"><label><input type="checkbox" name="active" ${x.active!==false?'checked':''}> Active</label></div><div class="field full"><label>Filter JSON (optional)</label><textarea name="filter_json" rows="5">${esc(JSON.stringify(x.filter_json||{},null,2))}</textarea></div><div class="actions full"><button class="primary">Save Schedule</button>${id?'<button type="button" class="danger" id="deleteSched">Delete</button>':''}</div><div id="schedResult" class="muted full"></div></form>`;
    w.body.querySelector('#schedForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);let filters={};try{filters=JSON.parse(f.get('filter_json')||'{}')}catch(_){w.body.querySelector('#schedResult').innerHTML='<span class="danger-text">Filter JSON is not valid.</span>';return}const payload={name:f.get('name'),entity:f.get('entity'),filter_json:filters,frequency:f.get('frequency'),hour:Number(f.get('hour')||9),minute:Number(f.get('minute')||0),destination_type:f.get('destination_type'),destination:f.get('destination'),active:f.get('active')==='on'};try{await api(id?'/api/scheduled-exports/'+id:'/api/scheduled-exports',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});w.win.close();openWorkflowManager()}catch(err){w.body.querySelector('#schedResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
    if(id)w.body.querySelector('#deleteSched').onclick=async()=>{if(!w.win.confirm('Delete this scheduled export?'))return;await api('/api/scheduled-exports/'+id,{method:'DELETE'});w.win.close();openWorkflowManager()};
  }catch(err){w.win.alert(String(err.message||err));w.win.close()}
}
async function runScheduledExport(id){const r=await api('/api/scheduled-exports/'+id+'/run',{method:'POST'});alert(`Scheduled export complete. ${r.records} records.\n${r.path}`)}
async function showSystemHealth(){const h=await api('/api/system/health');const w=rememberWindow(makeWindow('System Health','SystemHealth'));if(!w)return;w.body.innerHTML=`<h2>System Health</h2>${tableRows(Object.entries(h).map(([k,v],i)=>({id:i,key:k,value:String(v)})),[['key','Metric'],['value','Value']])}`}
async function openRestoreBackup(){const w=rememberWindow(makeWindow('Restore Backup','RestoreBackup'));if(!w)return;w.body.innerHTML=`<div class="notice">Restore is currently supported for SQLite backup ZIPs. A safety copy is created before replacement.</div><form id="restoreForm"><input name="file" type="file" accept=".zip" required><div class="actions"><button class="danger">Restore Database</button></div><div id="restoreResult" class="muted"></div></form>`;w.body.querySelector('#restoreForm').onsubmit=async e=>{e.preventDefault();if(!w.win.confirm('Restore this SQLite backup? RecruitIQ must be restarted afterwards.'))return;try{const fd=new FormData(e.target);const r=await api('/api/backup/restore',{method:'POST',body:fd});w.body.querySelector('#restoreResult').textContent=r.message; }catch(err){w.body.querySelector('#restoreResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}
}


async function openAdminUser(id=null){
  const w=rememberWindow(makeWindow((id?'Edit':'New')+' User','AdminUser'));if(!w)return;
  try{
    const roles=await api('/api/admin/roles');const users=id?await api('/api/admin/users'):[];
    const u=id?users.find(x=>x.id===id):{username:'',full_name:'',email:'',role:'recruiter',active:true,two_factor_enabled:false};
    w.body.innerHTML=`<div class="meta-line">${id?`Created by: ${esc(u.created_by_user_id||'')} • Last login: ${esc(u.last_login||'Never')}`:'New users must change their password at first login.'}</div><form id="adminUserForm" class="formgrid">${inp('username','Username',u.username,'text',true)}${inp('full_name','Full Name',u.full_name)}${inp('email','Email',u.email,'email')}<div class="field"><label>Role</label><select name="role">${roles.map(r=>`<option value="${esc(r.name)}" ${r.name===u.role?'selected':''}>${esc(r.display_name)}</option>`).join('')}</select></div>${inp('password',id?'Reset Password (optional)':'Password','', 'password',!id)}<div class="field"><label><input type="checkbox" name="active" ${u.active?'checked':''}> Active</label></div><div class="field"><label>Two-factor authentication</label><div class="notice">${u.two_factor_enabled?'Enabled':'Disabled'}</div>${id?`<div class="actions"><button type="button" class="secondary small" id="setup2fa">${u.two_factor_enabled?'Reset 2FA Setup':'Set up 2FA'}</button>${u.two_factor_enabled?'<button type="button" class="danger small" id="disable2fa">Disable 2FA</button>':''}</div>`:''}</div><div id="twoFactorInfo"></div><div class="actions full"><button class="primary">Save User</button>${id?`<button type="button" class="danger" id="deactivateUser">Deactivate</button>`:''}</div><div id="userResult" class="field full"></div></form>`;
    const form=w.body.querySelector('#adminUserForm');
    form.onsubmit=async e=>{e.preventDefault();const f=new FormData(form);const payload={username:f.get('username'),full_name:f.get('full_name'),email:f.get('email'),role:f.get('role'),active:f.get('active')==='on',password:f.get('password')||null};try{await api(id?'/api/admin/users/'+id:'/api/admin/users',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});w.win.close();admin()}catch(err){w.body.querySelector('#userResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
    if(id){
      w.body.querySelector('#deactivateUser').onclick=async()=>{try{await api('/api/admin/users/'+id,{method:'DELETE'});w.win.close();admin()}catch(err){w.body.querySelector('#userResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
      w.body.querySelector('#setup2fa')?.addEventListener('click',async()=>{try{const r=await api('/api/admin/users/'+id+'/2fa/setup',{method:'POST'});w.body.querySelector('#twoFactorInfo').innerHTML=`<div class="notice"><b>Authenticator setup secret</b><br><code>${esc(r.secret)}</code><br><span class="muted">Add this secret to an authenticator app, then provide the current code below.</span><div class="field"><label>Current code</label><input id="admin2faCode" inputmode="numeric"></div><button type="button" class="primary small" id="enable2fa">Enable</button></div>`;w.body.querySelector('#enable2fa').onclick=async()=>{try{await api('/api/admin/users/'+id+'/2fa/enable',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:w.body.querySelector('#admin2faCode').value,secret:r.secret})});w.body.querySelector('#twoFactorInfo').innerHTML='<span class="change-pill">2FA enabled.</span>';setTimeout(()=>{w.win.close();admin()},600)}catch(err){w.win.alert(String(err.message||err))}}}catch(err){w.win.alert(String(err.message||err))}});
      w.body.querySelector('#disable2fa')?.addEventListener('click',async()=>{if(!w.win.confirm('Disable 2FA for this user?'))return;try{await api('/api/admin/users/'+id+'/2fa/disable',{method:'POST'});w.win.close();admin()}catch(err){w.win.alert(String(err.message||err))}});
    }
  }catch(err){w.win.alert(String(err.message||err));w.win.close()}
}

async function candidates(){
  await loadOptions();
  const hidden=localStorage.getItem('recruitiq.candidateFiltersHidden')==='1';
  const saved=await api('/api/saved-searches?entity=candidates').catch(()=>[]);
  $('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Candidate Filters</h3><div class="muted">Combine as many criteria as required. Filters can be hidden when you need more table space.</div></div><div class="actions"><select id="savedSearchSelect"><option value="">Saved searches</option>${saved.map(x=>`<option value="${x.id}">${esc(x.name)}${x.shared?' • Shared':''}</option>`).join('')}</select><button type="button" class="secondary" id="saveSearchBtn">Save Search</button><button type="button" class="secondary" id="toggleCandidateFilters">${hidden?'Show Filters':'Hide Filters'}</button><button class="primary" onclick="openCandidate()">+ Candidate</button></div></div><div id="candidateFilterPanel" class="filter-panel ${hidden?'collapsed':''}"><form id="cf" class="filters">${inp('q','Search text')}${optsSelect('status','Status','',opts.candidate_status)}${optsSelect('employment_type','Employment Type','',opts.employment_type)}${optsSelect('availability','Availability','',opts.availability)}${optsSelect('source','Source','',opts.source)}${inp('recruiter','Recruiter')}${inp('city','City')}${inp('state','State')}${inp('current_company','Company')}${inp('experience_min','Min Experience','', 'number')}${inp('experience_max','Max Experience','', 'number')}${inp('notice_max','Max Notice Days','', 'number')}${inp('ctc_min','Min CTC LPA','', 'number')}${inp('ctc_max','Max CTC LPA','', 'number')}${inp('contract_after','Contract From','', 'date')}${inp('contract_before','Contract Until','', 'date')}<div class="field"><label>Follow-ups</label><select name="followup_due"><option value="">All</option><option value="true">Due / overdue</option></select></div><div class="actions full"><button class="primary">Apply</button><button type="button" class="secondary" onclick="document.getElementById('cf').reset();loadCandidateResults()">Clear</button><button type="button" class="secondary" onclick="exportFiltered('xlsx')">Export XLSX</button><button type="button" class="secondary" onclick="exportFiltered('csv')">Export CSV</button></div></form></div></div><div id="candidateResults"></div>`;
  $('#toggleCandidateFilters').onclick=()=>toggleCandidateFilters();
  $('#cf').onsubmit=e=>{e.preventDefault();loadCandidateResults()};
  $('#savedSearchSelect').onchange=()=>{const x=saved.find(z=>String(z.id)===$('#savedSearchSelect').value);if(x){Object.entries(x.filters||{}).forEach(([k,v])=>{const el=$('#cf').querySelector(`[name="${k}"]`);if(el)el.value=v});loadCandidateResults()}};
  $('#saveSearchBtn').onclick=async()=>{const name=prompt('Saved search name');if(!name)return;try{await api('/api/saved-searches',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,entity:'candidates',filters:Object.fromEntries(new FormData($('#cf'))),shared:false})});alert('Search saved. Reopen Candidates to see it.')}catch(e){alert(String(e.message||e))}};
  loadCandidateResults();
}

async function importexport(){
  const batches=await api('/api/import-batches').catch(()=>[]);
  $('#content').innerHTML=`<div class="grid"><div class="card"><h3>Candidate Import</h3><div class="muted">XLSX/CSV import with validation, duplicate detection and rollback.</div><input id="imp" type="file" accept=".xlsx,.csv"><div class="actions"><button class="primary" onclick="previewImport()">Preview</button></div><div id="impResult"></div></div><div class="card"><h3>Templates</h3>${['candidates','jobs','clients','contracts','placements','interviews'].map(x=>`<p><a class="secondary" href="/api/templates/${x}.xlsx">Download ${x} template</a></p>`).join('')}</div><div class="card"><h3>Backup</h3><p class="muted">Database + document storage.</p><button class="primary" onclick="backup()">Create Backup</button></div></div><div class="card"><div class="toolbar"><div><h3>Import History</h3><div class="muted">Every bulk candidate import is reversible until its rollback is used.</div></div></div><div class="table-wrap"><table><thead><tr><th>Batch</th><th>File</th><th>Rows</th><th>Created</th><th>Updated</th><th>Errors</th><th>Status</th><th></th></tr></thead><tbody>${batches.map(b=>`<tr><td>${esc(b.batch_code)}</td><td>${esc(b.filename)}</td><td>${b.rows_total}</td><td>${b.created}</td><td>${b.updated}</td><td>${b.errors}</td><td>${esc(b.status)}</td><td>${b.rollback_available?`<button class="danger small" onclick="rollbackImport(${b.id})">Rollback</button>`:''}</td></tr>`).join('')||'<tr><td colspan="8">No imports yet.</td></tr>'}</tbody></table></div></div>`;
}
async function rollbackImport(id){if(!confirm('Rollback this entire candidate import? This will delete records created by the batch and restore records updated by the batch.'))return;try{const r=await api('/api/import-batches/'+id+'/rollback',{method:'POST'});alert(`Rollback complete. Restored: ${r.restored}; deleted: ${r.deleted}.`);importexport()}catch(e){alert(String(e.message||e))}}

async function reports(){
  const [s,r,c,f,dq]=await Promise.all([api('/api/reports/summary'),api('/api/reports/recruiter'),api('/api/reports/client'),api('/api/reports/funnel'),api('/api/reports/data-quality')]);
  $('#content').innerHTML=`<div class="kpi-grid">${[['Candidates',s.candidates],['Active Candidates',s.active_candidates],['Open Jobs',s.open_jobs],['Clients',s.clients],['Interviews',s.interviews],['Pending Feedback',s.pending_feedback],['Offers',s.offers],['Placements',s.placements],['Active Contracts',s.active_contracts],['Contracts ≤30d',s.contract_expiring_30],['Revenue',`₹${Number(s.revenue).toLocaleString('en-IN')}`],['Outstanding',`₹${Number(s.outstanding).toLocaleString('en-IN')}`]].map(x=>`<div class="card"><span>${esc(x[0])}</span><b>${esc(x[1])}</b></div>`).join('')}</div><div class="grid"><div class="card"><h3>Recruiter Overview</h3>${tableRows(r,[['recruiter','Recruiter'],['candidates','Candidates'],['jobs','Jobs'],['placements','Placements']])}</div><div class="card"><h3>Client Overview</h3>${tableRows(c,[['client','Client'],['jobs','Jobs'],['placements','Placements'],['revenue','Revenue']])}</div></div><div class="card"><h3>Recruitment Funnel</h3>${tableRows(f,[['stage','Stage'],['count','Count']])}</div><div class="card"><h3>Candidate Data Quality</h3><div class="muted">Use this to clean missing/outdated data.</div><div class="kpi-grid">${Object.entries(dq.metrics||{}).map(([k,v])=>`<div class="mini-card"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join('')}</div></div>`
}

async function openMyProfile(force=false){
  const w=rememberWindow(makeWindow('My Profile','Profile'));if(!w)return;
  try{const status=await api('/api/auth/2fa/status').catch(()=>({enabled:false}));w.body.innerHTML=`<div class="card"><h3>My Profile</h3><div class="meta-line">${esc(me?.full_name||me?.username)} • ${esc(me?.role)} • ${esc(me?.email||'')}</div><form id="profileForm" class="formgrid" style="margin-top:10px">${inp('current_password','Current Password','','password',true)}${inp('new_password','New Password (minimum 8)','', 'password',true)}${inp('confirm_password','Confirm New Password','','password',true)}<div class="actions full"><button class="primary">Change Password</button></div></form><hr><h3>Two-factor authentication</h3><p>Status: <b>${status.enabled?'Enabled':'Disabled'}</b></p><div class="actions">${status.enabled?'<button type="button" class="danger" id="disableMy2fa">Disable 2FA</button>':'<button type="button" class="secondary" id="setupMy2fa">Set up 2FA</button>'}</div><div id="profileResult" class="field full"></div></div>`;
  w.body.querySelector('#profileForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);if(f.get('new_password')!==f.get('confirm_password')){w.body.querySelector('#profileResult').innerHTML='<span class="danger-text">Passwords do not match.</span>';return}try{await api('/api/auth/change-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({current_password:f.get('current_password'),new_password:f.get('new_password')})});w.body.querySelector('#profileResult').innerHTML='<span class="change-pill">Password changed successfully.</span>';if(force)setTimeout(()=>{w.win.close();showPage('dashboard')},400)}catch(err){w.body.querySelector('#profileResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
  w.body.querySelector('#setupMy2fa')?.addEventListener('click',async()=>{try{const r=await api('/api/auth/2fa/setup',{method:'POST'});w.body.querySelector('#profileResult').innerHTML=`<div class="notice">Secret: <code>${esc(r.secret)}</code><br>Add it to your authenticator app, then enter the current code.${inp('my2fa_code','Authenticator Code','','text',true)}<button type="button" class="primary small" id="enableMy2fa">Enable</button></div>`;w.body.querySelector('#enableMy2fa').onclick=async()=>{try{await api('/api/auth/2fa/enable',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:w.body.querySelector('[name="my2fa_code"]').value,secret:r.secret})});w.body.querySelector('#profileResult').innerHTML='<span class="change-pill">2FA enabled. Future logins require the authenticator code.</span>'}catch(e){w.body.querySelector('#profileResult').innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}}}catch(e){w.body.querySelector('#profileResult').innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}});
  w.body.querySelector('#disableMy2fa')?.addEventListener('click',async()=>{try{await api('/api/auth/2fa/disable',{method:'POST'});w.body.querySelector('#profileResult').innerHTML='<span class="change-pill">2FA disabled.</span>'}catch(e){w.body.querySelector('#profileResult').innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}});
  }catch(e){w.win.alert(String(e.message||e));w.win.close()}
}

function applyCompanyBrand(c){
  const name=c?.display_name||c?.legal_name||'RecruitIQ';
  document.title=name+' — Recruitment Operations';
  document.querySelectorAll('.brand').forEach(el=>{el.textContent=name;});
  document.querySelectorAll('.login-brand').forEach(el=>{el.textContent=name;});
}

async function boot(){
  const form=document.getElementById('loginForm');
  if(form){ /* inline onsubmit is the authoritative login hook */ }
  try{
    me=await api('/api/auth/me');
    showApp();
    await loadOptions();
    try{ applyCompanyBrand(await api('/api/company-profile')); }catch(_){ }
    if(me.must_change_password) openMyProfile(true); else showPage('dashboard');
  }catch(_){ showLogin(); }
}


// ===================== RecruitIQ v12 consolidated UI =====================
function v12Download(url){window.open(url,'_blank','noopener');}
async function loadCandidateResults(){
  const form=$('#cf'); let qs=qstr(form); let rows=await api('/api/candidates?limit=10000&'+qs);
  $('#candidateResults').innerHTML=`<div class="toolbar"><div class="muted">${rows.length} records</div><div class="actions"><button class="secondary" id="compareSelectedBtn">Compare Selected</button><button class="secondary" id="exportSelectedCandidatesBtn">Export Selected XLSX</button></div></div><div class="table-wrap candidate-table-wrap"><table class="compact-table"><thead><tr><th><input type="checkbox" id="candidateSelectAll"></th><th>ID</th><th>Candidate</th><th>Email</th><th>Company</th><th>Designation</th><th>Exp</th><th>CTC</th><th>Notice</th><th>Employment Status</th><th>Availability</th><th>Contract End</th><th>Status</th><th>Created By</th><th>Updated By</th><th></th></tr></thead><tbody>${rows.map(c=>`<tr><td><input class="candidate-check" type="checkbox" value="${c.id}"></td><td>${esc(c.candidate_code)}</td><td><b class="link" onclick="viewCandidate(${c.id})">${esc(c.name)}</b></td><td>${esc(c.email)}</td><td>${esc(c.company)}</td><td>${esc(c.designation)}</td><td>${c.experience??''}</td><td>${c.current_ctc??''}</td><td>${c.notice_period??''}</td><td>${esc(c.employment_type)}</td><td>${esc(c.availability)}</td><td class="${c.contract_end&&new Date(c.contract_end)<=new Date(Date.now()+30*864e5)?'danger-text':''}">${esc(c.contract_end)}</td><td><span class="badge">${esc(c.status)}</span></td><td>${esc(c.created_by||'')}</td><td>${esc(c.updated_by||'')}</td><td><button class="secondary small" onclick="viewCandidate(${c.id})">Open</button></td></tr>`).join('')||'<tr><td colspan="16">No candidates match.</td></tr>'}</tbody></table></div>`;
  $('#candidateSelectAll').onchange=()=>document.querySelectorAll('.candidate-check').forEach(x=>x.checked=$('#candidateSelectAll').checked);
  $('#compareSelectedBtn').onclick=()=>{const ids=[...document.querySelectorAll('.candidate-check:checked')].map(x=>Number(x.value));if(ids.length<2){alert('Select at least two candidates to compare.');return}compareCandidates(ids)};
  $('#exportSelectedCandidatesBtn').onclick=()=>{const ids=[...document.querySelectorAll('.candidate-check:checked')].map(x=>x.value);if(!ids.length){alert('Select at least one candidate.');return}v12Download('/api/export/candidates.xlsx?'+qstr(form)+'&candidate_ids='+ids.join(','));};
}
async function compareCandidates(ids){
  const w=rememberWindow(makeWindow('Candidate Comparison','CandidateCompare'));if(!w)return;
  try{const cs=await Promise.all(ids.map(id=>api('/api/candidates/'+id)));const fields=[['name','Candidate'],['company','Current Company'],['designation','Designation'],['experience','Total Experience'],['relevant_experience','Relevant Experience'],['current_ctc','Current CTC'],['expected_ctc','Expected CTC'],['notice_period','Notice Days'],['employment_type','Employment Type'],['availability','Availability'],['city','City'],['preferred_location','Preferred Location'],['work_mode','Work Mode'],['contract_end','Contract End'],['status','Status'],['resource_status','Resource Status'],['source','Source'],['recruiter','Recruiter'],['last_verified','Last Verified'],['created_by','Created By'],['updated_by','Updated By']];w.body.innerHTML=`<h2>Candidate Comparison</h2><div class="table-wrap sticky-table-wrap"><table><thead><tr><th>Field</th>${cs.map(c=>`<th>${esc(c.name)}</th>`).join('')}</tr></thead><tbody>${fields.map(f=>`<tr><th>${esc(f[1])}</th>${cs.map(c=>`<td>${esc(c[f[0]]??'')}</td>`).join('')}</tr>`).join('')}</tbody></table></div><div class="actions">${cs.map(c=>`<button class="secondary" onclick="viewCandidate(${c.id})">Open ${esc(c.name)}</button>`).join('')}</div>`}catch(e){w.win.alert(String(e.message||e));w.win.close()}
}
async function tasks(){const rows=await api('/api/tasks');$('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Tasks & Follow-ups</h3><div class="muted">Linked candidate, client, job, contract or placement with edit/delete and export.</div></div><button class="primary" onclick="openTask()">+ Task</button></div><div class="filters"><div class="field"><label>Filter</label><input id="taskFilter" placeholder="Task / linked entity / assignee"></div><div class="field"><label>Status</label><select id="taskStatus"><option value="">All</option><option>Pending</option><option>Completed</option><option>Cancelled</option></select></div><div class="actions"><button class="secondary" id="exportTasks">Export CSV</button></div></div><div id="taskTable"></div></div>`;const render=()=>{let r=filterRows(rows,$('#taskFilter').value);if($('#taskStatus').value)r=r.filter(x=>x.status===$('#taskStatus').value);$('#taskTable').innerHTML=taskTable(r)};$('#taskFilter').oninput=render;$('#taskStatus').onchange=render;$('#exportTasks').onclick=()=>exportTableCSV('RecruitIQ_Tasks.csv',['Task','Due','Priority','Status','Assigned','Entity Type','Entity ID'],rows.map(x=>[x.title,x.due_at,x.priority,x.status,x.assigned_to,x.entity_type,x.entity_id]));render()}

function entityUploadForm(entityType,entityId){return `<form class="formgrid generic-upload"><input type="hidden" name="entity_type" value="${esc(entityType)}"><input type="hidden" name="entity_id" value="${entityId}">${optsSelect('category','Category','',opts.document_category,false)}${inp('expiry_date','Expiry Date','','date')}<div class="field"><label>File</label><input name="file" type="file" required></div><div class="actions full"><button class="primary">Upload Document</button></div><div class="upload-result muted"></div></form>`}
async function documents(){
  await loadOptions();let rows=await api('/api/documents');
  const docHTML=list=>`<div class="table-wrap sticky-table-wrap"><table><thead><tr><th>Document</th><th>Entity</th><th>Category</th><th>Version</th><th>Expiry</th><th>Verified</th><th>Uploaded By</th><th>Updated By</th><th>Actions</th></tr></thead><tbody>${list.map(d=>`<tr><td>${esc(d.filename)}</td><td>${esc(d.candidate)}</td><td>${esc(d.category)}</td><td>v${d.version}</td><td>${esc(d.expiry_date)}</td><td>${d.verified?'Yes':'No'}</td><td>${esc(d.uploaded_by||d.created_by||'')}</td><td>${esc(d.updated_by||'')}</td><td><a class="secondary small" target="_blank" href="/api/documents/${d.id}/download">Open</a> <button class="secondary small" onclick="editDocumentMeta(${d.id},${d.verified},'${esc(d.expiry_date)}','${esc(d.category)}')">Edit</button></td></tr>`).join('')||'<tr><td colspan="9">No documents.</td></tr>'}</tbody></table></div>`;
  $('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Document Vault</h3><div class="muted">Documents across candidates, clients, jobs, contracts and placements.</div></div><div class="actions"><input id="dq" placeholder="Search filename"><select id="docCat"><option value="">All categories</option>${(opts.document_category||[]).map(x=>`<option>${esc(x)}</option>`).join('')}</select></div></div><div id="docs">${docHTML(rows)}</div></div><div class="card"><h3>Upload to Any Entity</h3><form id="globalDocUpload" class="formgrid">${optsSelect('entity_type','Entity Type','candidate',['candidate','client','job','contract','placement'],false)}${inp('entity_id','Entity ID','','number',true)}${optsSelect('category','Category','',opts.document_category,false)}${inp('expiry_date','Expiry Date','','date')}<div class="field"><label>File</label><input name="file" type="file" required></div><div class="actions full"><button class="primary">Upload</button></div><div id="globalDocResult" class="muted"></div></form></div>`;
  async function reload(){let qs='q='+encodeURIComponent($('#dq').value||'')+'&category='+encodeURIComponent($('#docCat').value||'');let rr=await api('/api/documents?'+qs);$('#docs').innerHTML=docHTML(rr)};
  $('#dq').oninput=reload;$('#docCat').onchange=reload;
  $('#globalDocUpload').onsubmit=async e=>{e.preventDefault();try{const r=await api('/api/documents/upload',{method:'POST',body:new FormData(e.target)});$('#globalDocResult').textContent=r.duplicate?'Duplicate document detected.':'Document uploaded successfully.';e.target.reset();await reload()}catch(err){$('#globalDocResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}};
}
async function editDocumentMeta(id,verified,expiry,category){const w=rememberWindow(makeWindow('Document Details','DocumentMeta'));if(!w)return;w.body.innerHTML=`<form id="docMetaForm" class="formgrid">${optsSelect('category','Category',category,opts.document_category,false)}${inp('expiry_date','Expiry Date',expiry,'date')}<div class="field"><label><input type="checkbox" name="verified" ${verified?'checked':''}> Verified</label></div><div class="actions full"><button class="primary">Save</button></div><div id="docMetaResult" class="muted"></div></form>`;w.body.querySelector('#docMetaForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{await api('/api/documents/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({category:f.get('category'),expiry_date:f.get('expiry_date')||null,verified:f.get('verified')==='on'})});w.win.close();documents()}catch(err){w.body.querySelector('#docMetaResult').innerHTML=`<span class="danger-text">${esc(err.message||err)}</span>`}}}
async function importexport(){
  const entities=[['candidates','Candidates'],['clients','Clients'],['jobs','Jobs'],['interviews','Interviews'],['contracts','Contracts'],['placements','Placements']];const batches=await api('/api/import-batches').catch(()=>[]);
  $('#content').innerHTML=`<div class="card"><h3>Enterprise Import / Export</h3><div class="muted">Every supported entity can be imported from XLSX/CSV or exported to XLSX/CSV.</div><div class="grid">${entities.map(e=>`<div class="mini-card"><b>${e[1]}</b><div class="actions" style="margin-top:6px"><input type="file" id="imp_${e[0]}" accept=".xlsx,.csv"><button class="secondary small" onclick="previewEntityImport('${e[0]}')">Preview</button><button class="secondary small" onclick="importEntityNow('${e[0]}')">Import</button><a class="secondary small" href="/api/templates/${e[0]}.xlsx">Template</a><button class="secondary small" onclick="v12Download('/api/export/${e[0]}.xlsx')">Export XLSX</button><button class="secondary small" onclick="v12Download('/api/export/${e[0]}.csv')">Export CSV</button></div><div id="impRes_${e[0]}" class="muted"></div></div>`).join('')}</div></div><div class="card"><h3>Import History / Rollback</h3><div class="table-wrap sticky-table-wrap"><table><thead><tr><th>Batch</th><th>Entity</th><th>File</th><th>Total</th><th>Created</th><th>Updated</th><th>Errors</th><th>Status</th><th></th></tr></thead><tbody>${batches.map(b=>`<tr><td>${esc(b.batch_code)}</td><td>${esc(b.entity)}</td><td>${esc(b.filename)}</td><td>${b.rows_total}</td><td>${b.created}</td><td>${b.updated}</td><td>${b.errors}</td><td>${esc(b.status)}</td><td>${b.rollback_available?`<button class="danger small" onclick="rollbackImport(${b.id})">Rollback</button>`:''}</td></tr>`).join('')||'<tr><td colspan="9">No import history.</td></tr>'}</tbody></table></div></div><div class="card"><h3>Database / Backup</h3><div class="actions"><button class="primary" onclick="backup()">Create Backup</button><button class="secondary" onclick="openRestoreBackup()">Restore Backup</button></div></div>`;
}
async function previewEntityImport(entity){const f=document.querySelector('#imp_'+entity)?.files?.[0];if(!f)return alert('Select an XLSX or CSV file');try{const fd=new FormData();fd.append('file',f);const r=await api('/api/import/'+entity+'/preview',{method:'POST',body:fd});document.querySelector('#impRes_'+entity).innerHTML=`<div class="notice">Rows: ${r.rows}<br>Columns: ${r.columns.map(esc).join(', ')}</div>`}catch(e){document.querySelector('#impRes_'+entity).innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}}
async function importEntityNow(entity){const f=document.querySelector('#imp_'+entity)?.files?.[0];if(!f)return alert('Select a file first');if(!confirm('Import '+f.name+' into '+entity+'?'))return;try{const fd=new FormData();fd.append('file',f);const r=await api('/api/import/'+entity,{method:'POST',body:fd});document.querySelector('#impRes_'+entity).innerHTML=`<span class="change-pill">Created ${r.created} • Updated ${r.updated} • Errors ${r.errors} • Batch ${esc(r.batch_code)}</span>`;setTimeout(importexport,600)}catch(e){document.querySelector('#impRes_'+entity).innerHTML=`<span class="danger-text">${esc(e.message||e)}</span>`}}
async function settings(){
  const [s,cp,h,branches,depts,teams,templates,rules,scheduled]=await Promise.all([api('/api/settings'),api('/api/company-profile'),api('/api/system/health'),api('/api/org/branches'),api('/api/org/departments'),api('/api/org/teams'),api('/api/email-templates'),api('/api/workflow-rules'),api('/api/scheduled-exports')]);
  $('#content').innerHTML=`<div class="grid"><div class="card"><h3>Company Profile & Branding</h3><div class="brand-preview">${cp.logo_path?`<img src="/company-logo">`:''}<div><b>${esc(cp.display_name||cp.legal_name||'Company not configured')}</b><br>${esc(cp.legal_name)}<br><span class="muted">${esc(cp.address)} ${esc(cp.city)} ${esc(cp.state)} ${esc(cp.pin)}</span><br>${esc(cp.phone)} • ${esc(cp.email)} • ${esc(cp.website)}</div></div><div class="actions"><button class="primary" onclick="openCompanyProfile()">Configure Company</button></div><div class="muted">Company name, logo, legal details, email signature, Telegram signature and report footer flow into client-facing outputs.</div></div><div class="card"><h3>System Health</h3><p>Database: <b>${esc(h.database)}</b></p><p>Document Storage: <b>${esc(h.document_root)}</b></p><p>Documents: <b>${h.documents}</b></p><p>Disk Free: <b>${h.disk_free_gb} GB</b></p><p>Backup: <b>${esc(h.backup_last)}</b></p><button class="secondary" onclick="showSystemHealth()">Details</button></div></div>
  <div class="grid"><div class="card"><h3>Telegram</h3><form id="tg"><label><input type="checkbox" name="enabled" ${s.telegram_enabled?'checked':''}> Enabled</label>${inp('bot_token','Bot Token','','password')}${inp('chat_id','Default Chat ID',s.telegram_chat_id||'')}<div class="actions"><button class="primary">Save</button><button type="button" class="secondary" onclick="testTelegram()">Test</button></div></form></div><div class="card"><h3>Email / SMTP</h3><form id="smtp"><div class="field"><label>Enabled</label><select name="enabled"><option value="false" ${!s.smtp_enabled?'selected':''}>No</option><option value="true" ${s.smtp_enabled?'selected':''}>Yes</option></select></div>${inp('host','SMTP Host',s.smtp_host||'')}${inp('port','SMTP Port',s.smtp_port||587,'number')}${inp('username','SMTP Username',s.smtp_username||'')}${inp('password','SMTP Password','','password')}${inp('from_email','From Email',s.smtp_from_email||'')}<div class="actions full"><button class="primary">Save Email Settings</button></div></form></div></div>
  <div class="grid"><div class="card"><h3>Organization</h3><p>${branches.length} branches • ${depts.length} departments • ${teams.length} teams</p><button class="secondary" onclick="openOrgManager()">Manage Organization</button></div><div class="card"><h3>Automation</h3><p>${rules.length} workflow rules • ${scheduled.length} scheduled exports</p><div class="actions"><button class="secondary" onclick="openWorkflowManager()">Manage Workflow</button><button class="secondary" onclick="runWorkflows()">Run Rules</button></div></div><div class="card"><h3>Templates</h3><p>${templates.length} email templates</p><button class="secondary" onclick="openEmailTemplateManager()">Manage Email Templates</button></div></div>
  <div class="card"><h3>Backup & Restore</h3><div class="actions"><button class="primary" onclick="backup()">Create Backup</button><button class="secondary" onclick="openRestoreBackup()">Restore Backup</button></div><div class="muted">Back up database, documents and configuration before major changes.</div></div>`;
  $('#tg').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);await api('/api/settings/telegram',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:f.get('enabled')==='on',bot_token:f.get('bot_token'),chat_id:f.get('chat_id')})});alert('Telegram settings saved')};
  $('#smtp').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);await api('/api/settings/email',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:f.get('enabled')==='true',host:f.get('host'),port:Number(f.get('port')||587),username:f.get('username'),password:f.get('password'),from_email:f.get('from_email'),use_tls:true,use_ssl:false})});alert('Email settings saved')};
}


// Robust login binding: avoid DOM id/function name collisions and do not rely only on inline handlers.
document.addEventListener('DOMContentLoaded',()=>{
  const form=document.getElementById('loginForm');
  if(form){
    form.onsubmit=(ev)=>{ev.preventDefault(); loginUser(ev); return false;};
  }
  boot();
});

// v12 recruiter operations
pagePermissions.tracker='jobs.view';
pages.tracker=['Candidate Tracker','Track eligibility, submissions and interviews across every requirement'];
const sidebarToggle=$('#sidebarToggle');
if(sidebarToggle){const shell=$('#appShell');shell?.classList.toggle('sidebar-collapsed',localStorage.getItem('recruitiq.sidebarCollapsed')==='1');sidebarToggle.onclick=()=>{const next=shell.classList.toggle('sidebar-collapsed');localStorage.setItem('recruitiq.sidebarCollapsed',next?'1':'0')}}
async function tracker(){const rows=await api('/api/candidate-tracker');$('#content').innerHTML='<div class="card"><div class="toolbar"><div><h3>Candidate Requirement Tracker</h3><div class="muted">Eligibility, submissions and interviews across requirements.</div></div><input id="trackerQ" placeholder="Candidate, company or job"></div><div id="trackerTable"></div></div>';const render=()=>{const q=($('#trackerQ').value||'').toLowerCase(),list=rows.filter(x=>!q||Object.values(x).some(v=>String(v??'').toLowerCase().includes(q)));$('#trackerTable').innerHTML='<div class="sticky-table-wrap"><table><thead><tr><th>Candidate</th><th>Company</th><th>Requirement</th><th>Eligible</th><th>Tag</th><th>Submission</th><th>Interview</th></tr></thead><tbody>'+list.map(x=>'<tr><td><span class="link" onclick="viewCandidate('+x.candidate_id+')">'+esc(x.candidate)+'</span></td><td>'+esc(x.client||'-')+'</td><td><span class="link" onclick="openJob('+x.job_id+')">'+esc(x.job_code)+' — '+esc(x.job)+'</span></td><td>'+(x.eligible?'Yes':'No / do not submit')+'</td><td>'+esc(x.flag||'-')+'</td><td>'+esc(x.stage)+'</td><td>'+(x.interview_at?esc(x.interview_status)+' '+esc(x.interview_at):'Not scheduled')+'</td></tr>').join('')||'<tr><td colspan="7">No tracked links yet.</td></tr>'+'</tbody></table></div>'};$('#trackerQ').oninput=render;render()}


// v12.1 recruiter workflow: schedule directly from a requirement and deliberately
// browse the whole active talent pool when a recruiter needs a manual exception.
const v121OriginalOpenInterview=openInterview;
openInterview=async function(id=null,preselectedJobCandidateId=null){
  await v121OriginalOpenInterview(id);
  if(!id&&preselectedJobCandidateId){
    const child=Object.values(window.recruitiqWindows||{}).filter(x=>x&&!x.closed).at(-1);
    const select=child?.document.querySelector('select[name="job_candidate_id"]');
    if(select)select.value=String(preselectedJobCandidateId);
  }
};
const v121OriginalOpenJob=openJob;
openJob=async function(id=null){
  await v121OriginalOpenJob(id);
  if(!id)return;
  const child=Object.values(window.recruitiqWindows||{}).filter(x=>x&&!x.closed).at(-1);
  const pipeline=child?.document.querySelector('#pipeline');
  if(!pipeline||child.document.querySelector('#scheduleJobInterview_'+id))return;
  const rows=await api('/api/jobs/'+id+'/candidates');
  if(!rows.length)return;
  pipeline.insertAdjacentHTML('beforebegin',`<div class="card"><div class="toolbar"><div><h3>Schedule an interview</h3><div class="muted">Choose a candidate already added to this requirement.</div></div><div class="actions"><select id="scheduleJobInterview_${id}">${rows.map(x=>`<option value="${x.id}">${esc(x.candidate)}${x.stage?' — '+esc(x.stage):''}</option>`).join('')}</select><button class="primary" id="scheduleJobInterviewBtn_${id}">Schedule Interview</button></div></div></div>`);
  child.document.querySelector('#scheduleJobInterviewBtn_'+id).onclick=()=>openInterview(null,Number(child.document.querySelector('#scheduleJobInterview_'+id).value));
};
const v121BaseJobMatchFiltersHTML=jobMatchFiltersHTML;
jobMatchFiltersHTML=function(job,w){
  return v121BaseJobMatchFiltersHTML(job,w).replace('Find Suitable Candidates</button>','Find Suitable Candidates</button><button type="button" class="secondary" id="browseAllCandidates">Browse All Candidates</button>');
};
const v121BaseRenderJobMatches=renderJobMatches;
renderJobMatches=function(w,rows){
  v121BaseRenderJobMatches(w,rows);
  const browse=w.body.querySelector('#browseAllCandidates');
  if(browse)browse.onclick=()=>{
    const form=w.body.querySelector('#matchForm');if(!form)return;
    let manual=form.querySelector('[name="manual"]');
    if(!manual){manual=form.ownerDocument.createElement('input');manual.type='hidden';manual.name='manual';form.append(manual);}
    manual.value='true';runJobMatch(w,w.jobId);
  };
};


// v12.2 assignment feedback: explain skipped records and provide a direct
// one-candidate route alongside the bulk selection action.
const v122OriginalBulkAddJobCandidates=bulkAddJobCandidates;
bulkAddJobCandidates=async function(w,jobId){
  const ids=selectedMatchIds(w);
  if(!ids.length){w.win.alert('Select at least one candidate first, or use Add to Job beside an individual candidate.');return;}
  let added=0,alreadyLinked=0,failed=[];
  for(const id of ids){
    try{
      await api('/api/jobs/'+jobId+'/candidates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_id:id,stage:'Sourced'})});
      added++;
    }catch(err){
      const message=String(err.message||err);
      if(message.toLowerCase().includes('already linked'))alreadyLinked++;
      else failed.push(message);
    }
  }
  const detail=[added?('Added '+added+' candidate'+(added===1?'':'s')+' to the job.'):null,alreadyLinked?('Already in this job: '+alreadyLinked+'.'):null,failed.length?('Could not add '+failed.length+': '+failed[0]):null].filter(Boolean).join('\n');
  w.win.alert(detail||'No candidates were added.');
  await runJobMatch(w,jobId);
};
const v122BaseRenderJobMatches=renderJobMatches;
renderJobMatches=function(w,rows){
  v122BaseRenderJobMatches(w,rows);
  w.body.querySelectorAll('#matchResults tr').forEach(row=>{
    const box=row.querySelector('.match-check');
    const last=row.querySelector('td:last-child');
    if(!box||!last||box.disabled)return;
    const id=Number(box.value);
    const button=row.ownerDocument.createElement('button');
    button.type='button';button.className='secondary small';button.textContent='Add to Job';
    button.onclick=()=>addJobCandidateFromWindow(w,w.jobId,id);
    last.append(' ',button);
  });
};


// v12.3 Candidate Tracker: include partial matches before a recruiter submits them.
const v123CandidateTracker=true;
async function tracker(){
  const rows=await api('/api/candidate-tracker');
  $('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Candidate Requirement Tracker</h3><div class="muted">Potential matches and submitted candidates across every open requirement.</div></div><input id="trackerQ" placeholder="Candidate, company, requirement or skill"></div><div id="trackerTable"></div></div>`;
  const render=()=>{
    const q=($('#trackerQ').value||'').toLowerCase();
    const list=rows.filter(x=>!q||Object.values(x).some(v=>String(v??'').toLowerCase().includes(q)));
    $('#trackerTable').innerHTML=`<div class="sticky-table-wrap"><table class="compact-table"><thead><tr><th>Candidate</th><th>Company</th><th>Requirement</th><th>Match</th><th>Matched / Missing Skills</th><th>Submission Stage</th><th>Interview</th><th>Actions</th></tr></thead><tbody>${list.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span><br><span class="muted">${esc(x.candidate_code)}</span></td><td>${esc(x.client||'-')}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job_code)} — ${esc(x.job)}</span></td><td><b>${Number(x.match_score||0).toFixed(0)}%</b>${x.potential?'<br><span class="muted">Potential</span>':''}</td><td>${esc((x.matched_skills||[]).join(', ')||'No matched skills')}<br><span class="muted">Missing: ${esc((x.unmatched_skills||[]).join(', ')||'None')}</span></td><td>${esc(x.stage)}</td><td>${x.interview_at?`${esc(x.interview_status)}<br><span class="muted">${esc(x.interview_at)}</span>`:'Not scheduled'}</td><td><button class="secondary small" onclick="openJob(${x.job_id})">Requirement</button>${x.interview_id?` <button class="secondary small" onclick="openInterview(${x.interview_id})">Interview</button>`:''}</td></tr>`).join('')||'<tr><td colspan="8">No potential or tracked candidates found.</td></tr>'}</tbody></table></div>`;
  };
  $('#trackerQ').oninput=render;render();
}


// v12.4 Tracker column filters and explicit match-score display.
const v124TrackerColumnFilters=true;
async function tracker(){
  const rows=await api('/api/candidate-tracker');
  const unique=(key)=>[...new Set(rows.map(x=>String(x[key]||'')).filter(Boolean))].sort();
  const options=(items,label)=>'<option value="">All '+label+'</option>'+items.map(x=>'<option value="'+esc(x)+'">'+esc(x)+'</option>').join('');
  $('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Candidate Requirement Tracker</h3><div class="muted">Potential matches and submitted candidates across every open requirement.</div></div></div><div class="filters"><div class="field"><label>Candidate</label><input id="trackerCandidate" placeholder="Name or candidate code"></div><div class="field"><label>Company</label><select id="trackerCompany">${options(unique('client'),'companies')}</select></div><div class="field"><label>Requirement</label><select id="trackerJob">${options(unique('job'),'requirements')}</select></div><div class="field"><label>Minimum Match %</label><input id="trackerScore" type="number" min="0" max="100" placeholder="0"></div><div class="field"><label>Skills / gaps</label><input id="trackerSkills" placeholder="Python, FastAPI..."></div><div class="field"><label>Submission stage</label><select id="trackerStage">${options(unique('stage'),'stages')}</select></div><div class="field"><label>Interview</label><select id="trackerInterview">${options([...new Set(rows.map(x=>x.interview_status||'Not scheduled'))].sort(),'interview states')}</select></div><div class="actions"><button class="secondary" id="trackerClear">Clear filters</button></div></div><div id="trackerTable"></div></div>`;
  const render=()=>{const candidate=($('#trackerCandidate').value||'').toLowerCase(),company=$('#trackerCompany').value,job=$('#trackerJob').value,min=Number($('#trackerScore').value||0),skills=($('#trackerSkills').value||'').toLowerCase(),stage=$('#trackerStage').value,interview=$('#trackerInterview').value;const list=rows.filter(x=>(!candidate||[x.candidate,x.candidate_code].join(' ').toLowerCase().includes(candidate))&&(!company||x.client===company)&&(!job||x.job===job)&&Number(x.match_score||0)>=min&&(!skills||[...(x.matched_skills||[]),...(x.unmatched_skills||[])].join(' ').toLowerCase().includes(skills))&&(!stage||x.stage===stage)&&(!interview||(x.interview_status||'Not scheduled')===interview));$('#trackerTable').innerHTML=`<div class="toolbar"><span class="muted">${list.length} candidate / requirement records</span></div><div class="sticky-table-wrap"><table class="compact-table"><thead><tr><th>Candidate</th><th>Company</th><th>Requirement</th><th>Match</th><th>Matched / Missing Skills</th><th>Submission Stage</th><th>Interview</th><th>Actions</th></tr></thead><tbody>${list.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span><br><span class="muted">${esc(x.candidate_code)}</span></td><td>${esc(x.client||'-')}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job_code)} — ${esc(x.job)}</span></td><td><b>${Number(x.match_score||0).toFixed(0)}%</b>${x.potential?'<br><span class="muted">Potential</span>':''}</td><td>${esc((x.matched_skills||[]).join(', ')||'No matched skills')}<br><span class="muted">Missing: ${esc((x.unmatched_skills||[]).join(', ')||'None')}</span></td><td>${esc(x.stage)}</td><td>${x.interview_at?`${esc(x.interview_status)}<br><span class="muted">${esc(x.interview_at)}</span>`:'Not scheduled'}</td><td><button class="secondary small" onclick="openJob(${x.job_id})">Requirement</button>${x.interview_id?` <button class="secondary small" onclick="openInterview(${x.interview_id})">Interview</button>`:''}</td></tr>`).join('')||'<tr><td colspan="8">No records match these filters.</td></tr>'}</tbody></table></div>`};
  ['trackerCandidate','trackerCompany','trackerJob','trackerScore','trackerSkills','trackerStage','trackerInterview'].forEach(id=>{const el=$('#'+id);el.oninput=render;el.onchange=render;});
  $('#trackerClear').onclick=()=>{['trackerCandidate','trackerCompany','trackerJob','trackerScore','trackerSkills','trackerStage','trackerInterview'].forEach(id=>$('#'+id).value='');render();};
  render();
}


// v12.5 Tracker actions and candidate-profile eligibility view.
const v125TrackerInterviewScheduling=true;
async function trackerScheduleInterview(jobId,candidateId,jobCandidateId=null){
  let linkId=jobCandidateId;
  if(!linkId){
    try{const created=await api('/api/jobs/'+jobId+'/candidates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_id:Number(candidateId),stage:'Sourced'})});linkId=created.id;}
    catch(err){const linked=await api('/api/jobs/'+jobId+'/candidates');const existing=linked.find(x=>x.candidate_id===Number(candidateId));if(!existing)throw err;linkId=existing.id;}
  }
  openInterview(null,linkId);
}
async function tracker(){
  const rows=await api('/api/candidate-tracker');
  const unique=(key)=>[...new Set(rows.map(x=>String(x[key]||'')).filter(Boolean))].sort();
  const options=(items,label)=>'<option value="">All '+label+'</option>'+items.map(x=>'<option value="'+esc(x)+'">'+esc(x)+'</option>').join('');
  $('#content').innerHTML=`<div class="card"><div class="toolbar"><div><h3>Candidate Requirement Tracker</h3><div class="muted">Potential matches, submissions and interviews across every open requirement.</div></div></div><div class="filters"><div class="field"><label>Candidate</label><input id="trackerCandidate" placeholder="Name or candidate code"></div><div class="field"><label>Company</label><select id="trackerCompany">${options(unique('client'),'companies')}</select></div><div class="field"><label>Requirement</label><select id="trackerJob">${options(unique('job'),'requirements')}</select></div><div class="field"><label>Minimum Match %</label><input id="trackerScore" type="number" min="0" max="100" placeholder="0"></div><div class="field"><label>Skills / gaps</label><input id="trackerSkills" placeholder="Python, FastAPI..."></div><div class="field"><label>Submission stage</label><select id="trackerStage">${options(unique('stage'),'stages')}</select></div><div class="field"><label>Interview</label><select id="trackerInterview">${options([...new Set(rows.map(x=>x.interview_status||'Not scheduled'))].sort(),'interview states')}</select></div><div class="actions"><button class="secondary" id="trackerClear">Clear filters</button></div></div><div id="trackerTable"></div></div>`;
  const render=()=>{const candidate=($('#trackerCandidate').value||'').toLowerCase(),company=$('#trackerCompany').value,job=$('#trackerJob').value,min=Number($('#trackerScore').value||0),skills=($('#trackerSkills').value||'').toLowerCase(),stage=$('#trackerStage').value,interview=$('#trackerInterview').value;const list=rows.filter(x=>(!candidate||[x.candidate,x.candidate_code].join(' ').toLowerCase().includes(candidate))&&(!company||x.client===company)&&(!job||x.job===job)&&Number(x.match_score||0)>=min&&(!skills||[...(x.matched_skills||[]),...(x.unmatched_skills||[])].join(' ').toLowerCase().includes(skills))&&(!stage||x.stage===stage)&&(!interview||(x.interview_status||'Not scheduled')===interview));$('#trackerTable').innerHTML=`<div class="toolbar"><span class="muted">${list.length} candidate / requirement records</span></div><div class="sticky-table-wrap"><table class="compact-table"><thead><tr><th>Candidate</th><th>Company</th><th>Requirement</th><th>Match</th><th>Matched / Missing Skills</th><th>Submission Stage</th><th>Interview</th><th>Actions</th></tr></thead><tbody>${list.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span><br><span class="muted">${esc(x.candidate_code)}</span></td><td>${esc(x.client||'-')}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job_code)} — ${esc(x.job)}</span></td><td><b>${Number(x.match_score||0).toFixed(0)}%</b>${x.potential?'<br><span class="muted">Potential</span>':''}</td><td>${esc((x.matched_skills||[]).join(', ')||'No matched skills')}<br><span class="muted">Missing: ${esc((x.unmatched_skills||[]).join(', ')||'None')}</span></td><td>${esc(x.stage)}</td><td>${x.interview_at?`${esc(x.interview_status)}<br><span class="muted">${esc(x.interview_at)}</span>`:'Not scheduled'}</td><td><button class="secondary small" onclick="openJob(${x.job_id})">Requirement</button> <button class="primary small" onclick="trackerScheduleInterview(${x.job_id},${x.candidate_id},${x.job_candidate_id||'null'})">${x.job_candidate_id?'Schedule Interview':'Add & Schedule'}</button>${x.interview_id?` <button class="secondary small" onclick="openInterview(${x.interview_id})">Interview</button>`:''}</td></tr>`).join('')||'<tr><td colspan="8">No records match these filters.</td></tr>'}</tbody></table></div>`;};
  ['trackerCandidate','trackerCompany','trackerJob','trackerScore','trackerSkills','trackerStage','trackerInterview'].forEach(id=>{const el=$('#'+id);el.oninput=render;el.onchange=render;});
  $('#trackerClear').onclick=()=>{['trackerCandidate','trackerCompany','trackerJob','trackerScore','trackerSkills','trackerStage','trackerInterview'].forEach(id=>$('#'+id).value='');render();};render();
}
const v125OriginalViewCandidate=viewCandidate;
viewCandidate=async function(id){
  await v125OriginalViewCandidate(id);
  const child=Object.values(window.recruitiqWindows||{}).filter(x=>x&&!x.closed).at(-1);
  if(!child)return;
  const profile=await api('/api/candidates/'+id);
  const jobs=profile.eligible_jobs||[];
  const target=child.document.querySelector('#candidate360Box');
  if(!target||child.document.querySelector('#eligibleJobsBox'))return;
  child.trackerScheduleInterview=window.trackerScheduleInterview;
  target.insertAdjacentHTML('beforebegin',`<div class="card" id="eligibleJobsBox"><div class="toolbar"><div><h3>Eligible Jobs & Status</h3><div class="muted">Potential and submitted requirements for this candidate.</div></div></div><div class="sticky-table-wrap"><table><thead><tr><th>Company</th><th>Requirement</th><th>Match</th><th>Matched / Missing Skills</th><th>Status</th><th></th></tr></thead><tbody>${jobs.map(x=>`<tr><td>${esc(x.client||'-')}</td><td><span class="link" onclick="openJob(${x.job_id})">${esc(x.job_code)} — ${esc(x.job)}</span></td><td><b>${Number(x.match_score||0).toFixed(0)}%</b></td><td>${esc((x.matched_skills||[]).join(', ')||'No matched skills')}<br><span class="muted">Missing: ${esc((x.unmatched_skills||[]).join(', ')||'None')}</span></td><td>${esc(x.stage)}</td><td><button class="primary small" onclick="trackerScheduleInterview(${x.job_id},${id},${x.job_candidate_id||'null'})">${x.job_candidate_id?'Schedule':'Add & Schedule'}</button></td></tr>`).join('')||'<tr><td colspan="6">No potential jobs found.</td></tr>'}</tbody></table></div></div>`);
};


// v12.6 Settings message templates and dashboard interview queue.
const v126MessageTemplates=true;
async function openMessageTemplateManager(){
  const w=rememberWindow(makeWindow('Message Templates','MessageTemplates'));if(!w)return;
  async function render(){
    const rows=await api('/api/message-templates');
    w.body.innerHTML=`<div class="toolbar"><div><h2>Email & Telegram Templates</h2><div class="muted">Use placeholders such as {{candidate_name}}, {{job_title}}, {{company_name}}, {{interview_date}}.</div></div><button class="primary" id="newMessageTemplate">+ Template</button></div><div class="sticky-table-wrap"><table><thead><tr><th>Channel</th><th>Name</th><th>Subject</th><th>Active</th><th></th></tr></thead><tbody>${rows.map(x=>`<tr><td>${esc(x.channel)}</td><td>${esc(x.name)}</td><td>${esc(x.subject||'-')}</td><td>${x.active?'Yes':'No'}</td><td><button class="secondary small" data-edit="${x.id}">Edit</button><button class="danger small" data-delete="${x.id}">Delete</button></td></tr>`).join('')||'<tr><td colspan="5">No templates yet.</td></tr>'}</tbody></table></div>`;
    w.body.querySelector('#newMessageTemplate').onclick=()=>editMessageTemplate(w,null,render);
    w.body.querySelectorAll('[data-edit]').forEach(b=>b.onclick=()=>editMessageTemplate(w,Number(b.dataset.edit),render));
    w.body.querySelectorAll('[data-delete]').forEach(b=>b.onclick=async()=>{if(!w.win.confirm('Delete this template?'))return;await api('/api/message-templates/'+b.dataset.delete,{method:'DELETE'});render();});
  }render();
}
async function editMessageTemplate(parent,id,onSaved){
  const rows=await api('/api/message-templates');const old=id?rows.find(x=>x.id===id):{channel:'email',name:'',subject:'',body:'',active:true};
  const w=rememberWindow(makeWindow(id?'Edit Message Template':'New Message Template','MessageTemplate'));if(!w)return;
  w.body.innerHTML=`<form id="messageTemplateForm" class="formgrid"><div class="field"><label>Channel</label><select name="channel"><option value="email" ${old.channel==='email'?'selected':''}>Email</option><option value="telegram" ${old.channel==='telegram'?'selected':''}>Telegram</option></select></div>${inp('name','Template Name',old.name,'text',true)}${inp('subject','Email Subject (optional for Telegram)',old.subject||'')}<div class="field full"><label>Message</label><textarea name="body" required>${esc(old.body||'')}</textarea></div><div class="field full"><label><input type="checkbox" name="active" ${old.active?'checked':''}> Active</label></div><div class="actions full"><button class="primary">Save Template</button></div></form>`;
  w.body.querySelector('#messageTemplateForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);const data={channel:f.get('channel'),name:f.get('name'),subject:f.get('subject'),body:f.get('body'),active:f.get('active')==='on'};await api(id?'/api/message-templates/'+id:'/api/message-templates',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});w.win.close();onSaved();};
}
const v126BaseSettings=settings;
settings=async function(){await v126BaseSettings();$('#content').insertAdjacentHTML('beforeend',`<div class="card"><div class="toolbar"><div><h3>Message Templates</h3><div class="muted">Create and edit reusable Email and Telegram messages.</div></div><button class="primary" onclick="openMessageTemplateManager()">Manage Templates</button></div></div>`);};
async function openEligibleUnscheduled(){
  const rows=await api('/api/dashboard/eligible-unscheduled');
  const w=rememberWindow(makeWindow('Eligible Candidates — Interview Not Scheduled','EligibleUnscheduled'));if(!w)return;
  w.body.innerHTML=`<h2>Eligible Candidates — Interview Not Scheduled</h2><div class="muted">Potential or submitted candidate/job pairs with no interview booked yet.</div><div class="sticky-table-wrap"><table><thead><tr><th>Candidate</th><th>Company</th><th>Requirement</th><th>Match</th><th>Status</th><th></th></tr></thead><tbody>${rows.map(x=>`<tr><td><span class="link" onclick="viewCandidate(${x.candidate_id})">${esc(x.candidate)}</span></td><td>${esc(x.client||'-')}</td><td>${esc(x.job)}</td><td>${Number(x.match_score||0).toFixed(0)}%</td><td>${esc(x.stage)}</td><td><button class="primary small" onclick="trackerScheduleInterview(${x.job_id},${x.candidate_id},${x.job_candidate_id||'null'})">${x.job_candidate_id?'Schedule':'Add & Schedule'}</button></td></tr>`).join('')||'<tr><td colspan="6">No candidates are waiting for interview scheduling.</td></tr>'}</tbody></table></div>`;
  w.trackerScheduleInterview=window.trackerScheduleInterview;
}
const v126BaseDashboard=dashboard;
dashboard=async function(){await v126BaseDashboard();try{const rows=await api('/api/dashboard/eligible-unscheduled');const metrics=$('#content').querySelector('.kpi-grid');if(metrics)metrics.insertAdjacentHTML('beforeend',`<div class="card clickable" onclick="openEligibleUnscheduled()"><span>Eligible — Interview Not Scheduled</span><b class="danger-text">${rows.length}</b></div>`);}catch(_){ }};


// v12.7 Dashboard card opens the filtered tracker instead of a separate popup.
async function openEligibleUnscheduled(){showPage('tracker');setTimeout(()=>{const interview=$('#trackerInterview'),score=$('#trackerScore');if(interview)interview.value='Not scheduled';if(score)score.value='1';interview?.dispatchEvent(new Event('change'));},120);}


// v12.8 Candidate handler / recruiter assignment.
const v128CandidateHandler=true;
const v128BaseOpenCandidate=openCandidate;
openCandidate=async function(id=null){
  await v128BaseOpenCandidate(id);
  const child=Object.values(window.recruitiqWindows||{}).filter(x=>x&&!x.closed).at(-1);
  const input=child?.document.querySelector('[name="recruiter"]');
  if(!input)return;
  try{
    const users=await api('/api/users');
    const select=child.document.createElement('select');select.name='recruiter';
    const current=input.value||'';
    select.innerHTML='<option value="">Unassigned</option>'+users.filter(u=>u.active).map(u=>'<option value="'+esc(u.full_name||u.username)+'" '+((u.full_name||u.username)===current?'selected':'')+'>'+esc((u.full_name||u.username)+' ('+u.username+')')+'</option>').join('');
    input.replaceWith(select);
    const label=select.closest('.field')?.querySelector('label');if(label)label.textContent='Handler / Recruiter';
  }catch(_){
    const label=input.closest('.field')?.querySelector('label');if(label)label.textContent='Handler / Recruiter';
  }
};
const v128BaseViewCandidate=viewCandidate;
viewCandidate=async function(id){
  await v128BaseViewCandidate(id);
  const child=Object.values(window.recruitiqWindows||{}).filter(x=>x&&!x.closed).at(-1);
  if(!child||child.document.querySelector('#candidateHandlerBox'))return;
  const profile=await api('/api/candidates/'+id);
  const head=child.document.querySelector('.profile-head');
  if(head)head.insertAdjacentHTML('afterend','<div class="card" id="candidateHandlerBox"><b>Handler / Recruiter:</b> '+esc(profile.recruiter||'Unassigned')+'</div>');
};


// v12.9 Resume extraction with human review before a candidate is saved.
const v129ResumeImport=true;
async function openResumeImport(){
  const w=rememberWindow(makeWindow('Import CV / Resume','ResumeImport'));if(!w)return;
  let selectedFile=null;
  w.body.innerHTML=`<div class="card"><h3>Import CV / Resume</h3><div class="muted">Upload a PDF or DOCX. Review and correct all fields before creating the candidate. The original file will be attached as a Resume document.</div></div><form id="resumeUploadForm" class="formgrid"><div class="field full"><label>PDF or DOCX Resume</label><input name="file" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" required></div><div class="actions full"><button class="primary">Extract Details</button></div><div id="resumeExtractResult" class="muted"></div></form><div id="resumeReview"></div>`;
  const resumeProgress=(node,label,percent)=>{node.innerHTML=`<div class="muted">${esc(label)}</div><div style="height:8px;background:#e5e7eb;border-radius:99px;overflow:hidden;margin-top:7px"><div style="height:100%;width:${Math.max(0,Math.min(100,percent))}%;background:#2563eb;transition:width .25s ease"></div></div><div class="muted" style="margin-top:4px">${Math.round(percent)}%</div>`;};
  w.body.querySelector('#resumeUploadForm').onsubmit=async e=>{e.preventDefault();const file=e.target.file.files[0];if(!file)return;selectedFile=file;const fd=new FormData();fd.append('file',file);resumeProgress(w.body.querySelector('#resumeExtractResult'),'Reading and extracting resume details…',25);try{const result=await api('/api/candidates/resume-preview',{method:'POST',body:fd});const x=result.suggested||{};const academics=result.suggested?.education||[];const educationInputs=academics.map((edu,index)=>`<div class="field"><label>Qualification ${index+1}</label><input name="education_degree_${index}" value="${esc(edu.degree||'')}"></div><div class="field"><label>Specialization ${index+1}</label><input name="education_specialization_${index}" value="${esc(edu.specialization||'')}"></div><div class="field"><label>Institution ${index+1}</label><input name="education_institution_${index}" value="${esc(edu.institution||'')}"></div><div class="field"><label>Year ${index+1}</label><input name="education_year_${index}" value="${esc(edu.year||'')}"></div>`).join('');resumeProgress(w.body.querySelector('#resumeExtractResult'),'Details extracted. Please review every field before saving.',100);w.body.querySelector('#resumeReview').innerHTML=`<div class="card"><h3>Review Candidate Details</h3><form id="resumeCandidateForm" class="formgrid">${inp('first_name','First Name',x.first_name||'','text',true)}${inp('last_name','Last Name',x.last_name||'')}${inp('email','Email',x.email||'','email')}${inp('phone','Phone',x.phone||'')}${inp('total_experience','Total Experience (years)',x.total_experience??'','number')}${inp('city','City',x.city||'')}${inp('current_company','Current Company',x.current_company||'')}${inp('designation','Designation',x.designation||'')}${inp('notice_period','Notice Period (days)','','number')}${inp('skills','Extracted Skills',(x.skills||[]).join(', '))}${educationInputs?`<div class="field full"><h4>Academic Qualifications</h4><div class="muted">Review or correct these before saving.</div></div>${educationInputs}`:'<div class="field full muted">No academic qualification could be identified automatically. You can add it after saving.</div>'}<div class="field"><label>Availability</label><select name="availability"><option>Available</option><option>Immediate</option><option>Notice Period</option></select></div><div class="field"><label>Status</label><select name="status"><option>Active</option><option>Screening</option></select></div><div class="field full"><label>Resume Text Preview</label><textarea readonly>${esc(result.text_preview||'')}</textarea></div><div class="actions full"><button class="primary">Create Candidate & Attach Resume</button></div><div id="resumeSaveResult" class="muted"></div></form></div>`;w.body.querySelector('#resumeCandidateForm').onsubmit=async ev=>{ev.preventDefault();const f=new FormData(ev.target);const data={first_name:f.get('first_name'),last_name:f.get('last_name'),email:f.get('email'),phone:f.get('phone'),total_experience:f.get('total_experience')?Number(f.get('total_experience')):null,city:f.get('city'),current_company:f.get('current_company'),designation:f.get('designation'),notice_period:f.get('notice_period')?Number(f.get('notice_period')):null,availability:f.get('availability'),status:f.get('status'),source:'Resume Import',tags:f.get('skills'),remarks:'Created from reviewed resume import'};const saveStatus=w.body.querySelector('#resumeSaveResult');resumeProgress(saveStatus,'Creating candidate record…',15);try{const candidate=await api('/api/candidates',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const skills=(f.get('skills')||'').split(',').map(x=>x.trim()).filter(Boolean);const uniqueSkills=[...new Set(skills.map(x=>x.toLowerCase()))];for(let skillIndex=0;skillIndex<uniqueSkills.length;skillIndex++){const skill=uniqueSkills[skillIndex],original=skills.find(x=>x.toLowerCase()===skill);resumeProgress(saveStatus,'Saving skills for matching…',35+(uniqueSkills.length?skillIndex/uniqueSkills.length*25:25));await api('/api/candidates/'+candidate.id+'/skills',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({skill:original,years:data.total_experience,skill_type:'Primary'})});}for(let index=0;index<academics.length;index++){const education={degree:f.get('education_degree_'+index)||'',specialization:f.get('education_specialization_'+index)||'',institution:f.get('education_institution_'+index)||'',year:f.get('education_year_'+index)||''};if(education.degree.trim()){resumeProgress(saveStatus,'Saving academic qualifications…',60+(academics.length?index/academics.length*20:20));await api('/api/candidates/'+candidate.id+'/education',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(education)});}}resumeProgress(saveStatus,'Attaching the original resume…',85);const upload=new FormData();upload.append('file',selectedFile);upload.append('category','Resume');await api('/api/candidates/'+candidate.id+'/documents',{method:'POST',body:upload});resumeProgress(saveStatus,'Candidate created, skills saved for matching, qualifications saved, and original resume attached.',100);setTimeout(()=>{w.win.close();candidates();viewCandidate(candidate.id)},500);}catch(err){w.body.querySelector('#resumeSaveResult').innerHTML='<span class="danger-text">'+esc(err.message||err)+'</span>';}};}catch(err){w.body.querySelector('#resumeExtractResult').innerHTML='<span class="danger-text">'+esc(err.message||err)+'</span>';}};
}
const v129BaseCandidates=candidates;
candidates=async function(){await v129BaseCandidates();const toolbar=$('#content')?.querySelector('.toolbar');if(toolbar&&!toolbar.querySelector('#importResumeBtn')){const button=document.createElement('button');button.className='secondary';button.id='importResumeBtn';button.textContent='Import CV / Resume';button.onclick=openResumeImport;(toolbar.querySelector('.actions')||toolbar).append(button);}}


// v13.0 Bind profile actions directly in child windows; do not rely on inline popup globals.
const v130BaseViewCandidate=viewCandidate;
viewCandidate=async function(id){
  await v130BaseViewCandidate(id);
  const child=Object.values(window.recruitiqWindows||{}).filter(x=>x&&!x.closed).at(-1);
  if(!child)return;
  const bind=(pattern,handler)=>{
    child.document.querySelectorAll('button[onclick]').forEach(button=>{
      const source=button.getAttribute('onclick')||'';
      const match=source.match(pattern);
      if(!match)return;
      button.removeAttribute('onclick');
      button.onclick=()=>handler(Number(match[1]));
    });
  };
  bind(/openCandidateSkill\((\d+),/,skillId=>openCandidateSkill(skillId,id));
  bind(/deleteCandidateSkill\((\d+),/,skillId=>deleteCandidateSkill(skillId,id));
  bind(/openCandidateEducation\((\d+),/,educationId=>openCandidateEducation(educationId,id));
  bind(/deleteCandidateEducation\((\d+),/,educationId=>deleteCandidateEducation(educationId,id));
};


// v13.1 Bulk candidate deletion with administrator password re-authentication.
async function openBulkCandidateDelete(){
  const selected=[...document.querySelectorAll('.candidate-check:checked')].map(x=>Number(x.value)).filter(Boolean);
  if(!selected.length){alert('Select one or more candidates from the Candidates table first.');return;}
  const rows=await api('/api/candidates');
  const targets=rows.filter(x=>selected.includes(x.id));
  const w=rememberWindow(makeWindow('Delete Selected Candidates','BulkCandidateDelete'));if(!w)return;
  const table=targets.map(x=>'<tr><td>'+esc(x.name)+'</td><td>'+esc(x.email||'-')+'</td><td>'+esc(x.candidate_code)+'</td></tr>').join('');
  w.body.innerHTML='<div class="card"><h3>Delete '+targets.length+' Candidate'+(targets.length===1?'':'s')+'</h3><div class="danger-text">This permanently removes each selected candidate and linked recruitment records/documents.</div><div class="table-wrap"><table><thead><tr><th>Candidate</th><th>Email</th><th>Code</th></tr></thead><tbody>'+table+'</tbody></table></div><form id="bulkCandidateDeleteForm" class="formgrid" style="margin-top:14px"><div class="field"><label>Administrator current password</label><input name="current_password" type="password" required></div><div class="actions full"><button class="danger">Authenticate & Delete Selected Candidates</button></div><div id="bulkDeleteResult" class="field full"></div></form></div>';
  w.body.querySelector('#bulkCandidateDeleteForm').onsubmit=async event=>{
    event.preventDefault();
    if(!w.win.confirm('Permanently delete the selected candidates? This cannot be undone.'))return;
    const result=w.body.querySelector('#bulkDeleteResult');
    result.textContent='Verifying password and deleting selected candidates…';
    try{
      const form=new FormData(event.target);
      const response=await api('/api/candidates/bulk-delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({candidate_ids:selected,current_password:form.get('current_password')})});
      result.innerHTML='<span class="change-pill">'+response.count+' candidate(s) deleted.</span>';
      setTimeout(()=>{w.win.close();candidates();},500);
    }catch(error){result.innerHTML='<span class="danger-text">'+esc(error.message||error)+'</span>';}
  };
}
const v131BaseCandidates=candidates;
candidates=async function(){
  await v131BaseCandidates();
  const actions=document.querySelector('#candidateResults')?.parentElement?.querySelector('.toolbar')||document.querySelector('#content .toolbar');
  if(actions&&!actions.querySelector('#bulkDeleteCandidatesBtn')){
    const button=document.createElement('button');button.className='danger';button.id='bulkDeleteCandidatesBtn';button.textContent='Delete Selected';button.onclick=openBulkCandidateDelete;actions.append(button);
  }
};


// v13.2 Ensure sidebar navigation binds after the page DOM is available.
(function bindRecruitIQNavigation(){
  const bind=()=>{
    document.querySelectorAll('nav button[data-page]').forEach(button=>{
      if(button.dataset.recruitiqNavBound==='1')return;
      button.dataset.recruitiqNavBound='1';
      button.onclick=()=>showPage(button.dataset.page);
    });
  };
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',bind,{once:true});
  else bind();
})();

/* v14: keep saved work visible in the open modal; ownership-based task and follow-up work queues. */
(() => {
  const html = value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[ch]));
  const latestModal = selector => [...document.querySelectorAll('.recruitiq-modal-backdrop')].reverse().find(modal => modal.querySelector(selector));
  const showSaved = (root, message='Saved. The open view has been refreshed.') => {
    const result=root?.querySelector?.('[data-save-result], #taskResult, #rqiInlineResult');
    if(result) result.innerHTML='<span class="change-pill">'+html(message)+'</span>';
  };
  const refreshPage = () => { if (currentPage && typeof window[currentPage] === 'function') setTimeout(() => window[currentPage]().catch?.(console.error), 0); };

  const baseViewCandidate = window.viewCandidate;
  if (baseViewCandidate) window.viewCandidate = async function(candidateId) {
    const before = new Set(Object.keys(window.recruitiqWindows || {}));
    const result = await baseViewCandidate.call(this, candidateId);
    Object.entries(window.recruitiqWindows || {}).forEach(([id, win]) => {
      if (before.has(id) || !win || win.closed) return;
      const modal=document.querySelector('.recruitiq-modal-backdrop[data-window-id="'+id+'"]');
      if (modal?.querySelector('.child-header-title')?.textContent === 'Candidate Profile') modal.dataset.candidateId=String(candidateId);
    });
    return result;
  };

  async function refreshCandidateSections(candidateId) {
    const modal=[...document.querySelectorAll('.recruitiq-modal-backdrop')].find(x => x.dataset.candidateId===String(candidateId));
    if (!modal) return;
    const [skills, education] = await Promise.all([api('/api/candidates/'+candidateId+'/skills'), api('/api/candidates/'+candidateId+'/education')]);
    const skillsBox=modal.querySelector('#skillsBox');
    if (skillsBox) skillsBox.innerHTML='<div class="table-wrap"><table><thead><tr><th>Skill</th><th>Years</th><th>Type</th><th>Actions</th></tr></thead><tbody>'+((skills||[]).map(row => '<tr><td><b>'+html(row.skill)+'</b></td><td>'+html(row.years ?? '')+'</td><td>'+html(row.skill_type || 'Primary')+'</td><td><button class="secondary small" onclick="openCandidateSkill('+row.id+','+candidateId+')">Edit</button> <button class="danger small" onclick="deleteCandidateSkill('+row.id+','+candidateId+')">Delete</button></td></tr>').join('') || '<tr><td colspan="4">No skills added.</td></tr>')+'</tbody></table></div>';
    const educationBox=modal.querySelector('#educationBox');
    if (educationBox) educationBox.innerHTML='<div class="table-wrap"><table><thead><tr><th>Type</th><th>Qualification</th><th>Specialization</th><th>Institution</th><th>Year</th><th>Actions</th></tr></thead><tbody>'+((education||[]).map(row => '<tr><td>'+html(row.qualification_type || 'Academic')+'</td><td>'+html(row.degree)+'</td><td>'+html(row.specialization || '')+'</td><td>'+html(row.institution || '')+'</td><td>'+html(row.year || '')+'</td><td><button class="secondary small" onclick="openCandidateEducation('+row.id+','+candidateId+')">Edit</button> <button class="danger small" onclick="deleteCandidateEducation('+row.id+','+candidateId+')">Delete</button></td></tr>').join('') || '<tr><td colspan="6">No qualifications, certifications or courses added.</td></tr>')+'</tbody></table></div>';
    showSaved(modal, 'Profile sections refreshed with the saved changes.');
  }

  const baseOpenSkill = window.openCandidateSkill;
  if (baseOpenSkill) window.openCandidateSkill = async function(skillId, candidateId) {
    await baseOpenSkill.call(this, skillId, candidateId);
    const modal=latestModal('#skillForm'); const form=modal?.querySelector('#skillForm'); if (!form) return;
    form.insertAdjacentHTML('beforeend','<div class="full" data-save-result></div>');
    form.onsubmit=async event => { event.preventDefault(); const data=Object.fromEntries(new FormData(form)); data.years=data.years?Number(data.years):null; try {
      await api(skillId?'/api/candidate-skills/'+skillId:'/api/candidates/'+candidateId+'/skills',{method:skillId?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
      await refreshCandidateSections(candidateId); showSaved(form); setTimeout(()=>window.recruitiqWindows?.[modal.dataset.windowId]?.close(),350);
    } catch(error) { showSaved(form, error.message || 'Could not save skill.'); } };
  };
  const baseOpenEducation = window.openCandidateEducation;
  if (baseOpenEducation) window.openCandidateEducation = async function(educationId, candidateId) {
    await baseOpenEducation.call(this, educationId, candidateId);
    const modal=latestModal('#eduForm'); const form=modal?.querySelector('#eduForm'); if (!form) return;
    form.insertAdjacentHTML('beforeend','<div class="full" data-save-result></div>');
    form.onsubmit=async event => { event.preventDefault(); try {
      await api(educationId?'/api/candidate-education/'+educationId:'/api/candidates/'+candidateId+'/education',{method:educationId?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(form)))});
      await refreshCandidateSections(candidateId); showSaved(form); setTimeout(()=>window.recruitiqWindows?.[modal.dataset.windowId]?.close(),350);
    } catch(error) { showSaved(form, error.message || 'Could not save qualification.'); } };
  };
  const baseDeleteSkill=window.deleteCandidateSkill;
  if (baseDeleteSkill) window.deleteCandidateSkill=async function(id,candidateId){ if(!confirm('Delete this skill?')) return; await api('/api/candidate-skills/'+id,{method:'DELETE'}); await refreshCandidateSections(candidateId); };
  const baseDeleteEducation=window.deleteCandidateEducation;
  if (baseDeleteEducation) window.deleteCandidateEducation=async function(id,candidateId){ if(!confirm('Delete this qualification?')) return; await api('/api/candidate-education/'+id,{method:'DELETE'}); await refreshCandidateSections(candidateId); };

  function taskRows(rows) {
    return '<div class="sticky-table-wrap"><table class="compact-table"><thead><tr><th>Due</th><th>Task</th><th>Priority</th><th>Status</th><th>Created by</th><th>Assigned to</th><th>Actions</th></tr></thead><tbody>'+((rows||[]).map(row => '<tr><td>'+html(row.due_at || '')+'</td><td><b>'+html(row.title)+'</b><br><span class="muted">'+html(row.description || '')+'</span></td><td>'+html(row.priority)+'</td><td><span class="badge">'+html(row.status)+'</span></td><td>'+html(row.created_by || 'Legacy task')+'</td><td>'+html(row.assigned_to || 'Unassigned')+'</td><td><button class="secondary small" onclick="openTask('+row.id+')">Edit</button></td></tr>').join('') || '<tr><td colspan="7">No tasks assigned to or created by you.</td></tr>')+'</tbody></table></div>';
  }
  window.tasks=async function() {
    const rows=await api('/api/tasks');
    $('#content').innerHTML='<div class="card"><div class="toolbar"><div><h3>My Tasks</h3><div class="muted">Only tasks you created or that are assigned to you are shown. Managers can review the wider queue.</div></div><button class="primary" onclick="openTask()">+ Task</button></div><div id="taskTable">'+taskRows(rows)+'</div></div>';
  };
  const baseOpenTask=window.openTask;
  if (baseOpenTask) window.openTask=async function(id=null) {
    await baseOpenTask.call(this,id);
    const modal=latestModal('#taskForm'), form=modal?.querySelector('#taskForm'); if(!form) return;
    let savedId=id; const result=form.querySelector('#taskResult');
    form.onsubmit=async event => { event.preventDefault(); const data=Object.fromEntries(new FormData(form)); data.assigned_user_id=data.assigned_user_id?Number(data.assigned_user_id):me?.id||null; data.entity_id=data.entity_id?Number(data.entity_id):null; try {
      const response=await api(savedId?'/api/tasks/'+savedId:'/api/tasks',{method:savedId?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}); savedId=savedId||response.id;
      if(result) result.innerHTML='<span class="change-pill">Task saved. This window remains open; the My Tasks table has refreshed.</span>'; refreshPage();
    } catch(error) { if(result) result.innerHTML='<span class="danger-text">'+html(error.message || error)+'</span>'; } };
  };

  const assigneeOptions = users => '<option value="">Assign to me</option>'+(users||[]).map(user => '<option value="'+user.id+'">'+html(user.full_name || user.username)+'</option>').join('');
  window.openFollowup=async function(id=null) {
    const [users, candidates, followups]=await Promise.all([api('/api/users/assignable'),api('/api/candidates'),api('/api/followups?status=all')]);
    const row=id?(followups||[]).find(item=>item.id===id):null;
    const w=rememberWindow(makeWindow(row?'Edit Follow-up':'New Follow-up','Follow-up')); if(!w) return;
    w.body.innerHTML='<div class="card"><h3>'+html(row?'Edit Follow-up':'New Follow-up')+'</h3><div class="muted">Tag a user to make the reminder appear in that person\'s follow-up queue. The creator also keeps visibility.</div></div><form id="followupForm" class="formgrid"><div class="field"><label>Candidate</label><select name="candidate_id" '+(row?'disabled':'')+'>'+candidates.map(candidate => '<option value="'+candidate.id+'" '+(String(row?.candidate_id)===String(candidate.id)?'selected':'')+'>'+html(candidate.name)+' — '+html(candidate.candidate_code)+'</option>').join('')+'</select></div><div class="field"><label>Activity type</label><select name="activity_type">'+['Call','Email','WhatsApp','Telegram','Client feedback','Other'].map(value => '<option '+((row?.activity_type||'Call')===value?'selected':'')+'>'+value+'</option>').join('')+'</select></div><div class="field"><label>Next action</label><input name="next_action" required value="'+html(row?.next_action||'')+'"></div><div class="field"><label>Due date</label><input name="next_action_date" type="date" value="'+html(row?.date||'')+'"></div><div class="field"><label>Tag / assign user</label><select name="assigned_user_id">'+assigneeOptions(users).replace('value="'+html(row?.assigned_user_id||'')+'"','value="'+html(row?.assigned_user_id||'')+'" selected')+'</select></div><div class="field"><label>Status</label><select name="status">'+['Pending','Completed','Cancelled'].map(value => '<option '+((row?.status||'Pending')===value?'selected':'')+'>'+value+'</option>').join('')+'</select></div><div class="field full"><label>Notes</label><textarea name="notes">'+html(row?.notes||'')+'</textarea></div><div class="actions full"><button class="primary">Save Follow-up</button></div><div class="full" data-save-result></div></form>';
    const form=w.body.querySelector('#followupForm'); form.onsubmit=async event => { event.preventDefault(); const data=Object.fromEntries(new FormData(form)); data.assigned_user_id=data.assigned_user_id?Number(data.assigned_user_id):null; try {
      if(row) await api('/api/followups/'+row.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
      else await api('/api/candidates/'+data.candidate_id+'/activities',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
      showSaved(w.body,'Follow-up saved. This window remains open and the queue has refreshed.'); refreshPage();
    } catch(error) { showSaved(w.body,error.message || 'Could not save follow-up.'); } };
  };
  window.followups=async function() {
    const rows=await api('/api/followups?status=all');
    $('#content').innerHTML='<div class="card"><div class="toolbar"><div><h3>My Follow-ups</h3><div class="muted">You see follow-ups you created and those where you are tagged. Managers can review the wider queue.</div></div><div class="actions"><select id="followupStatus"><option value="all">All</option><option value="Pending">Pending</option><option value="Completed">Completed</option><option value="Cancelled">Cancelled</option></select><button class="primary" onclick="openFollowup()">+ Follow-up</button></div></div><div id="followupTable"></div></div>';
    const render=()=>{const status=$('#followupStatus').value; const visible=status==='all'?rows:rows.filter(row=>row.status===status); $('#followupTable').innerHTML='<div class="table-wrap"><table><thead><tr><th>Due</th><th>Candidate</th><th>Action</th><th>Status</th><th>Created by</th><th>Tagged user</th><th>Notes</th><th></th></tr></thead><tbody>'+ (visible.map(row=>'<tr><td>'+html(row.date||'')+'</td><td><button class="linkbtn" onclick="viewCandidate('+row.candidate_id+')">'+html(row.candidate||'Candidate')+'</button></td><td>'+html(row.next_action||'')+'</td><td><span class="badge">'+html(row.status)+'</span></td><td>'+html(row.created_by||'Legacy follow-up')+'</td><td>'+html(row.assigned_to||'')+'</td><td>'+html(row.notes||'')+'</td><td><button class="secondary small" onclick="openFollowup('+row.id+')">Edit</button></td></tr>').join('') || '<tr><td colspan="8">No follow-ups in this view.</td></tr>')+'</tbody></table></div>';};
    $('#followupStatus').onchange=render; render();
  };
  pages.followups=['Follow-ups','Personal and assigned candidate actions']; pagePermissions.followups='tasks.view';
})();

/* Keep Joined available wherever an interview status is selected or filtered. */
(() => {
  const addJoined = root => root?.querySelectorAll?.('select[name="status"],#interviewStatus').forEach(select => {
    if (![...select.options].some(option => option.value === 'Joined')) {
      const option = document.createElement('option'); option.value = 'Joined'; option.textContent = 'Joined';
      const rejected = [...select.options].find(option => option.value === 'Rejected');
      select.insertBefore(option, rejected || null);
    }
  });
  const originalInterviewForm = window.openInterview;
  if (originalInterviewForm) window.openInterview = async function (...args) { const result = await originalInterviewForm.apply(this,args); setTimeout(() => addJoined(document), 0); return result; };
  const originalInterviews = window.interviews;
  if (originalInterviews) window.interviews = async function (...args) { const result = await originalInterviews.apply(this,args); addJoined(document); return result; };
})();
// v13.3: keep sidebar navigation working after dynamic UI rendering.
document.addEventListener('click', event => {
  const button = event.target.closest('nav button[data-page]');
  if (!button) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  showPage(button.dataset.page);
}, true);
// v13.4: opening Profile again focuses the existing dialog instead of creating duplicates.
const v134OpenMyProfile=openMyProfile;
openMyProfile=async function(force=false){
  const existing=[...document.querySelectorAll('.recruitiq-modal-backdrop')].find(overlay=>
    overlay.querySelector('.child-header-title')?.textContent==='My Profile');
  if(existing){ existing.querySelector('.recruitiq-modal')?.focus(); return; }
  return v134OpenMyProfile(force);
};


/* v13.6: readable audit history, dedicated follow-ups and same-window profile editing */
(function(){
  const RQI_SKILLS=['Python','Java','JavaScript','TypeScript','SQL','Excel','Power BI','FastAPI','PostgreSQL','Docker','AWS','React','Angular','Node.js','Kubernetes','Communication','Recruitment','Salesforce'];
  const RQI_DEGREES=['High School','Diploma','B.A.','B.Com','B.Sc.','BCA','B.E.','B.Tech','MCA','M.Sc.','MBA','PGDM','Certification','Course','Training'];
  function rqiText(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[c]));}
  function rqiProfile(){return Object.values(window.recruitiqWindows||{}).find(w=>{try{return w&&!w.closed&&/Candidate Profile/i.test(w.document.title)}catch(_){return false}})}
  function rqiForm(w,title,body,onSave){let old=w.document.querySelector('#rqiInlineEditor');if(old)old.remove();const box=w.document.createElement('section');box.id='rqiInlineEditor';box.className='card';box.style.margin='12px 0';box.innerHTML='<h3>'+rqiText(title)+'</h3><form class="formgrid">'+body+'<div class="actions full"><button class="primary">Save</button><button type="button" class="secondary" id="rqiCancelInline">Cancel</button></div><div class="full" id="rqiInlineResult"></div></form>';w.document.querySelector('.child-main')?.prepend(box);box.querySelector('#rqiCancelInline').onclick=()=>box.remove();box.querySelector('form').onsubmit=async e=>{e.preventDefault();const result=box.querySelector('#rqiInlineResult');result.textContent='Saving…';try{await onSave(new FormData(e.target));result.textContent='Saved.';setTimeout(()=>box.remove(),350)}catch(err){result.textContent=err.message||'Could not save';}}}
  async function rqiSkills(w,cid){const rows=await api('/api/candidates/'+cid+'/skills');const box=w.document.querySelector('#skillsBox');if(!box)return;box.innerHTML='<table><thead><tr><th>Skill</th><th>Years</th><th>Type</th><th>Actions</th></tr></thead><tbody>'+((rows||[]).map(x=>'<tr><td>'+rqiText(x.skill)+'</td><td>'+rqiText(x.years??'')+'</td><td>'+rqiText(x.skill_type||'Primary')+'</td><td><button onclick="openCandidateSkill('+x.id+','+cid+')">Edit</button> <button class="danger" onclick="deleteCandidateSkill('+x.id+','+cid+')">Delete</button></td></tr>').join('')||'<tr><td colspan="4">No skills added.</td></tr>')+'</tbody></table>'}
  async function rqiEducation(w,cid){const rows=await api('/api/candidates/'+cid+'/education');const box=w.document.querySelector('#educationBox');if(!box)return;box.innerHTML='<table><thead><tr><th>Type</th><th>Degree / Qualification</th><th>Specialization</th><th>Institution</th><th>Year</th><th>Actions</th></tr></thead><tbody>'+((rows||[]).map(x=>'<tr><td>'+rqiText(x.qualification_type||'Academic')+'</td><td>'+rqiText(x.degree)+'</td><td>'+rqiText(x.specialization||'')+'</td><td>'+rqiText(x.institution||'')+'</td><td>'+rqiText(x.year||'')+'</td><td><button onclick="openCandidateEducation('+x.id+','+cid+')">Edit</button> <button class="danger" onclick="deleteCandidateEducation('+x.id+','+cid+')">Delete</button></td></tr>').join('')||'<tr><td colspan="6">No qualifications, certifications or courses added.</td></tr>')+'</tbody></table>'}
  async function rqiEnhanceProfile(cid){const w=rqiProfile();if(!w)return;w.openCandidateSkill=async(id,candidateId)=>{let item={};if(id){item=(await api('/api/candidates/'+candidateId+'/skills')).find(x=>x.id===id)||{}}rqiForm(w,(id?'Edit':'Add')+' Skill','<label class="field">Skill<input name="skill" list="rqiSkills" value="'+rqiText(item.skill||'')+'" required></label><datalist id="rqiSkills">'+RQI_SKILLS.map(x=>'<option value="'+x+'">').join('')+'</datalist><label class="field">Years<input name="years" type="number" min="0" step="0.5" value="'+rqiText(item.years??'')+'"></label><label class="field">Type<select name="skill_type"><option '+((item.skill_type||'Primary')==='Primary'?'selected':'')+'>Primary</option><option '+(item.skill_type==='Secondary'?'selected':'')+'>Secondary</option></select></label>',async f=>{const body={skill:f.get('skill').trim(),years:f.get('years')?Number(f.get('years')):null,skill_type:f.get('skill_type')};await api(id?'/api/candidate-skills/'+id:'/api/candidates/'+candidateId+'/skills',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});await rqiSkills(w,candidateId);});};
    w.deleteCandidateSkill=async(id,candidateId)=>{if(!w.confirm('Delete this skill?'))return;await api('/api/candidate-skills/'+id,{method:'DELETE'});await rqiSkills(w,candidateId);};
    w.openCandidateEducation=async(id,candidateId)=>{let item={};if(id){item=(await api('/api/candidates/'+candidateId+'/education')).find(x=>x.id===id)||{}}rqiForm(w,(id?'Edit':'Add')+' Qualification','<label class="field">Type<select name="qualification_type">'+['Academic','Certification','Course','License','Training'].map(x=>'<option '+((item.qualification_type||'Academic')===x?'selected':'')+'>'+x+'</option>').join('')+'</select></label><label class="field">Degree / course<input name="degree" list="rqiDegrees" value="'+rqiText(item.degree||'')+'" required></label><datalist id="rqiDegrees">'+RQI_DEGREES.map(x=>'<option value="'+x+'">').join('')+'</datalist><label class="field">Specialization<input name="specialization" value="'+rqiText(item.specialization||'')+'"></label><label class="field">Institution<input name="institution" value="'+rqiText(item.institution||'')+'"></label><label class="field">Year<input name="year" value="'+rqiText(item.year||'')+'"></label>',async f=>{const body=Object.fromEntries(f.entries());await api(id?'/api/candidate-education/'+id:'/api/candidates/'+candidateId+'/education',{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});await rqiEducation(w,candidateId);});};
    w.deleteCandidateEducation=async(id,candidateId)=>{if(!w.confirm('Delete this qualification?'))return;await api('/api/candidate-education/'+id,{method:'DELETE'});await rqiEducation(w,candidateId);};
    await rqiSkills(w,cid);await rqiEducation(w,cid);
  }
  const originalView=window.viewCandidate;
  if(originalView)window.viewCandidate=async function(id){const result=await originalView(id);setTimeout(()=>rqiEnhanceProfile(id).catch(console.error),250);return result};
  /* ================================================================
     RecruitIQ Unified Enterprise UI Engine (v14 Pro)
     ================================================================ */

  function cleanJsonDisplays(root = document) {
    root.querySelectorAll('.audit-changes, pre, code').forEach(node => {
      if (node.dataset.jsonCleaned) return;
      const text = node.textContent.trim();
      if ((text.startsWith('{') && text.endsWith('}')) || (text.startsWith('[') && text.endsWith(']'))) {
        try {
          const parsed = JSON.parse(text);
          node.dataset.jsonCleaned = '1';
          node.innerHTML = renderReadableJson(parsed);
          node.classList.remove('code-box');
        } catch (_) {}
      }
    });

    root.querySelectorAll('td').forEach(cell => {
      if (cell.dataset.jsonCleaned || cell.children.length > 1) return;
      const text = cell.textContent.trim();
      if ((text.startsWith('{') && text.endsWith('}')) || (text.startsWith('[') && text.endsWith(']'))) {
        try {
          const parsed = JSON.parse(text);
          cell.dataset.jsonCleaned = '1';
          cell.innerHTML = renderReadableJson(parsed);
        } catch (_) {}
      }
    });
  }

  class EnterpriseTableController {
    constructor(table) {
      this.table = table;
      this.table.dataset.enterpriseEnhanced = 'true';
      this.tableWrap = table.closest('.table-wrap') || table.parentElement;
      this.pageSize = 15;
      this.currentPage = 1;
      this.sortCol = -1;
      this.sortAsc = true;
      this.searchTerm = '';
      this.categoryCol = -1;
      this.categoryVal = '';

      const tbody = table.tBodies[0];
      if (!tbody) return;
      this.allRows = Array.from(tbody.rows);
      if (!this.allRows.length || (this.allRows.length === 1 && this.allRows[0].cells.length <= 1)) {
        return;
      }

      this.initUI();
      this.detectCategoryColumn();
      this.initSorting();
      this.applyFiltersAndRender();
    }

    detectCategoryColumn() {
      const headers = Array.from(this.table.querySelectorAll('thead th'));
      const keywords = ['status', 'stage', 'type', 'priority', 'availability', 'employment', 'round', 'action', 'category', 'role', 'recruiter'];
      let bestCol = -1;
      for (let i = 0; i < headers.length; i++) {
        const text = headers[i].innerText.toLowerCase();
        if (keywords.some(kw => text.includes(kw))) {
          bestCol = i;
          break;
        }
      }
      this.categoryCol = bestCol;

      if (this.categoryCol !== -1 && this.filterSelect) {
        const colName = headers[this.categoryCol].innerText.replace(/[▲▼↕]/g, '').trim();
        const counts = new Map();
        this.allRows.forEach(row => {
          const cell = row.cells[this.categoryCol];
          const val = cell ? cell.innerText.trim() : '';
          if (val && val !== '—' && val !== '-') {
            counts.set(val, (counts.get(val) || 0) + 1);
          }
        });

        if (counts.size > 1 && counts.size <= 25) {
          this.filterWrap.style.display = 'inline-flex';
          this.filterLabel.textContent = colName + ':';
          this.filterSelect.innerHTML = `<option value="">All ${colName}s (${this.allRows.length})</option>` +
            Array.from(counts.entries()).map(([val, cnt]) => `<option value="${esc(val)}">${esc(val)} (${cnt})</option>`).join('');
        } else {
          this.filterWrap.style.display = 'none';
        }
      }
    }

    initUI() {
      let container = this.tableWrap.closest('.enterprise-table-container');
      if (!container) {
        container = document.createElement('div');
        container.className = 'enterprise-table-container';
        this.tableWrap.parentNode.insertBefore(container, this.tableWrap);
        container.appendChild(this.tableWrap);
      }
      this.container = container;

      const oldToolbar = container.querySelector('.enterprise-table-toolbar');
      if (oldToolbar) oldToolbar.remove();
      const oldFooter = container.querySelector('.enterprise-table-footer');
      if (oldFooter) oldFooter.remove();

      const toolbar = document.createElement('div');
      toolbar.className = 'enterprise-table-toolbar';
      toolbar.innerHTML = `
        <div class="enterprise-table-search">
          <span class="search-icon">🔍</span>
          <input type="text" class="table-search-input" placeholder="Search table...">
        </div>
        <div class="enterprise-table-filters">
          <div class="filter-group category-filter-group" style="display:none">
            <label class="category-filter-label">Filter:</label>
            <select class="category-filter-select"></select>
          </div>
          <div class="filter-group">
            <label>Show:</label>
            <select class="page-size-select">
              <option value="15" selected>15</option>
              <option value="25">25</option>
              <option value="50">50</option>
              <option value="100">100</option>
              <option value="all">All</option>
            </select>
          </div>
          <button type="button" class="secondary small btn-export-csv" title="Export this table to CSV">
            <span>📥</span> <span>CSV</span>
          </button>
        </div>
      `;
      container.insertBefore(toolbar, this.tableWrap);

      this.searchInput = toolbar.querySelector('.table-search-input');
      this.filterWrap = toolbar.querySelector('.category-filter-group');
      this.filterLabel = toolbar.querySelector('.category-filter-label');
      this.filterSelect = toolbar.querySelector('.category-filter-select');
      this.pageSizeSelect = toolbar.querySelector('.page-size-select');
      this.exportBtn = toolbar.querySelector('.btn-export-csv');

      this.searchInput.addEventListener('input', () => {
        this.searchTerm = this.searchInput.value.toLowerCase().trim();
        this.currentPage = 1;
        this.applyFiltersAndRender();
      });

      this.filterSelect.addEventListener('change', () => {
        this.categoryVal = this.filterSelect.value;
        this.currentPage = 1;
        this.applyFiltersAndRender();
      });

      this.pageSizeSelect.addEventListener('change', () => {
        const val = this.pageSizeSelect.value;
        this.pageSize = val === 'all' ? 999999 : parseInt(val, 10);
        this.currentPage = 1;
        this.applyFiltersAndRender();
      });

      this.exportBtn.addEventListener('click', () => this.exportToCSV());

      const footer = document.createElement('div');
      footer.className = 'enterprise-table-footer';
      footer.innerHTML = `
        <div class="table-record-info">Showing <b class="start-num">1</b> to <b class="end-num">15</b> of <b class="total-num">0</b> entries</div>
        <div class="pagination-nav">
          <button type="button" class="pagination-btn btn-first" title="First page">«</button>
          <button type="button" class="pagination-btn btn-prev" title="Previous page">‹ Prev</button>
          <span class="page-indicator">Page <b class="cur-page">1</b> of <b class="total-pages">1</b></span>
          <button type="button" class="pagination-btn btn-next" title="Next page">Next ›</button>
          <button type="button" class="pagination-btn btn-last" title="Last page">»</button>
        </div>
      `;
      container.appendChild(footer);

      this.infoStart = footer.querySelector('.start-num');
      this.infoEnd = footer.querySelector('.end-num');
      this.infoTotal = footer.querySelector('.total-num');
      this.curPageEl = footer.querySelector('.cur-page');
      this.totalPagesEl = footer.querySelector('.total-pages');
      this.btnFirst = footer.querySelector('.btn-first');
      this.btnPrev = footer.querySelector('.btn-prev');
      this.btnNext = footer.querySelector('.btn-next');
      this.btnLast = footer.querySelector('.btn-last');

      this.btnFirst.addEventListener('click', () => { this.currentPage = 1; this.renderPage(); });
      this.btnPrev.addEventListener('click', () => { if (this.currentPage > 1) { this.currentPage--; this.renderPage(); } });
      this.btnNext.addEventListener('click', () => { if (this.currentPage < this.totalPages) { this.currentPage++; this.renderPage(); } });
      this.btnLast.addEventListener('click', () => { this.currentPage = this.totalPages; this.renderPage(); });
    }

    initSorting() {
      const headers = Array.from(this.table.querySelectorAll('thead th'));
      headers.forEach((th, index) => {
        if (th.querySelector('input[type="checkbox"]')) return;
        th.classList.add('sortable-th');
        th.setAttribute('title', 'Click to sort');

        let indicator = th.querySelector('.sort-indicator');
        if (!indicator) {
          indicator = document.createElement('span');
          indicator.className = 'sort-indicator';
          indicator.textContent = ' ↕';
          th.appendChild(indicator);
        }

        th.addEventListener('click', (e) => {
          if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT' || e.target.tagName === 'BUTTON') return;
          if (this.sortCol === index) {
            this.sortAsc = !this.sortAsc;
          } else {
            this.sortCol = index;
            this.sortAsc = true;
          }

          headers.forEach((h, i) => {
            const ind = h.querySelector('.sort-indicator');
            if (ind) {
              if (i === this.sortCol) {
                ind.textContent = this.sortAsc ? ' ▲' : ' ▼';
                ind.classList.add('active');
              } else {
                ind.textContent = ' ↕';
                ind.classList.remove('active');
              }
            }
          });

          this.sortRows();
          this.renderPage();
        });
      });
    }

    sortRows() {
      if (this.sortCol === -1) return;
      const col = this.sortCol;
      const asc = this.sortAsc ? 1 : -1;

      this.filteredRows.sort((rowA, rowB) => {
        const cellA = rowA.cells[col];
        const cellB = rowB.cells[col];
        const textA = cellA ? cellA.innerText.trim() : '';
        const textB = cellB ? cellB.innerText.trim() : '';

        const numA = parseFloat(textA.replace(/[^0-9.-]/g, ''));
        const numB = parseFloat(textB.replace(/[^0-9.-]/g, ''));
        if (!isNaN(numA) && !isNaN(numB) && !textA.includes('-') && !textA.includes('/') && !textA.includes(':')) {
          return (numA - numB) * asc;
        }

        const dateA = Date.parse(textA);
        const dateB = Date.parse(textB);
        if (!isNaN(dateA) && !isNaN(dateB) && (textA.includes('-') || textA.includes('/'))) {
          return (dateA - dateB) * asc;
        }

        return textA.localeCompare(textB, undefined, { numeric: true, sensitivity: 'base' }) * asc;
      });
    }

    applyFiltersAndRender() {
      this.filteredRows = this.allRows.filter(row => {
        if (this.categoryCol !== -1 && this.categoryVal) {
          const cell = row.cells[this.categoryCol];
          const val = cell ? cell.innerText.trim() : '';
          if (val !== this.categoryVal) return false;
        }
        if (this.searchTerm) {
          const rowText = row.innerText.toLowerCase();
          if (!rowText.includes(this.searchTerm)) return false;
        }
        return true;
      });

      if (this.sortCol !== -1) {
        this.sortRows();
      }

      this.renderPage();
    }

    renderPage() {
      const total = this.filteredRows.length;
      this.totalPages = Math.max(1, Math.ceil(total / this.pageSize));
      if (this.currentPage > this.totalPages) this.currentPage = this.totalPages;
      if (this.currentPage < 1) this.currentPage = 1;

      const startIdx = total === 0 ? 0 : (this.currentPage - 1) * this.pageSize;
      const endIdx = Math.min(startIdx + this.pageSize, total);

      this.allRows.forEach(r => r.style.display = 'none');

      const tbody = this.table.tBodies[0];
      if (tbody) {
        for (let i = startIdx; i < endIdx; i++) {
          const row = this.filteredRows[i];
          if (row) {
            row.style.display = '';
            tbody.appendChild(row);
          }
        }
      }

      if (this.infoStart) this.infoStart.textContent = total === 0 ? '0' : String(startIdx + 1);
      if (this.infoEnd) this.infoEnd.textContent = String(endIdx);
      if (this.infoTotal) this.infoTotal.textContent = String(total) + (this.allRows.length !== total ? ` (filtered from ${this.allRows.length})` : '');
      if (this.curPageEl) this.curPageEl.textContent = String(this.currentPage);
      if (this.totalPagesEl) this.totalPagesEl.textContent = String(this.totalPages);

      if (this.btnFirst) this.btnFirst.disabled = (this.currentPage <= 1);
      if (this.btnPrev) this.btnPrev.disabled = (this.currentPage <= 1);
      if (this.btnNext) this.btnNext.disabled = (this.currentPage >= this.totalPages);
      if (this.btnLast) this.btnLast.disabled = (this.currentPage >= this.totalPages);
    }

    exportToCSV() {
      const headers = Array.from(this.table.querySelectorAll('thead th')).map(th => th.innerText.replace(/[▲▼↕]/g, '').trim()).filter(h => h && h !== 'Actions');
      const rows = this.filteredRows.map(row => Array.from(row.cells).slice(0, headers.length).map(cell => cell.innerText.trim()));
      const pageTitle = (document.getElementById('title')?.textContent || 'recruitiq_export').toLowerCase().replace(/\s+/g, '_');
      exportTableCSV(`${pageTitle}_data.csv`, headers, rows);
    }
  }

  function decorateButtons(root = document) {
    const iconMap = [
      [/^\+ Candidate/i, '➕'],
      [/^\+ Client/i, '➕'],
      [/^\+ Requirement|^\+ Job/i, '➕'],
      [/^\+ User/i, '➕'],
      [/^\+ Role/i, '➕'],
      [/^\+ Follow-up/i, '➕'],
      [/^\+ Task/i, '➕'],
      [/^\+ Skill/i, '➕'],
      [/^\+ Qualification/i, '➕'],
      [/^\+ Employer/i, '➕'],
      [/^\+ Document|Upload Document/i, '📤'],
      [/^Save/i, '✓'],
      [/^Apply/i, '✓'],
      [/^Clear/i, '✕'],
      [/^Cancel|^Close/i, '✕'],
      [/^Export XLSX/i, '📥'],
      [/^Export CSV/i, '📥'],
      [/^Import/i, '📤'],
      [/^Edit/i, '✎'],
      [/^Delete|^Deactivate/i, '🗑'],
      [/^Open|^View/i, '👁'],
      [/^Run/i, '▶'],
      [/^Sync/i, '🔄'],
      [/^Profile/i, '👤'],
      [/^Logout/i, '⇥']
    ];

    root.querySelectorAll('.primary, .secondary, .danger').forEach(btn => {
      if (btn.dataset.iconEnhanced || btn.classList.contains('sidebar-toggle') || btn.classList.contains('theme-toggle-btn') || btn.classList.contains('pagination-btn')) return;
      const text = btn.textContent.trim();
      for (const [pattern, icon] of iconMap) {
        if (pattern.test(text)) {
          btn.dataset.iconEnhanced = '1';
          btn.classList.add('btn-with-icon');
          if (!btn.querySelector('span')) {
            btn.innerHTML = `<span class="btn-icon">${icon}</span> <span>${esc(text)}</span>`;
          }
          break;
        }
      }
    });
  }

  function enhanceAllEnterpriseTables(root = document) {
    cleanJsonDisplays(root);
    decorateButtons(root);
    root.querySelectorAll('#content table, .recruitiq-modal table').forEach(table => {
      if (table.dataset.enterpriseEnhanced || !table.tBodies.length || table.tBodies[0].rows.length <= 1) return;
      if (table.closest('.calendar-grid') || table.closest('.permission-grid')) return;
      new EnterpriseTableController(table);
    });
  }
  window.enhanceAllEnterpriseTables = enhanceAllEnterpriseTables;

  async function followups(){
    const rows=await api('/api/dashboard/followups');
    $('#content').innerHTML='<div class="card"><h3>Follow-ups</h3><p class="muted">All next actions due for candidates. Click a candidate to review the profile.</p><table><thead><tr><th>Date</th><th>Candidate</th><th>Next action</th><th>Recruiter</th><th>Notes</th></tr></thead><tbody>'+((rows||[]).map(x=>'<tr><td>'+rqiText(x.date||'')+'</td><td><button class="linkbtn" onclick="viewCandidate('+x.candidate_id+')">'+rqiText(x.candidate||'Candidate')+'</button></td><td>'+rqiText(x.next_action||'')+'</td><td>'+rqiText(x.recruiter||'')+'</td><td>'+rqiText(x.notes||'')+'</td></tr>').join('')||'<tr><td colspan="5">No follow-ups are due.</td></tr>')+'</tbody></table></div>';
    setTimeout(() => enhanceAllEnterpriseTables(document), 50);
  }
  window.followups=followups;pages.followups=['Follow-ups','Candidate actions and reminders'];pagePermissions.followups='tasks.view';
  const nav=document.querySelector('nav');if(nav&&!nav.querySelector('[data-page="followups"]')){const b=document.createElement('button');b.dataset.page='followups';b.textContent='⏰ Follow-ups';b.onclick=()=>showPage('followups');const task=nav.querySelector('[data-page="tasks"]');task?.after(b);}
  const originalShow=window.showPage;
  if(originalShow) {
    window.showPage=function(p){
      const r=originalShow(p);
      setTimeout(()=>enhanceAllEnterpriseTables(document), 400);
      return r;
    };
  }
  setInterval(() => enhanceAllEnterpriseTables(document), 1000);
  document.addEventListener('DOMContentLoaded', () => enhanceAllEnterpriseTables(document));
})();

/* Make the dedicated follow-up screen use the assignment-aware queue after all older UI extensions load. */
(() => {
  const h=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[ch]));
  window.followups=async function(){
    const rows=await api('/api/followups?status=all');
    $('#content').innerHTML='<div class="card"><div class="toolbar"><div><h3>My Follow-ups</h3><div class="muted">Shows follow-ups you created or where you are tagged. Managers can review the wider queue.</div></div><div class="actions"><select id="followupStatus"><option value="all">All</option><option value="Pending">Pending</option><option value="Completed">Completed</option><option value="Cancelled">Cancelled</option></select><button class="primary" onclick="openFollowup()">+ Follow-up</button></div></div><div id="followupTable"></div></div>';
    const render=()=>{const status=$('#followupStatus').value;const visible=status==='all'?rows:rows.filter(row=>row.status===status);$('#followupTable').innerHTML='<div class="table-wrap"><table><thead><tr><th>Due</th><th>Candidate</th><th>Action</th><th>Status</th><th>Created by</th><th>Tagged user</th><th>Notes</th><th></th></tr></thead><tbody>'+(visible.map(row=>'<tr><td>'+h(row.date||'')+'</td><td><button class="linkbtn" onclick="viewCandidate('+row.candidate_id+')">'+h(row.candidate||'Candidate')+'</button></td><td>'+h(row.next_action||'')+'</td><td><span class="badge">'+h(row.status)+'</span></td><td>'+h(row.created_by||'Legacy follow-up')+'</td><td>'+h(row.assigned_to||'')+'</td><td>'+h(row.notes||'')+'</td><td><button class="secondary small" onclick="openFollowup('+row.id+')">Edit</button></td></tr>').join('')||'<tr><td colspan="8">No follow-ups in this view.</td></tr>')+'</tbody></table></div>';};
    $('#followupStatus').onchange=render;render();
  };
  pages.followups=['Follow-ups','Personal and assigned candidate actions'];
  pagePermissions.followups='tasks.view';
})();
