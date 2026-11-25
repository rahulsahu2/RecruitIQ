/* RecruitIQ live-interface enhancements. */
(() => {
  'use strict';
  const esc = value => String(value ?? '').replace(/[<>&"]/g, ch => ({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[ch]));
  const content = () => document.getElementById('content');

  function installStyle() {
    if (document.getElementById('rqi-live-style')) return;
    const style = document.createElement('style');
    style.id = 'rqi-live-style';
    style.textContent = '.rqi-help{margin-left:8px}.rqi-sortable{cursor:pointer;user-select:none}.rqi-sortable:after{content:" ↕";color:#94a3b8}.rqi-audit-table{width:100%;border-collapse:collapse;margin:8px 0}.rqi-audit-table th,.rqi-audit-table td{padding:8px;border:1px solid #e5e7eb;text-align:left;vertical-align:top;word-break:break-word}.rqi-audit-table th{background:#f8fafc}.rqi-help-card{max-width:960px}.rqi-help-card h3{margin-top:20px}.rqi-dashboard-link{cursor:pointer;outline:2px solid transparent}.rqi-dashboard-link:hover,.rqi-dashboard-link:focus{outline-color:#2563eb;box-shadow:0 2px 8px rgba(37,99,235,.18)}';
    document.head.append(style);
  }

  function removeDuplicateFollowups() {
    const existing = document.querySelector('aside nav button[data-page="followups"]');
    const extra = document.getElementById('rqi-followups-nav');
    if (existing && extra) extra.remove();
  }

  function sortTables() {
    document.querySelectorAll('#content table').forEach(table => {
      if (table.dataset.rqiSortable || !table.tBodies.length) return;
      table.dataset.rqiSortable = '1';
      table.querySelectorAll('thead th').forEach((header, index) => {
        if (header.querySelector('input,select,button')) return;
        header.classList.add('rqi-sortable');
        let ascending = true;
        header.addEventListener('click', () => {
          const rows = [...table.tBodies[0].rows];
          rows.sort((a,b) => {
            const av = a.cells[index]?.innerText.trim() || '', bv = b.cells[index]?.innerText.trim() || '';
            const ad = Date.parse(av), bd = Date.parse(bv);
            const result = !Number.isNaN(ad) && !Number.isNaN(bd) ? ad - bd : av.localeCompare(bv, undefined, {numeric:true});
            return ascending ? result : -result;
          });
          ascending = !ascending; rows.forEach(row => table.tBodies[0].append(row));
        });
      });
    });
  }

  function linkEligibilityCard() {
    document.querySelectorAll('#content .card').forEach(card => {
      const label = [...card.querySelectorAll('span')].some(span => span.innerText.trim() === 'Eligible — Interview Not Scheduled');
      if (!label || card.dataset.rqiTrackerLink) return;
      card.dataset.rqiTrackerLink = '1'; card.classList.add('rqi-dashboard-link'); card.tabIndex = 0;
      card.title = 'Open Candidate Tracker';
      const open = () => window.showPage?.('tracker');
      card.addEventListener('click', open);
      card.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); open(); } });
    });
  }

  function renderAuditTables() {
    const root = content();
    if (!root || !/audit/i.test(document.getElementById('title')?.textContent || '')) return;
    root.querySelectorAll('pre,code').forEach(node => {
      if (node.dataset.rqiAudit || !node.textContent.trim().startsWith('{')) return;
      try {
        const data = JSON.parse(node.textContent); if (!data || typeof data !== 'object') return;
        const table = document.createElement('table'); table.className = 'rqi-audit-table'; table.dataset.rqiAudit = '1';
        table.innerHTML = '<tbody>' + Object.entries(data).map(([key,value]) => '<tr><th>' + esc(key.replace(/_/g,' ')) + '</th><td>' + esc(typeof value === 'object' ? JSON.stringify(value) : value) + '</td></tr>').join('') + '</tbody>';
        node.replaceWith(table);
      } catch (_) {}
    });
  }

  function installHelp() {
    const header = document.querySelector('header .header-actions');
    if (!header || document.getElementById('rqi-help')) return;
    const button = document.createElement('button'); button.id = 'rqi-help'; button.className = 'secondary rqi-help'; button.type = 'button'; button.textContent = '? Help';
    button.addEventListener('click', () => {
      const root = content(); if (!root) return;
      document.getElementById('title').textContent = 'Help'; document.getElementById('subtitle').textContent = 'How to use RecruitIQ safely and consistently';
      root.innerHTML = '<div class="card rqi-help-card"><h2>RecruitIQ help</h2><h3>Candidate workflow</h3><p>Create or import a candidate, review the extracted details, add skills and qualifications, then save. Use Candidate Tracker to review partial and strong matches before submitting a candidate.</p><h3>Jobs, tracker and interviews</h3><p>A Job is an open requirement. An Offer is a proposed employment package after selection. Schedule interviews only after choosing the relevant job. Record outcomes as Scheduled, Confirmed, Feedback Pending, Completed, Qualified, On Hold, Selected, Rejected, No Show, Cancelled, or Withdrawn.</p><h3>Follow-ups, tasks and communications</h3><p>Use Follow-ups for dated next actions. Use Tasks for work assigned to recruiters. Review recipients and message content before sending any communication.</p><h3>Documents and resume import</h3><p>Resume extraction creates a draft: always review name, contact details, skills and education before saving because CV layouts vary.</p><h3>Administration and safety</h3><p>Administrators manage users, roles, templates and settings. Deleting records is permanent; always confirm the correct record.</p></div>';
    });
    header.insertBefore(button, header.firstChild);
  }

  function refresh() { installStyle(); removeDuplicateFollowups(); installHelp(); sortTables(); linkEligibilityCard(); renderAuditTables(); }
  const observer = new MutationObserver(refresh);
  document.addEventListener('DOMContentLoaded', () => { refresh(); observer.observe(document.documentElement, {childList:true,subtree:true}); });
  if (document.readyState !== 'loading') { refresh(); observer.observe(document.documentElement, {childList:true,subtree:true}); }
})();

/* Link the short in-app help summary to the maintained full operating guide. */
document.addEventListener('click', event => {
  if (!event.target.closest('#rqi-help')) return;
  setTimeout(() => {
    const card = document.querySelector('#content .rqi-help-card');
    if (!card || card.querySelector('#rqi-full-guide')) return;
    const action = document.createElement('div'); action.className = 'actions'; action.style.marginTop = '18px';
    action.innerHTML = '<a id="rqi-full-guide" class="primary" href="/user-guide/view" target="_blank" rel="noopener">Open Complete Illustrated Guide</a> <a class="secondary" href="/user-guide/package">Download Offline Package</a>';
    card.append(action);
  }, 0);
});

/* A visible, non-technical entry point for the full operating manual. */
window.userguide = function userguide() {
  const root = document.getElementById('content');
  if (!root) return;
  root.innerHTML = `
    <div class="card rqi-help-card">
      <div class="toolbar"><div><h2>RecruitIQ Help & User Manual</h2><p class="muted">The expanded illustrated guide includes 102 screenshots across 30 sections: new and edit forms, lower input sections, candidate skills and academics, job/client postings, import preview and batch history, settings and administration. Includes field guidance, save checks and documented limitations. Revised 13 October 2026.</p></div><div class="actions"><a class="primary" href="/user-guide/view" target="_blank" rel="noopener">Open Complete Illustrated Guide</a><a class="secondary" href="/user-guide/package">Download Offline Package</a></div></div>
      <h3>Recommended daily workflow</h3>
      <ol><li>Create or import the candidate; review all extracted details.</li><li>Create/check the client and open job requirement.</li><li>Use Candidate Tracker to review the match, gaps and submission stage.</li><li>Schedule and record interviews against the correct candidate/job/company.</li><li>Track offer, joining, placement, tasks and follow-ups.</li></ol>
    </div>
    <div class="grid">
      ${[
        ['Candidates','Create, import, search, filter and maintain candidate profiles. Skills drive matching; documents and follow-ups stay linked to the profile.','candidates'],
        ['Clients & Job Requirements','Create the company and contact, then define the open requirement and required skills.','jobs'],
        ['Candidate Tracker','Review each candidate-job pair, match percentage, missing skills, submission stage and interview state.','tracker'],
        ['Interviews, Offers & Placements','Schedule appointment rounds, record outcome, then track offer, joining and placement work.','interviews'],
        ['Tasks & Follow-ups','Assign work to a recruiter, set due date/time and record a completion outcome.','tasks'],
        ['Documents & Resume Import','Upload authorised files or import a PDF/DOCX resume, then review every extracted field before saving.','documents'],
        ['Alerts, Reports & Audit','Use alerts for deadlines, reports for operational insight and audit history to understand changes.','alerts'],
        ['Settings & Administration','Administrators manage users, permissions, templates, integrations, automation, backup and organisation options.','admin']
      ].map(([title,text,page]) => `<div class="card"><h3>${title}</h3><p>${text}</p><button class="secondary" type="button" onclick="showPage('${page}')">Open ${title}</button></div>`).join('')}
    </div>
    <div class="card rqi-help-card"><h3>Before you make a change</h3><p>Open the linked candidate, company and requirement first. A candidate may be considered for many jobs, so update the correct Candidate Tracker row. Use a status or completion note instead of deletion when history matters.</p></div>`;
};
if (typeof pages !== 'undefined' && typeof pagePermissions !== 'undefined') {
  pages.userguide = ['Help & User Manual', 'Screen-by-screen guidance and downloadable operating manual'];
  pagePermissions.userguide = 'dashboard.view';
}
