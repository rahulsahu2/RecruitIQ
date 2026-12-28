/* Assigning jobs and candidates, "My" filters, and the key facts at the top of a candidate profile. */
(() => {
  'use strict';
  let access = {full: false, jobs: [], candidates: []};
  const mineOnly = {jobs: false, candidates: false};
  const post = (url, body) => api(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const load = async () => { access = await api('/api/access/me'); };

  // ---- the Assign window ----
  async function openAssign(kind, ids) {
    const what = kind === 'job' ? 'job' : 'candidate';
    const users = await api('/api/access/users');
    const w = rememberWindow(makeWindow(`Assign ${ids.length} ${what}${ids.length > 1 ? 's' : ''}`, 'Assign'));
    if (!w) return;
    const list = (name, checked) => users.map(u => `<label><input type="checkbox" name="${name}" value="${u.id}" ${checked(u) ? 'checked' : ''}> ${esc(u.name)} <span class="muted">(${esc(u.role)})</span></label>`).join('')
      || '<p class="muted">Add recruiter accounts under Users first.</p>';
    w.body.innerHTML = `<form class="assign-form"><h3>Who</h3><div class="check-list">${list('user', () => false)}</div>
      <h3>What they can do</h3>
      <label><input type="radio" name="level" value="work" checked> Work on it — edit, submit, update status</label>
      <label><input type="radio" name="level" value="view"> View only</label>
      <label><input type="radio" name="level" value="none"> Remove their access</label>
      <p class="muted">Whoever created a record can always work on it.</p>
      <div class="actions"><button class="primary">Apply</button></div><p class="assign-result muted"></p></form>
      <div class="card"><h3>View everything</h3><p class="muted">Ticked users can see all jobs and candidates, including new ones, but cannot change what is not assigned to them.</p>
      <div class="check-list view-all">${list('view_all', u => u.view_all)}</div></div>`;
    const form = w.body.querySelector('form'), result = w.body.querySelector('.assign-result');
    form.onsubmit = async event => {
      event.preventDefault();
      const chosen = [...form.querySelectorAll('[name="user"]:checked')].map(x => Number(x.value));
      if (!chosen.length) { result.textContent = 'Tick at least one user.'; return; }
      try {
        await post('/api/access/assign', {kind, ids, user_ids: chosen, level: form.querySelector('[name="level"]:checked').value});
        await load();
        result.textContent = 'Done.';
        document.querySelectorAll('#content .assign-pick, #content .candidate-check').forEach(x => { x.checked = false; });
      } catch (error) { result.textContent = error.message || error; }
    };
    w.body.querySelector('.view-all').onchange = async event => {
      try { await post('/api/access/view-all', {user_id: Number(event.target.value), enabled: event.target.checked}); }
      catch (error) { event.target.checked = !event.target.checked; alert(error.message || error); }
    };
  }

  // ---- lists ----
  function button(label, onclick, className = 'secondary') {
    const b = document.createElement('button');
    b.type = 'button'; b.className = className; b.textContent = label; b.onclick = onclick;
    return b;
  }
  const picked = selector => [...document.querySelectorAll(selector + ':checked')].map(x => Number(x.value));
  function assignSelected(kind, selector) {
    const ids = picked(selector);
    if (!ids.length) { alert(`Tick at least one ${kind} first.`); return; }
    openAssign(kind, ids).catch(error => alert(error.message || error));
  }

  // Marks view-only rows and hides other people's rows while "My ..." is on.
  function decorate(table, kind, idOf, nameCell) {
    for (const row of table.querySelectorAll('tbody tr')) {
      const id = idOf(row);
      if (!id) continue;
      const mine = access[kind].includes(id);
      row.hidden = mineOnly[kind] && !mine;
      if (!access.full && !mine) row.children[nameCell].insertAdjacentHTML('beforeend', ' <span class="badge view-only">View only</span>');
    }
  }
  function toolbar(holder, kind, reload) {
    holder.querySelectorAll('.access-button').forEach(x => x.remove());
    const toggle = button(mineOnly[kind] ? `Showing my ${kind} — show all` : `My ${kind} only`,
      () => { mineOnly[kind] = !mineOnly[kind]; reload(); }, mineOnly[kind] ? 'primary access-button' : 'secondary access-button');
    holder.prepend(toggle);
  }

  const originalCandidates = window.loadCandidateResults;
  window.loadCandidateResults = async function (...args) {
    await load();
    await originalCandidates.apply(this, args);
    const results = document.querySelector('#candidateResults'), table = results?.querySelector('table');
    if (!table) return;
    const actions = results.querySelector('.toolbar .actions');
    toolbar(actions, 'candidates', () => window.loadCandidateResults());
    if (access.full) actions.append(button('Assign Selected', () => assignSelected('candidate', '.candidate-check'), 'primary access-button'));
    decorate(table, 'candidates', row => Number(row.querySelector('.candidate-check')?.value), 2);
  };

  const originalJobs = window.loadJobs;
  window.loadJobs = async function (...args) {
    await load();
    await originalJobs.apply(this, args);
    const holder = document.querySelector('#jobTable'), table = holder?.querySelector('table');
    if (!table) return;
    const bar = document.createElement('div');
    bar.className = 'actions access-bar';
    toolbar(bar, 'jobs', () => window.loadJobs());
    holder.prepend(bar);
    const idOf = row => Number(row.innerHTML.match(/openJob\((\d+)\)/)?.[1]);
    if (access.full) {
      bar.append(button('Assign Selected', () => assignSelected('job', '.assign-pick'), 'primary access-button'));
      for (const row of table.querySelectorAll('tr')) {
        const cell = document.createElement(row.querySelector('th') ? 'th' : 'td'), id = idOf(row);
        cell.innerHTML = id ? `<input type="checkbox" class="assign-pick" value="${id}" aria-label="Select job">` : '';
        row.prepend(cell);
      }
    }
    decorate(table, 'jobs', idOf, access.full ? 1 : 0);
  };

  // The Jobs page draws its first table itself, so run it through the loader above.
  const originalJobsPage = window.jobs;
  window.jobs = async function (...args) {
    await originalJobsPage.apply(this, args);
    await window.loadJobs();
  };

  // ---- candidate profile: what matters first ----
  const shown = value => value === null || value === undefined || value === '' ? '—' : esc(value);
  async function summarise(id) {
    const head = [...document.querySelectorAll('.recruitiq-modal .profile-head')].at(-1);
    if (!head || head.querySelector('.key-info')) return;
    const profile = head.parentElement;
    const [person, tracked] = await Promise.all([api(`/api/candidates/${id}`),
      api(`/api/tracker/candidates/${id}/history`).catch(() => ({submissions: []}))]);
    await load();
    const facts = [['Phone', person.phone], ['Email', person.email], ['Location', [person.city, person.state].filter(Boolean).join(', ')],
      ['Current Company', person.company], ['Designation', person.designation],
      ['Experience', person.experience != null ? person.experience + ' yrs' : ''], ['Current CTC', person.current_ctc],
      ['Expected CTC', person.expected_ctc], ['Notice Period', person.notice_period != null ? person.notice_period + ' days' : ''],
      ['Availability', person.availability], ['Status', person.status], ['Recruiters', (person.recruiters || []).join(', ') || 'Unassigned']];
    const jobs = tracked.submissions.filter(x => !x.removed)
      .map(x => `<li><b>${esc(x.job)}</b> · ${shown(x.client)} <span class="badge">${shown(x.status)}</span></li>`).join('');
    const box = document.createElement('div');
    box.className = 'key-info';
    box.innerHTML = `<div class="key-grid">${facts.map(([label, value]) => `<div><span>${label}</span><b>${shown(value)}</b></div>`).join('')}</div>
      <div class="key-jobs"><span>Submitted to</span>${jobs ? `<ul>${jobs}</ul>` : '<p class="muted">Not submitted to any job yet.</p>'}</div>`;
    head.append(box);
    const actions = head.querySelector('.actions');
    if (person.documents?.some(d => d.category === 'Resume')) actions.prepend(button('View CV', () => window.open(`/api/tracker/candidates/${id}/cv`, '_blank', 'noopener'), 'primary small'));
    if (access.full) actions.append(button('Assign', () => openAssign('candidate', [id]).catch(error => alert(error.message || error))));
    else if (!access.candidates.includes(id)) actions.insertAdjacentHTML('beforeend', '<span class="badge view-only">View only</span>');
    // Repeated in the summary above, or rarely needed: drop or move to the end.
    profile.querySelector('.profile-recruiters')?.remove();
    profile.querySelector('#candidateHandlerBox')?.remove();
    for (const selector of ['.recruitment-work-panel', '.meta-line', '#photoForm']) {
      const card = profile.querySelector(selector)?.closest('.card'); // work form, audit line, photo
      if (card) profile.append(card);
    }
    profile.querySelector('.meta-line')?.closest('.card').querySelector('.kpi-grid')?.remove();
  }

  const originalProfile = window.viewCandidate;
  window.viewCandidate = async function (id, ...args) {
    await originalProfile.call(this, id, ...args);
    await summarise(Number(id)).catch(console.error);
  };
})();
