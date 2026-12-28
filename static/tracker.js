/* Candidate Tracker: submissions list, quick and bulk status updates, history, Excel download. */
(() => {
  'use strict';
  const h = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const send = (method, body) => ({method, headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const classes = {'Positive':'positive', 'Negative':'negative', 'Pending / In-Progress':'pending'};
  const filters = {q:'', client:'', job:'', status:'', category:'', from:'', to:''};
  const selected = new Set();
  let rows = [], groups = [], choices = {locations: [], jobs: {}, clients: {}};
  const ADD = '__add__';
  const hrNames = jobId => choices.clients[choices.jobs[jobId]] || [];
  const choiceOptions = (current, list, blank) => `<option value="">${h(blank)}</option>`
    + [...new Set([...list, ...(current ? [current] : [])])].map(v => `<option value="${h(v)}" ${v === current ? 'selected' : ''}>${h(v)}</option>`).join('')
    + `<option value="${ADD}">+ Add new…</option>`;
  // The chosen value; asks for the text when "Add new" was picked. null means the user cancelled.
  function picked(select, label) {
    if (select.value !== ADD) return select.value;
    const value = (prompt('Add new ' + label) || '').trim().slice(0, 160);
    if (!value) return null;
    select.add(new Option(value, value), select.options.length - 1);
    return (select.value = value);
  }

  const BOOKING = ['Interview Scheduled', 'Interview Rescheduled'];
  const canSchedule = () => hasPerm('jobs.edit') && hasPerm('interviews.create');

  const categoryOf = status => groups.flatMap(g => g.statuses).find(s => s.name === status)?.category || 'Pending / In-Progress';
  const statusOptions = (current, blank) => (blank ? `<option value="">${h(blank)}</option>` : '')
    + (current && !groups.some(g => g.statuses.some(s => s.name === current)) ? `<option selected>${h(current)}</option>` : '')
    + groups.map(g => `<optgroup label="${h(g.group)}">${g.statuses.map(s => `<option ${s.name === current ? 'selected' : ''}>${h(s.name)}</option>`).join('')}</optgroup>`).join('');
  const options = (pairs, current, all) => `<option value="">${all}</option>` + pairs.map(([value, label]) => `<option value="${h(value)}" ${String(value) === current ? 'selected' : ''}>${h(label)}</option>`).join('');
  const unique = pairs => [...new Map(pairs).entries()].sort((a, b) => String(a[1]).localeCompare(String(b[1])));
  const cvLink = (cid, available) => available && hasPerm('documents.view')
    ? `<a class="secondary small" href="/api/tracker/candidates/${cid}/cv" target="_blank" rel="noopener">View CV</a>` : '<span class="muted">No CV</span>';

  function visible() {
    const words = filters.q.toLowerCase().split(/\s+/).filter(Boolean);
    return rows.filter(r => {
      const text = Object.values(r).join(' ').toLowerCase();
      return words.every(w => text.includes(w))
        && (!filters.client || r.client === filters.client)
        && (!filters.job || String(r.job_id) === filters.job)
        && (!filters.status || r.status === filters.status)
        && (!filters.category || r.category === filters.category)
        && (!filters.from || r.submitted_on >= filters.from)
        && (!filters.to || r.submitted_on <= filters.to);
    });
  }

  async function reload() {
    [rows, choices] = await Promise.all([api('/api/tracker/rows'), api('/api/tracker/choices')]);
    const ids = new Set(rows.map(r => r.job_candidate_id));
    [...selected].forEach(id => { if (!ids.has(id)) selected.delete(id); });
    if (currentPage === 'tracker') draw();
  }

  function draw() {
    const table = document.getElementById('trackerTable');
    if (!table) return;
    const list = visible(), edit = hasPerm('jobs.edit');
    // Bulk actions only ever apply to rows the user can currently see.
    const shown = new Set(list.map(r => r.job_candidate_id));
    [...selected].forEach(id => { if (!shown.has(id)) selected.delete(id); });
    const counts = Object.keys(classes).map(c => [c, rows.filter(r => r.category === c).length]);
    document.getElementById('trackerCounts').innerHTML = counts.map(([c, count]) =>
      `<button type="button" class="tracker-chip ${classes[c]} ${filters.category === c ? 'active' : ''}" data-category="${h(c)}">${h(c)} <b>${count}</b></button>`).join('')
      + `<span class="muted">${list.length} of ${rows.length} records</span>`;
    document.querySelectorAll('#trackerCounts [data-category]').forEach(b => b.onclick = () => {
      filters.category = filters.category === b.dataset.category ? '' : b.dataset.category;
      draw();
    });
    table.innerHTML = `<div class="sticky-table-wrap"><table class="compact-table" data-no-status-column="1" data-rqi-sortable="1"><thead><tr>
      <th>${edit ? '<input type="checkbox" id="trackerAll" aria-label="Select all shown">' : ''}</th>
      <th>Candidate Name</th><th>Client</th><th>Job</th><th>Location</th><th>Submission Status</th><th>View CV</th><th>HR Name</th></tr></thead>
      <tbody>${list.map(r => {
        const id = r.job_candidate_id;
        const pick = (key, label, list) => id && edit
          ? `<select class="tracker-text" data-id="${id}" data-key="${key}" data-label="${label}" aria-label="${label} for ${h(r.candidate)}">${choiceOptions(r[key], list, '—')}</select>`
          : h(r[key] || '—');
        const status = !id
          ? (hasPerm('jobs.submit') ? `<button type="button" class="secondary small" data-add="${r.candidate_id}">Add to Job</button>` : '<span class="muted">No job yet</span>')
          : edit ? `<select class="tracker-status ${classes[r.category]}" data-id="${id}" aria-label="Submission status for ${h(r.candidate)}">${statusOptions(r.status)}</select>`
                 : `<span class="tracker-chip ${classes[r.category]}">${h(r.status)}</span>`;
        return `<tr data-candidate-id="${r.candidate_id}">
          <td>${id && edit ? `<input type="checkbox" class="tracker-check" value="${id}" ${selected.has(id) ? 'checked' : ''} aria-label="Select ${h(r.candidate)}">` : ''}</td>
          <td><button type="button" class="linkbtn" data-history="${r.candidate_id}">${h(r.candidate)}</button><br><span class="muted">${h(r.candidate_code)}</span></td>
          <td>${h(r.client || '—')}</td>
          <td>${r.job_id ? `${h(r.job_code)} — ${h(r.job)}` : '—'}</td>
          <td>${pick('location', 'Location', choices.locations)}</td><td>${status}</td><td>${cvLink(r.candidate_id, r.cv)}</td><td>${pick('hr_name', 'HR name', hrNames(r.job_id))}</td></tr>`;
      }).join('') || '<tr><td colspan="8">No candidates match. Upload a candidate or clear the filters.</td></tr>'}</tbody></table></div>`;

    table.querySelectorAll('[data-history]').forEach(b => b.onclick = () => openHistory(Number(b.dataset.history)));
    table.querySelectorAll('[data-add]').forEach(b => b.onclick = () => openAdd(Number(b.dataset.add)));
    table.querySelectorAll('.tracker-text').forEach(input => input.onchange = async () => {
      const id = Number(input.dataset.id), key = input.dataset.key;
      const value = picked(input, input.dataset.label);
      if (value !== null) {
        try { await api('/api/tracker/submissions/' + id, send('PUT', {[key]: value})); }
        catch (err) { alert(err.message); }
      }
      await reload();
    });
    table.querySelectorAll('.tracker-status').forEach(select => select.onchange = async () => {
      const id = Number(select.dataset.id), row = rows.find(r => r.job_candidate_id === id);
      if (BOOKING.includes(select.value) && canSchedule()) {
        const status = select.value;
        select.value = row.status;
        openSchedule([row], status);
        return;
      }
      const remarks = prompt(`${row.candidate}: ${row.status} → ${select.value}\nRemarks (optional). Press Cancel to keep the old status.`, '');
      if (remarks === null) { select.value = row.status; return; }
      select.disabled = true;
      try { await api('/api/tracker/submissions/' + id, send('PUT', {status: select.value, remarks})); }
      catch (err) { alert(err.message); }
      await reload();
    });
    table.querySelectorAll('.tracker-check').forEach(box => box.onchange = () => {
      box.checked ? selected.add(Number(box.value)) : selected.delete(Number(box.value));
      drawBulk();
    });
    const all = document.getElementById('trackerAll');
    if (all) all.onchange = () => {
      table.querySelectorAll('.tracker-check').forEach(box => { box.checked = all.checked; box.checked ? selected.add(Number(box.value)) : selected.delete(Number(box.value)); });
      drawBulk();
    };
    drawBulk();
  }

  function drawBulk() {
    const bar = document.getElementById('trackerBulk');
    if (!bar) return;
    const chosen = rows.filter(r => selected.has(r.job_candidate_id));
    bar.hidden = !chosen.length;
    if (!chosen.length) return;
    const sameJob = new Set(chosen.map(r => r.job_id)).size === 1;
    bar.querySelector('.tracker-bulk-info').textContent = sameJob
      ? `${chosen.length} selected for ${chosen[0].job_code} — ${chosen[0].job}`
      : `${chosen.length} selected across different jobs. Select candidates of one job to update them together.`;
    bar.querySelector('#bulkApply').disabled = !sameJob;
    const schedule = bar.querySelector('#bulkSchedule');
    if (schedule) { schedule.disabled = !sameJob; schedule.onclick = () => openSchedule(chosen); }
  }

  window.tracker = async function () {
    if (!groups.length) groups = await api('/api/tracker/statuses');
    [rows, choices] = await Promise.all([api('/api/tracker/rows'), api('/api/tracker/choices')]);
    if (currentPage !== 'tracker') return;
    const clients = unique(rows.filter(r => r.client).map(r => [r.client, r.client]));
    const jobs = unique(rows.filter(r => r.job_id).map(r => [String(r.job_id), `${r.job_code} — ${r.job}`]));
    if (filters.job && !jobs.some(j => j[0] === filters.job)) filters.job = '';
    if (filters.client && !clients.some(c => c[0] === filters.client)) filters.client = '';
    document.getElementById('content').innerHTML = `<div class="card">
      <div class="toolbar"><div><h3>Candidate Tracker</h3><div class="muted">One entry for every candidate and job. Click a name for the complete history.</div></div>
        <div class="actions">${hasPerm('jobs.submit') ? '<button type="button" class="primary" id="trackerAdd">+ Add Candidate to Job</button>' : ''}
        ${hasPerm('candidates.export') ? '<button type="button" class="secondary" id="trackerExport">Download Excel</button>' : ''}</div></div>
      <div class="filters">
        <div class="field"><label for="trackerQ">Search</label><input id="trackerQ" type="search" placeholder="Name, client, job, location, phone, status..." value="${h(filters.q)}"></div>
        <div class="field"><label for="trackerClient">Client</label><select id="trackerClient">${options(clients, filters.client, 'All clients')}</select></div>
        <div class="field"><label for="trackerJob">Job</label><select id="trackerJob">${options(jobs, filters.job, 'All jobs')}</select></div>
        <div class="field"><label for="trackerStatus">Submission Status</label><select id="trackerStatus">${statusOptions(filters.status, 'All statuses')}</select></div>
        <div class="field"><label for="trackerFrom">From Date</label><input id="trackerFrom" type="date" value="${h(filters.from)}"></div>
        <div class="field"><label for="trackerTo">To Date</label><input id="trackerTo" type="date" value="${h(filters.to)}"></div>
        <div class="actions"><button type="button" class="secondary" id="trackerClear">Clear filters</button></div>
      </div>
      <div id="trackerCounts" class="tracker-counts"></div>
      <div id="trackerBulk" class="tracker-bulk" hidden><b class="tracker-bulk-info" role="status"></b>
        <select id="bulkStatus" aria-label="New status for selected candidates">${statusOptions('', 'Choose new status')}</select>
        <input id="bulkRemarks" maxlength="5000" placeholder="Remarks (optional)" aria-label="Remarks for selected candidates">
        <button type="button" class="primary" id="bulkApply">Update selected</button>
        ${canSchedule() ? '<button type="button" class="secondary" id="bulkSchedule">Schedule interview</button>' : ''}</div>
      <div id="trackerTable"></div></div>`;
    const bind = (id, key, event) => document.getElementById(id)[event] = e => { filters[key] = e.target.value; draw(); };
    bind('trackerQ', 'q', 'oninput');
    [['trackerClient', 'client'], ['trackerJob', 'job'], ['trackerStatus', 'status'], ['trackerFrom', 'from'], ['trackerTo', 'to']].forEach(([id, key]) => bind(id, key, 'onchange'));
    document.getElementById('trackerClear').onclick = () => { Object.keys(filters).forEach(k => filters[k] = ''); window.tracker(); };
    const add = document.getElementById('trackerAdd');
    if (add) add.onclick = () => openAdd();
    const download = document.getElementById('trackerExport');
    if (download) download.onclick = () => {
      const query = new URLSearchParams();
      Object.entries({q: filters.q, job_id: filters.job, from_date: filters.from, to_date: filters.to,
        client: filters.client, status: filters.status, category: filters.category}).forEach(([k, v]) => v && query.set(k, v));
      window.location = '/api/tracker/export.xlsx?' + query;
    };
    document.getElementById('bulkApply').onclick = async event => {
      const status = document.getElementById('bulkStatus').value;
      if (!status) { alert('Choose the new status.'); return; }
      if (BOOKING.includes(status) && canSchedule()) { openSchedule(rows.filter(r => selected.has(r.job_candidate_id)), status); return; }
      if (!confirm(`Set ${selected.size} selected candidate(s) to "${status}"?`)) return;
      event.target.disabled = true;
      try {
        await api('/api/tracker/bulk-status', send('POST', {ids: [...selected], status, remarks: document.getElementById('bulkRemarks').value}));
        selected.clear();
        document.getElementById('bulkStatus').value = '';
        document.getElementById('bulkRemarks').value = '';
      } catch (err) { alert(err.message); }
      await reload();
    };
    draw();
  };

  // status is the one picked in the list; it is only saved alone if the user chooses not to book a time.
  async function openSchedule(list, status) {
    const names = list.map(r => r.candidate).join(', ');
    const defaults = await api('/api/ats/job/' + list[0].job_id).then(x => x.data).catch(() => ({}));
    const w = rememberWindow(makeWindow('Schedule Interview', 'TrackerSchedule' + list.map(r => r.job_candidate_id).join('-')));
    if (!w) return;
    const input = (name, label, value = '', more = '') => `<label class="field">${label}<input name="${name}" value="${h(value)}" ${more}></label>`;
    const pick = (name, label, items, value) => `<label class="field">${label}<select name="${name}">${[...new Set([...items, value])].map(x => `<option ${x === value ? 'selected' : ''}>${h(x)}</option>`).join('')}</select></label>`;
    w.body.innerHTML = `<form class="formgrid">
      <div class="field full"><b>${h(list[0].job_code)} — ${h(list[0].job)}</b><span class="muted">${list.length} candidate(s): ${h(names)}</span></div>
      ${input('scheduled_at', 'Date and time', defaults.interview_date ? `${defaults.interview_date}T${defaults.interview_time || '09:00'}` : '', 'type="datetime-local" required')}
      ${pick('round', 'Round', ['HR', 'Technical', 'Managerial', 'Client', 'Final'], defaults.interview_round || 'Interview')}
      ${pick('mode', 'Mode', ['Online', 'Offline', 'Phone'], {'In-person': 'Offline', Telephonic: 'Phone'}[defaults.interview_mode] || defaults.interview_mode || 'Online')}
      ${input('interviewer', 'Interviewer', [defaults.interviewer_name, defaults.interviewer_designation].filter(Boolean).join(' — '), 'maxlength="160"')}
      ${input('location', 'Venue', defaults.interview_location, 'maxlength="200"')}
      ${input('meeting_link', 'Meeting link', defaults.meeting_link, 'type="url" maxlength="500"')}
      <label class="field full">Remarks<textarea name="remarks" maxlength="5000"></textarea></label>
      <div class="actions full"><button class="primary">Schedule</button>${status ? '<button type="button" class="secondary" data-only>Change status only</button>' : ''}</div>
      <div class="field full danger-text" role="alert"></div></form>`;
    const form = w.body.querySelector('form');
    const save = async (button, url, body) => {
      button.disabled = true;
      try {
        await api(url, send('POST', body));
        selected.clear();
        w.win.close();
        await reload();
      } catch (err) { form.querySelector('[role="alert"]').textContent = err.message; button.disabled = false; }
    };
    const ids = list.map(r => r.job_candidate_id);
    form.onsubmit = event => {
      event.preventDefault();
      save(event.submitter || form.querySelector('.primary'), '/api/tracker/schedule', {...Object.fromEntries(new FormData(form)), ids});
    };
    const only = form.querySelector('[data-only]');
    if (only) only.onclick = () => save(only, '/api/tracker/bulk-status', {ids, status, remarks: form.elements.remarks.value});
  }

  async function openAdd(candidateId) {
    const [jobs, candidates] = await Promise.all([api('/api/jobs'), api('/api/candidates?limit=10000')]);
    const w = rememberWindow(makeWindow('Add Candidate to Job', 'TrackerAdd'));
    if (!w) return;
    w.body.innerHTML = `<form class="formgrid">
      <label class="field">Candidate<select name="candidate_id" required><option value="">Choose candidate</option>${candidates.map(c => `<option value="${c.id}" ${c.id === candidateId ? 'selected' : ''}>${h(c.name)} — ${h(c.candidate_code)}</option>`).join('')}</select></label>
      <label class="field">Job<select name="job_id" required><option value="">Choose job</option>${jobs.map(j => `<option value="${j.id}" ${String(j.id) === filters.job ? 'selected' : ''}>${h(j.job_code)} — ${h(j.title)}${j.client ? ' (' + h(j.client) + ')' : ''}</option>`).join('')}</select></label>
      <label class="field">Submission Status<select name="status">${statusOptions('Candidate Sourced')}</select></label>
      <label class="field">Location<select name="location">${choiceOptions('', choices.locations, "Candidate's city")}</select></label>
      <label class="field">HR Name<select name="hr_name"></select></label>
      <label class="field full">Remarks<textarea name="remarks" maxlength="5000"></textarea></label>
      <div class="actions full"><button class="primary">Add to Tracker</button></div><div class="field full danger-text" role="alert"></div></form>`;
    const form = w.body.querySelector('form');
    const fillHr = () => { form.elements.hr_name.innerHTML = choiceOptions('', hrNames(Number(form.elements.job_id.value)), "Job's HR owner"); };
    fillHr();
    form.elements.job_id.addEventListener('change', fillHr);
    for (const [name, label] of [['location', 'Location'], ['hr_name', 'HR name']]) {
      form.elements[name].addEventListener('change', event => { if (picked(event.target, label) === null) event.target.value = ''; });
    }
    form.onsubmit = async event => {
      event.preventDefault();
      const body = Object.fromEntries(new FormData(event.target));
      body.candidate_id = Number(body.candidate_id);
      body.job_id = Number(body.job_id);
      event.submitter.disabled = true;
      try { await api('/api/tracker/submissions', send('POST', body)); w.win.close(); await reload(); }
      catch (err) { w.body.querySelector('[role="alert"]').textContent = err.message; event.submitter.disabled = false; }
    };
  }

  const when = value => value ? new Date(value).toLocaleString() : '';
  const table = (heads, data, empty) => data.length
    ? `<div class="table-wrap"><table><thead><tr>${heads.map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>${data.map(r => `<tr>${r.map(x => `<td>${h(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
    : `<p class="muted">${empty}</p>`;

  async function openHistory(cid) {
    const w = rememberWindow(makeWindow('Candidate History', 'TrackerHistory' + cid));
    if (!w) return;
    const render = async () => {
      const data = await api(`/api/tracker/candidates/${cid}/history`), c = data.candidate;
      const details = [['Candidate ID', c.candidate_code], ['Phone', c.phone], ['Email', c.email], ['City', c.city], ['State', c.state],
        ['Preferred Location', c.preferred_location], ['Current Company', c.company], ['Designation', c.designation],
        ['Experience (Years)', c.experience], ['Relevant Experience', c.relevant_experience], ['Current CTC', c.current_ctc],
        ['Expected CTC', c.expected_ctc], ['Notice Period (Days)', c.notice_period], ['Source', c.source], ['Recruiters', (c.recruiters || []).join(', ')],
        ['Skills / Tags', c.tags], ['Remarks', c.remarks], ['Created By', c.created_by]];
      w.body.innerHTML = `<div class="card"><div class="toolbar"><h2>${h(c.name)}</h2><div class="actions">${cvLink(cid, c.has_cv)}
          <button type="button" class="secondary" data-profile>Open full profile</button></div></div>
          <div class="grid tracker-details">${details.map(([label, value]) => `<div class="mini-card"><span>${label}</span><b>${h(value ?? '') || '—'}</b></div>`).join('')}</div></div>
        <h3>Job submissions (${data.submissions.length})</h3>
        ${data.submissions.map(s => `<div class="card">
          <h3>${h(s.client || 'No client')} — ${s.job_code ? h(s.job_code) + ' — ' : ''}${h(s.job)}</h3>
          <p><span class="tracker-chip ${classes[categoryOf(s.status)]}">${h(s.status)}</span>
            ${s.removed ? '<span class="muted">This job entry was removed; its history is kept.</span>'
              : `<span class="muted">Submitted ${h(s.submitted_on)} · Recruiter: ${h(s.recruiter || '—')} · HR: ${h(s.hr_name || '—')} · Location: ${h(s.location || '—')}</span>`}</p>
          <h4>Status history</h4>
          ${table(['Date and time', 'Previous status', 'New status', 'Remarks', 'Changed by'], s.history.map(e => [when(e.at), e.old, e.new, e.remarks, e.by]), 'No changes recorded.')}
          ${s.interviews.length ? '<h4>Interviews</h4>' + table(['Round', 'Scheduled', 'Status', 'Interviewer', 'Feedback'], s.interviews.map(i => [i.round, when(i.scheduled_at), i.status, i.interviewer, i.feedback]), '') : ''}
          ${s.offers.length ? '<h4>Offers</h4>' + table(['Status', 'Joining date'], s.offers.map(o => [o.status, o.joining_date]), '') : ''}
          ${s.placements.length ? '<h4>Placements</h4>' + table(['Joining date', 'Replacement status'], s.placements.map(p => [p.joining_date, p.status]), '') : ''}
          ${!s.removed && hasPerm('jobs.edit') ? `<form class="tracker-remark" data-id="${s.job_candidate_id}"><input required maxlength="5000" placeholder="Add a remark without changing status" aria-label="New remark"><button class="secondary">Add remark</button></form>` : ''}
        </div>`).join('') || '<div class="card muted">This candidate has not been added to any job yet.</div>'}`;
      w.body.querySelector('[data-profile]').onclick = () => viewCandidate(cid);
      w.body.querySelectorAll('.tracker-remark').forEach(form => form.onsubmit = async event => {
        event.preventDefault();
        try { await api('/api/tracker/submissions/' + form.dataset.id, send('PUT', {remarks: form.querySelector('input').value})); await render(); await reload(); }
        catch (err) { alert(err.message); }
      });
    };
    try { await render(); } catch (err) { w.body.innerHTML = `<div class="card danger-text">${h(err.message)}</div>`; }
  }

  async function summaryCard(selector) {
    const data = await api('/api/tracker/summary');
    const root = document.getElementById('content');
    if (!root || root.querySelector('#trackerSummary') || currentPage !== selector) return;
    root.insertAdjacentHTML('beforeend', `<div class="card" id="trackerSummary"><h3>Submission Status Summary</h3>
      <div class="tracker-counts">${Object.entries(data.categories).map(([c, n]) => `<span class="tracker-chip ${classes[c]}">${h(c)} <b>${n}</b></span>`).join('')}</div>
      ${selector === 'reports' ? table(['Submission Status', 'Category', 'Count'], data.statuses.map(s => [s.status, s.category, s.count]), 'No submissions yet.') : ''}</div>`);
  }
  for (const page of ['dashboard', 'reports']) {
    const original = window[page];
    window[page] = async function () {
      await original();
      // The tracker no longer lists unsubmitted job matches, so this old shortcut has nowhere to go.
      document.querySelectorAll('#content .kpi-grid .card').forEach(card => { if (card.textContent.includes('Interview Not Scheduled')) card.remove(); });
      await summaryCard(page).catch(console.error);
    };
  }
  pages.tracker = ['Candidate Tracker', 'Candidate submissions, statuses and history'];
})();
