/* Reload the visible screen after any successful save, so nobody has to refresh the browser. */
(() => {
  'use strict';
  // Sign-in, previews and match flags change no list; the tracker reloads itself.
  const quiet = /^\/api\/(auth|tracker|export)\/|preview|candidate-selection/;
  // Screens that can reload just their results, keeping the filters: [loader, element it needs].
  const loaders = {candidates: ['loadCandidateResults', '#cf'], clients: ['loadClients', '#clientQ'], jobs: ['loadJobs', '#jobQ']};
  const filters = '#content .filters input:not([type=checkbox]):not([type=file]), #content .filters select, #content input[type=search]';
  const baseApi = window.api;
  let timer;

  async function reload() {
    if (!currentPage) return;
    const [loader, marker] = loaders[currentPage] || [];
    if (loader && document.querySelector(marker)) return window[loader]();
    const kept = [...document.querySelectorAll(filters)].filter(e => e.id).map(e => [e.id, e.value]);
    await window[currentPage]?.();
    kept.forEach(([id, value]) => {
      const e = document.getElementById(id);
      if (!e || e.value === value) return;
      e.value = value;
      e.dispatchEvent(new Event(e.tagName === 'SELECT' ? 'change' : 'input', {bubbles: true}));
    });
  }

  // Colleagues' changes: reload list screens quietly, never while someone is in the middle of something.
  const lists = ['dashboard', 'candidates', 'clients', 'jobs', 'tracker', 'interviews', 'offers', 'contracts', 'placements', 'tasks', 'followups'];
  let last = Date.now();
  async function refreshIfIdle(wait) {
    if (document.hidden || !lists.includes(currentPage) || Date.now() - last < wait) return;
    const busy = document.querySelector('.recruitiq-modal-backdrop, #content input[type=checkbox]:checked')
      || document.activeElement?.matches('input, select, textarea');
    if (busy) return;
    last = Date.now();
    const top = window.scrollY;
    await reload();
    window.scrollTo(0, top);
  }
  setInterval(() => refreshIfIdle(60000).catch(console.error), 15000);
  window.addEventListener('focus', () => refreshIfIdle(10000).catch(console.error));

  window.api = async function (url, options = {}) {
    const result = await baseApi(url, options);
    if ((options.method || 'GET').toUpperCase() !== 'GET' && !quiet.test(String(url))) {
      clearTimeout(timer);  // a bulk action makes many saves; reload once
      timer = setTimeout(() => reload().catch(console.error), 500);
    }
    return result;
  };
})();
