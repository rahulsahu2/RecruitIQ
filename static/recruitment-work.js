/* Candidate work completion, follow-up resolution and optional cross-page status colours. */
(() => {
  'use strict';
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const json = body => ({method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  let states = new Map(), enabled = false, loadedUser = null, refreshTimer, requestVersion = 0;
  const palette = {joined:'Joined', new:'New / no interview assigned', interview:'Interview lined up / feedback pending', rejected:'Rejected / inactive', closed:'Work done', active:'Active recruitment'};

  function applyColours() {
    document.body.classList.toggle('candidate-status-colours', enabled);
    const toggle = document.getElementById('candidateStatusColours');
    if (toggle) toggle.checked = enabled;
    const legend = document.getElementById('candidateStatusLegend');
    if (legend) legend.hidden = !enabled;
    decorate(document);
  }

  async function refreshStates() {
    if (!me) { states.clear(); enabled = false; loadedUser = null; applyColours(); return; }
    const version = ++requestVersion, user = me.id || me.username;
    try {
      const preference = await api('/api/recruitment/status-colours');
      const rows = hasPerm('candidates.view') ? await api('/api/recruitment/candidate-states') : [];
      if (version !== requestVersion || !me || (me.id || me.username) !== user) return;
      states = new Map(rows.map(row => [String(row.candidate_id), row]));
      enabled = preference.enabled; loadedUser = user; applyColours();
    } catch (err) { console.error('Could not refresh recruitment status', err); }
  }

  function requestRefresh() { clearTimeout(refreshTimer); refreshTimer = setTimeout(refreshStates, 100); }

  function decorate(root) {
    const codes = new Map([...states.values()].map(s => [s.candidate_code, String(s.candidate_id)]));
    root.querySelectorAll('tbody tr').forEach(row => {
      const ids = new Set();
      if (row.dataset.candidateId) ids.add(row.dataset.candidateId);
      row.querySelectorAll('[data-candidate-id], [onclick], .candidate-check').forEach(node => {
        if (node.dataset.candidateId) ids.add(node.dataset.candidateId);
        const source = node.getAttribute('onclick') || '';
        const match = source.match(/(?:viewCandidate|openCandidate)\((\d+)\)/) || source.match(/trackerScheduleInterview\(\d+,\s*(\d+),/);
        if (match) ids.add(match[1]);
        if (node.classList.contains('candidate-check') && node.value) ids.add(node.value);
      });
      if (!ids.size) for (const cell of row.cells) {
        const match = cell.textContent.match(/\bCAND-\d+\b/);
        if (match && codes.has(match[0])) ids.add(codes.get(match[0]));
      }
      if (ids.size === 1) row.dataset.candidateId = [...ids][0];
    });
    // Keep overall status out of the name cell. Append a column so existing
    // column indexes (filters, sorting and action handlers) stay unchanged.
    root.querySelectorAll('table').forEach(table => {
      if (table.dataset.noStatusColumn || !table.querySelector('tr[data-candidate-id]')) return;
      const header = table.tHead?.rows[0] || [...table.rows].find(row => row.querySelector('th'));
      if (!header) return;
      let heading = header.querySelector('.candidate-status-heading');
      if (!heading) {
        heading = document.createElement('th');
        heading.className = 'candidate-status-heading';
        heading.textContent = 'Recruitment status';
        heading.title = 'Overall interview / work status, separate from individual job outcomes';
        heading.tabIndex = 0;
        const sort = () => {
          const descending = heading.dataset.direction !== 'desc';
          heading.dataset.direction = descending ? 'desc' : 'asc';
          const rows = [...table.rows].filter(row => row !== header && row.querySelector('.candidate-status-cell'));
          rows.sort((a,b) => (descending ? -1 : 1) * a.querySelector('.candidate-status-cell').textContent.localeCompare(b.querySelector('.candidate-status-cell').textContent));
          rows.forEach(row => row.parentNode.append(row));
        };
        heading.onclick = sort;
        heading.onkeydown = event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); sort(); } };
        header.append(heading);
      }
      [...table.rows].filter(row => row !== header && !row.querySelector('th')).forEach(row => {
        if (row.cells.length === 1 && row.cells[0].colSpan > 1) {
          if (row.cells[0].colSpan !== header.cells.length) row.cells[0].colSpan = header.cells.length;
          return;
        }
        if (!row.querySelector('.candidate-status-cell')) {
          const cell = document.createElement('td'); cell.className = 'candidate-status-cell'; row.append(cell);
        }
      });
    });
    root.querySelectorAll('[data-candidate-id]').forEach(node => {
      const state = states.get(node.dataset.candidateId);
      if (!state) { delete node.dataset.candidateColour; return; }
      node.dataset.candidateColour = state.colour;
      if (!node.matches('tr,.profile-head,.recruitment-work-panel')) return;
      const cell = node.matches('tr') ? node.querySelector('.candidate-status-cell') : node;
      if (!cell) return;
      if (node.matches('tr')) node.querySelectorAll('.candidate-state-label').forEach(badge => { if (badge.parentNode !== cell) badge.remove(); });
      let badge = [...cell.children].find(x => x.classList.contains('candidate-state-label'));
      if (!badge) { badge = document.createElement('span'); badge.className = 'candidate-state-label'; cell.append(badge); }
      const text = (state.work_status === 'Completed' ? 'Work done · ' : '') + state.label.replace(/^Work done — /,'');
      if (badge.textContent !== text) badge.textContent = text;
      badge.title = 'Overall candidate status; individual job and interview outcomes remain separate';
    });
  }

  function installToggle() {
    const actions = document.querySelector('#appShell > main > header .header-actions');
    if (!actions || document.getElementById('candidateStatusColours')) return;
    const group = document.createElement('div'); group.className = 'candidate-colour-control';
    group.innerHTML = '<label><input id="candidateStatusColours" type="checkbox" role="switch"> Status colours</label><details id="candidateStatusLegend" hidden><summary>Colour key</summary><div>' + Object.entries(palette).map(([key,label]) => `<span data-candidate-colour="${key}">${escape(label)}</span>`).join('') + '</div></details><span class="candidate-colour-result" role="status"></span>';
    actions.prepend(group);
    group.querySelector('input').onchange = async event => {
      const input = event.target, result = group.querySelector('[role="status"]'); input.disabled = true;
      try { const saved = await api('/api/recruitment/status-colours', json({enabled:input.checked})); enabled = saved.enabled; result.textContent = ''; applyColours(); }
      catch (err) { input.checked = enabled; result.textContent = err.message; }
      finally { input.disabled = false; }
    };
  }

  function followupTable(rows) {
    return `<div class="table-wrap"><table><thead><tr><th>Due date</th><th>Candidate</th><th>Next action</th><th>Recruiter</th><th>Status</th><th>Notes / completion</th><th>Resolved by / at</th><th>Actions</th></tr></thead><tbody>${rows.map(r => `<tr data-candidate-id="${r.candidate_id}"><td>${escape(r.date)}</td><td><button type="button" class="linkbtn" onclick="viewCandidate(${r.candidate_id})">${escape(r.candidate)}</button></td><td>${escape(r.next_action)}</td><td>${escape(r.recruiter)}</td><td>${escape(r.status)}</td><td>${escape(r.notes)}${r.completion_note?'<br>'+escape(r.completion_note):''}</td><td>${escape(r.resolved_by)}<br>${escape(r.resolved_at)}</td><td>${hasPerm('candidates.edit') ? (r.status==='Pending' ? `<button type="button" class="primary small" data-followup="${r.id}" data-status="Completed">Mark done</button> <button type="button" class="secondary small" data-followup="${r.id}" data-status="Cancelled">Cancel follow-up</button>` : `<button type="button" class="secondary small" data-followup="${r.id}" data-status="Pending">Reopen</button>`) : ''}</td></tr>`).join('') || '<tr><td colspan="8">No follow-ups in this view.</td></tr>'}</tbody></table></div>`;
  }

  function bindFollowups(root, refresh) {
    root.querySelectorAll('[data-followup]').forEach(button => {
      button.onclick = async () => {
        button.disabled = true;
        try { await api('/api/recruitment/followups/'+button.dataset.followup, json({status:button.dataset.status})); await refresh(); await refreshStates(); }
        catch (err) { const result = root.querySelector('.followup-result'); if (result) result.textContent = err.message; else alert(err.message); }
        finally { button.disabled = false; }
      };
    });
  }

  async function newFollowup(candidateId, refresh) {
    const w = rememberWindow(makeWindow('Add Follow-up','Followup'));
    let rows = [];
    if (!candidateId) rows = await api('/api/candidates');
    w.body.innerHTML = `<form class="formgrid">${candidateId?'':`<label class="field">Candidate<select name="candidate_id" required><option value="">Choose candidate</option>${rows.map(c=>`<option value="${c.id}">${escape(c.candidate_code)} — ${escape(c.name)}</option>`).join('')}</select></label>`}<label class="field">Next action<input name="next_action" maxlength="160" required></label><label class="field">Due date<input name="due_date" type="date" required></label><label class="field">Recruiter<input name="recruiter" value="${escape(me?.username)}"></label><label class="field full">Notes<textarea name="notes"></textarea></label><div class="actions full"><button class="primary">Add follow-up</button></div><p role="status" class="full"></p></form>`;
    w.body.querySelector('form').onsubmit = async event => {
      event.preventDefault(); const button = event.submitter, result = w.body.querySelector('[role="status"]'); button.disabled = true;
      try { const body = Object.fromEntries(new FormData(event.target)); body.candidate_id = Number(candidateId || body.candidate_id); await api('/api/recruitment/followups',{...json(body),method:'POST'}); w.win.close(); await refresh(); await refreshStates(); }
      catch (err) { result.textContent = err.message; }
      finally { button.disabled = false; }
    };
  }

  window.followups = async function() {
    const root = document.getElementById('content');
    root.innerHTML = '<div class="card"><div class="toolbar"><div><h3>Follow-ups</h3><p class="muted">Mark done to clear an item from due counts and alerts. Completed and cancelled items remain in history.</p></div><button type="button" class="primary" id="addRecruitmentFollowup">+ Follow-up</button></div><label class="field">View<select id="followupView"><option>Pending</option><option>Completed</option><option>Cancelled</option><option>All</option></select></label><div class="followup-result danger-text" role="status"></div><div id="recruitmentFollowupTable"></div></div>';
    let renderVersion = 0;
    const render = async () => {
      const view = root.querySelector('#followupView'); if(!view)return;
      const version = ++renderVersion, status = view.value;
      const rows = await api('/api/recruitment/followups?status='+status);
      const table = root.querySelector('#recruitmentFollowupTable');
      if(!table || version!==renderVersion || root.querySelector('#followupView')?.value!==status)return;
      table.innerHTML = followupTable(rows); bindFollowups(root,render); decorate(root);
    };
    root.querySelector('#followupView').onchange = () => render().catch(err=>root.querySelector('.followup-result').textContent=err.message);
    root.querySelector('#addRecruitmentFollowup').hidden = !hasPerm('candidates.edit');
    root.querySelector('#addRecruitmentFollowup').onclick = () => newFollowup(null,render).catch(err=>alert(err.message));
    await render(); await refreshStates();
  };
  window.openDashboardFollowups = () => showPage('followups');

  function followupSafeJobTable(rows,cid) {
    const closed = states.get(String(cid))?.work_status==='Completed';
    return `<div class="table-wrap"><table><thead><tr><th>Client</th><th>Job</th><th>Match</th><th>Submission stage</th><th>Interview</th><th>Actions</th></tr></thead><tbody>${rows.map(r=>`<tr data-candidate-id="${cid}"><td>${escape(r.client)}</td><td><button type="button" class="linkbtn" onclick="openJob(${r.job_id})">${escape(r.job_code)} — ${escape(r.job)}</button></td><td>${Number(r.match_score||0).toFixed(0)}%</td><td>${escape(r.stage)}</td><td>${escape(r.interview_status||'Not scheduled')}</td><td>${closed?'Work done — reopen to schedule':`<button type="button" class="primary small" onclick="trackerScheduleInterview(${r.job_id},${cid},${r.job_candidate_id||'null'})">Schedule interview</button>`}</td></tr>`).join('')||'<tr><td colspan="6">No potential jobs. Recruitment history is retained below.</td></tr>'}</tbody></table></div>`;
  }

  async function enhanceProfile(root, cid) {
    root.dataset.profileCandidateId = String(cid);
    root.querySelector('.profile-head').dataset.candidateId = String(cid);
    let panel = root.querySelector('.recruitment-work-panel');
    if (!panel) { panel = document.createElement('section'); panel.className = 'card recruitment-work-panel'; panel.dataset.candidateId = String(cid); root.querySelector('.profile-head').after(panel); }
    const render = async () => {
      const [work, rows] = await Promise.all([api(`/api/recruitment/candidates/${cid}/work`), hasPerm('tasks.view')?api(`/api/recruitment/followups?candidate_id=${cid}&status=All`):[]]);
      const closed = work.status === 'Completed';
      panel.innerHTML = `<h3>Recruitment work — ${closed?'Done':'Open'}</h3><p>${closed?`${escape(work.outcome)} · ${escape(work.completed_by)} · ${escape(work.completed_at)}<br>${escape(work.note)}`:`${work.active_opportunities.length} active organization opportunities · ${work.pending_interviews} pending interviews · ${work.pending_followups} pending follow-ups`}</p><p class="muted">This is the candidate's overall work status, not one organization's result. History is kept. Reopen the work to consider new jobs.</p>${hasPerm('candidates.edit')?closed?'<button type="button" class="secondary reopen-work">Reopen recruitment work</button>':`<form class="work-completion-form formgrid"><label class="field">Final outcome<select name="outcome" required><option value="">Choose outcome</option><option>Joined</option><option>Rejected</option><option>Withdrawn</option><option>Other</option></select></label><label class="field full">Closure reason / notes<textarea name="note"></textarea></label><label class="field full"><span><input type="checkbox" name="clear_followups" checked> Cancel remaining follow-ups when work is done (keep their history)</span></label><p class="full muted">Finish/cancel pending interviews first. Rejected closure requires no active opportunities at other organizations. Job outcomes, offers and contracts are not automatically changed.</p><div class="actions full"><button class="primary">Mark recruitment work done</button></div></form>`:''}<p class="work-result danger-text" role="status"></p>${hasPerm('tasks.view')?`<h3>Follow-up history</h3>${!closed&&hasPerm('candidates.edit')?'<button type="button" class="secondary add-profile-followup">+ Follow-up</button>':''}<p class="followup-result danger-text" role="status"></p>${followupTable(rows)}`:''}`;
      bindFollowups(panel, render); decorate(root);
      const submitWork = async (body, button) => {
        button.disabled = true;
        try {
          await api(`/api/recruitment/candidates/${cid}/work`, json(body)); await render(); await refreshStates();
          const c = await api('/api/candidates/'+cid);
          root.querySelectorAll('.mini-card').forEach(card=>{if(card.childNodes[0]?.textContent.trim()==='Status')card.querySelector('b').textContent=c.status;});
          const jobs = root.querySelector('#eligibleJobsBox');
          if (jobs) jobs.innerHTML = `<h3>Eligible Jobs & Status</h3>${followupSafeJobTable(c.eligible_jobs||[],cid)}`;
          if (currentPage === 'candidates' && document.getElementById('cf')) await loadCandidateResults();
          if (currentPage === 'tracker') await window.tracker();
          if (currentPage === 'followups') await window.followups();
        } catch (err) { panel.querySelector('.work-result').textContent = err.message; }
        finally { button.disabled = false; }
      };
      const form = panel.querySelector('.work-completion-form');
      if (form) form.onsubmit = event => { event.preventDefault(); const data = new FormData(form); submitWork({status:'Completed',outcome:data.get('outcome'),note:data.get('note'),clear_followups:data.get('clear_followups')==='on'},event.submitter); };
      const reopen = panel.querySelector('.reopen-work'); if (reopen) reopen.onclick = () => submitWork({status:'Open'},reopen);
      const add = panel.querySelector('.add-profile-followup'); if (add) add.onclick = () => newFollowup(cid,render).catch(err=>panel.querySelector('.followup-result').textContent=err.message);
    };
    await render();
  }

  const originalProfile = window.viewCandidate;
  window.viewCandidate = async function(cid) {
    await originalProfile.call(this,cid);
    const root = [...document.querySelectorAll('.recruitiq-modal .profile-head')].at(-1)?.parentElement;
    if (root) await enhanceProfile(root,cid);
    await refreshStates();
  };
  const originalSchedule = window.trackerScheduleInterview;
  window.trackerScheduleInterview = async function(jid,cid,link) {
    const work = await api(`/api/recruitment/candidates/${cid}/work`);
    if (work.status==='Completed') { alert('Recruitment work is done. Reopen it from the candidate profile before scheduling another interview.'); return; }
    return originalSchedule.call(this,jid,cid,link);
  };
  const originalPage = window.showPage;
  window.showPage = function(...args) { const result=originalPage.apply(this,args); requestRefresh(); return result; };
  const originalApi = window.api;
  window.api = async function(url, options={}) {
    const result = await originalApi(url,options);
    if (options.method && options.method !== 'GET' && !url.startsWith('/api/recruitment/status-colours')) requestRefresh();
    return result;
  };
  const observer = new MutationObserver(() => { installToggle(); decorate(document); if(me&&(me.id||me.username)!==loadedUser)requestRefresh(); });
  observer.observe(document.body,{childList:true,subtree:true});
  installToggle(); requestRefresh();
})();
