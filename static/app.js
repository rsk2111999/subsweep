let allSubscriptions = [];
let activeFilter = 'all';

async function startScan() {
  show('scan-loading');
  hide('scan-prompt');
  hide('results');

  try {
    const res = await fetch('/api/scan');
    const data = await res.json();

    if (!res.ok || data.error) {
      showToast(data.error || 'Scan failed. Please try again.', 'error');
      show('scan-prompt');
      hide('scan-loading');
      return;
    }

    allSubscriptions = data.subscriptions;
    renderResults();
  } catch (e) {
    showToast('Network error. Please try again.', 'error');
    show('scan-prompt');
    hide('scan-loading');
  }
}

function renderResults() {
  hide('scan-loading');
  hide('scan-prompt');
  show('results');

  const total = allSubscriptions.length;
  document.getElementById('results-summary').textContent =
    `Found ${total} sender${total !== 1 ? 's' : ''} matching subscription patterns.`;

  renderList();
}

function renderList() {
  const query = document.getElementById('search-input').value.toLowerCase();

  let filtered = allSubscriptions.filter(sub => {
    const matchesSearch =
      !query ||
      sub.name.toLowerCase().includes(query) ||
      sub.domain.toLowerCase().includes(query);

    const matchesFilter =
      activeFilter === 'all' ||
      (activeFilter === 'one_click' && sub.can_one_click) ||
      (activeFilter === 'pending' && !sub._done);

    return matchesSearch && matchesFilter;
  });

  const list = document.getElementById('subscription-list');

  if (filtered.length === 0) {
    list.innerHTML = `
      <div class="empty-state">
        <h3>No results</h3>
        <p>Try a different search or filter.</p>
      </div>`;
    return;
  }

  list.innerHTML = filtered.map(sub => buildCard(sub)).join('');
}

function buildCard(sub) {
  const initial = (sub.name || sub.domain)[0].toUpperCase();
  const badge = sub.can_one_click
    ? '<span class="badge badge-one-click">⚡ One-click</span>'
    : sub.unsubscribe_mailto
    ? '<span class="badge badge-email">✉ Email</span>'
    : sub.unsubscribe_url
    ? '<span class="badge badge-manual">🔗 Manual</span>'
    : '';

  const doneBadge = sub._done ? '<span class="badge badge-done">✓ Done</span>' : '';
  const cardClass = sub._done ? 'sub-card unsubscribed' : 'sub-card';

  const actionBtn = sub._done
    ? `<button class="btn btn-sm btn-ghost" disabled>Unsubscribed</button>`
    : `<button class="btn btn-sm btn-danger" onclick="unsubscribe('${sub.id}', this)">Unsubscribe</button>`;

  const emailCount = sub.email_count === 1 ? '1 email' : `${sub.email_count} emails`;
  const date = sub.last_email_date ? formatDate(sub.last_email_date) : '';

  return `
    <div class="${cardClass}" id="card-${sub.id}">
      <div class="sub-avatar">${initial}</div>
      <div class="sub-info">
        <div class="sub-name">${escapeHtml(sub.name)}</div>
        <div class="sub-meta">${escapeHtml(sub.domain)} · ${emailCount}${date ? ' · Last: ' + date : ''}</div>
      </div>
      <div class="sub-badges">${badge}${doneBadge}</div>
      <div class="sub-action">${actionBtn}</div>
    </div>`;
}

async function unsubscribe(id, btn) {
  btn.disabled = true;
  btn.textContent = 'Working…';

  try {
    const res = await fetch(`/api/unsubscribe/${id}`, { method: 'POST' });
    const data = await res.json();

    const sub = allSubscriptions.find(s => s.id === id);

    if (data.status === 'success') {
      if (sub) sub._done = true;
      showToast(`Unsubscribed from ${sub?.name || id}`, 'success');
      renderList();
    } else if (data.status === 'manual') {
      showToast(`Open this link to unsubscribe: ${data.url}`, 'manual');
      window.open(data.url, '_blank');
      btn.textContent = 'Unsubscribe';
      btn.disabled = false;
    } else {
      showToast(data.message || 'Something went wrong.', 'error');
      btn.textContent = 'Unsubscribe';
      btn.disabled = false;
    }
  } catch (e) {
    showToast('Network error. Please try again.', 'error');
    btn.textContent = 'Unsubscribe';
    btn.disabled = false;
  }
}

function filterSubscriptions() {
  renderList();
}

function setFilter(filter, el) {
  activeFilter = filter;
  document.querySelectorAll('.filter-tab').forEach(t => t.classList.remove('active'));
  el.classList.add('active');
  renderList();
}

function showToast(message, type = 'info') {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.className = `toast toast-${type}`;
  toast.classList.remove('hidden');
  setTimeout(() => toast.classList.add('hidden'), 5000);
}

function show(id) { document.getElementById(id).classList.remove('hidden'); }
function hide(id) { document.getElementById(id).classList.add('hidden'); }

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatDate(dateStr) {
  try {
    return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  } catch { return ''; }
}
