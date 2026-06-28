const API = (window.__API_URL__ || '') + '/api/v1';
let token = window.__API_KEY__;

async function api(path, opts = {}) {
  try {
    const res = await fetch(API + path, {
      headers: { 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', ...opts.headers },
      ...opts,
    });
    if (res.status === 204) return null;
    if (res.status === 401) { console.error('API auth error'); return []; }
    if (!res.ok) return [];
    return res.json();
  } catch(e) {
    console.error('API error:', e);
    return [];
  }
}

function sevClass(s) { return (s || 'low').toLowerCase(); }
function statusClass(s) { return (s || 'new').toLowerCase().replace(/\s+/g, '_'); }
function esc(s) { const d = document.createElement('div'); d.textContent = s || ''; return d.innerHTML; }

function renderTime(ts) {
  if (!ts) return '-';
  try { return new Date(ts).toLocaleString('pt-BR', { timeZone: 'America/Porto_Velho' }); }
  catch(e) { return ts; }
}

function renderTimeAgo(ts) {
  if (!ts) return '';
  const diff = Date.now() - new Date(ts).getTime();
  const s = Math.floor(diff / 1000);
  if (s < 60) return 'agora';
  if (s < 3600) return `${Math.floor(s/60)}m atrás`;
  if (s < 86400) return `${Math.floor(s/3600)}h atrás`;
  return `${Math.floor(s/86400)}d atrás`;
}

function setLastUpdate() {
  document.getElementById('lastUpdate').textContent = 'Atualizado: ' + new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Porto_Velho' });
}

// Navigation
document.querySelectorAll('.nav-item').forEach(el => {
  el.addEventListener('click', e => {
    e.preventDefault();
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    el.classList.add('active');
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    const view = document.getElementById('view-' + el.dataset.view);
    if (view) view.classList.add('active');
    document.getElementById('viewTitle').textContent = el.textContent.trim();
    loadCurrentView();
  });
});

function loadCurrentView() {
  const active = document.querySelector('.nav-item.active');
  if (active) loadView(active.dataset.view);
}

function loadView(name) {
  if (name === 'overview') loadOverview();
  else if (name === 'alerts') loadAlerts();
  else if (name === 'timeline') loadTimeline();
  else if (name === 'hosts') loadHosts();
  else if (name === 'rules') loadRules();
  else if (name === 'agents') loadAgents();
  else if (name === 'health') loadHealth();
}

// Badge
async function updateBadge() {
  const alerts = await api('/alerts');
  const newCount = alerts.filter(a => a.status === 'new' || a.status === 'pending_approval').length;
  const badge = document.getElementById('alertBadge');
  if (newCount > 0) { badge.textContent = newCount; badge.style.display = 'inline'; }
  else { badge.style.display = 'none'; }
}

// Overview
async function loadOverview() {
  const alerts = await api('/alerts');
  const stats = { critical: 0, high: 0, medium: 0, low: 0, total: 0, mitigated: 0, pending: 0 };
  alerts.forEach(a => {
    stats.total++;
    const s = sevClass(a.severity);
    if (stats[s] !== undefined) stats[s]++;
    if (a.status === 'mitigated') stats.mitigated++;
    if (a.status === 'new' || a.status === 'pending_approval') stats.pending++;
  });
  document.getElementById('statCritical').textContent = stats.critical;
  document.getElementById('statHigh').textContent = stats.high;
  document.getElementById('statMedium').textContent = stats.medium;
  document.getElementById('statLow').textContent = stats.low;
  document.getElementById('statTotal').textContent = stats.total;
  document.getElementById('statMitigated').textContent = stats.mitigated;
  document.getElementById('statPending').textContent = stats.pending;

  const recent = alerts.slice(-10).reverse();
  const tbody = document.querySelector('#recentTable tbody');
  tbody.innerHTML = recent.map(a => `<tr class="clickable" onclick="showAlert('${a.alert_id}')">
    <td>${esc(a.rule_name)}</td>
    <td><span class="badge ${sevClass(a.severity)}">${esc(a.severity)}</span></td>
    <td>${esc((a.host||{}).ip||'-')}</td>
    <td><span class="badge ${statusClass(a.status)}">${esc(a.status)}</span></td>
    <td>${renderTime(a.timestamp)}</td>
  </tr>`).join('') || '<tr><td colspan="5" class="empty-state"><div class="msg">Nenhum alerta</div></td></tr>';
  setLastUpdate();
}

// Alerts
async function loadAlerts() {
  const sev = document.getElementById('filterSeverity').value;
  const st = document.getElementById('filterStatus').value;
  const ip = document.getElementById('filterIP').value.toLowerCase();
  let alerts = await api('/alerts');

  if (sev) alerts = alerts.filter(a => sevClass(a.severity) === sev);
  if (st) alerts = alerts.filter(a => (a.status||'') === st);
  if (ip) alerts = alerts.filter(a => ((a.host||{}).ip||'').includes(ip) || ((a.host||{}).hostname||'').includes(ip));

  document.getElementById('alertCount').textContent = alerts.length + ' alertas';

  const tbody = document.querySelector('#alertsTable tbody');
  tbody.innerHTML = alerts.slice().reverse().map(a => `<tr class="clickable" onclick="showAlert('${a.alert_id}')">
    <td>${esc(a.rule_name)}</td>
    <td><span class="badge ${sevClass(a.severity)}">${esc(a.severity)}</span></td>
    <td><span class="badge ${esc(a.source||'sigma')}">${esc(a.source||'sigma')}</span></td>
    <td>${esc((a.host||{}).ip||'-')}</td>
    <td>${esc((a.host||{}).hostname||'-')}</td>
    <td><span class="badge ${statusClass(a.status)}">${esc(a.status)}</span></td>
    <td>${renderTime(a.timestamp)}</td>
    <td onclick="event.stopPropagation()">${actionButtons(a)}</td>
  </tr>`).join('') || '<tr><td colspan="8" class="empty-state"><div class="msg">Nenhum alerta encontrado</div></td></tr>';
  setLastUpdate();
}

function actionButtons(a) {
  if (a.status === 'mitigated') return '<span style="color:var(--mitigated)">&#10003;</span>';
  const ack = a.status === 'new' ? `<button class="btn btn-ack btn-sm" onclick="doAction('${a.alert_id}','acknowledge')">Reconhecer</button> ` : '';
  const appr = a.status === 'pending_approval' ? `<button class="btn btn-appr btn-sm" onclick="doAction('${a.alert_id}','approve_block')">Aprovar</button> ` : '';
  const mit = a.status !== 'mitigated' ? `<button class="btn btn-mit btn-sm" onclick="doAction('${a.alert_id}','mitigate')">Mitigar</button> ` : '';
  const dismiss = a.status === 'new' ? `<button class="btn btn-dismiss btn-sm" onclick="doAction('${a.alert_id}','dismiss')">Ignorar</button>` : '';
  return ack + appr + mit + dismiss;
}

async function doAction(id, action) {
  await api(`/alerts/${id}/action`, {
    method: 'POST',
    body: JSON.stringify({ action, approved_by: 'analista' }),
  });
  loadAlerts();
  updateBadge();
}

// Alert Detail Modal
async function showAlert(id) {
  const alert = await api(`/alerts/${id}`);
  if (!alert) return;
  document.getElementById('modalTitle').textContent = alert.rule_name || 'Detalhe do Alerta';
  const h = alert.host || {};
  const iocs = (alert.iocs || []).map(v => esc(v)).join('\n') || '-';
  document.getElementById('modalBody').innerHTML = `
    <div class="field"><div class="field-label">ID</div><div class="field-value code">${esc(alert.alert_id)}</div></div>
    <div class="field"><div class="field-label">Regra</div><div class="field-value">${esc(alert.rule_name)}</div></div>
    <div class="field"><div class="field-label">Severidade</div><div class="field-value"><span class="badge ${sevClass(alert.severity)}">${esc(alert.severity)}</span></div></div>
    <div class="field"><div class="field-label">Fonte</div><div class="field-value"><span class="badge ${esc(alert.source||'sigma')}">${esc(alert.source||'sigma')}</span></div></div>
    <div class="field"><div class="field-label">Status</div><div class="field-value"><span class="badge ${statusClass(alert.status)}">${esc(alert.status)}</span></div></div>
    <div class="field"><div class="field-label">Data/Hora</div><div class="field-value">${renderTime(alert.timestamp)} (${renderTimeAgo(alert.timestamp)})</div></div>
    <div class="field"><div class="field-label">Hostname</div><div class="field-value">${esc(h.hostname||'-')}</div></div>
    <div class="field"><div class="field-label">IP</div><div class="field-value">${esc(h.ip||'-')}</div></div>
    <div class="field"><div class="field-label">IOCs</div><div class="field-value code">${iocs}</div></div>
  `;
  document.getElementById('alertModal').classList.add('active');
}

function closeModal() {
  document.getElementById('alertModal').classList.remove('active');
}
document.getElementById('alertModal').addEventListener('click', e => { if (e.target === e.currentTarget) closeModal(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModal(); });

// Timeline
async function loadTimeline() {
  const sev = document.getElementById('tlSeverity').value;
  let alerts = await api('/alerts');
  if (sev) alerts = alerts.filter(a => sevClass(a.severity) === sev);
  alerts.sort((a,b) => (a.timestamp||'').localeCompare(b.timestamp||''));
  document.getElementById('tlCount').textContent = alerts.length + ' eventos';
  const list = document.getElementById('timelineList');
  list.innerHTML = alerts.map(a => `<li class="timeline-item">
    <div class="timeline-dot ${sevClass(a.severity)}"></div>
    <div class="timeline-time">${renderTime(a.timestamp)} (${renderTimeAgo(a.timestamp)})</div>
    <div class="timeline-title"><strong>${esc(a.rule_name)}</strong> <span class="badge ${sevClass(a.severity)}">${esc(a.severity)}</span> <span class="badge ${statusClass(a.status)}">${esc(a.status)}</span></div>
    <div class="timeline-detail">${esc((a.host||{}).hostname||'?')} / ${esc((a.host||{}).ip||'?')} — ${esc(a.source||'sigma')}</div>
  </li>`).join('') || '<div class="empty-state"><div class="icon">&#9776;</div><div class="msg">Nenhum evento</div></div>';
  setLastUpdate();
}

// Hosts
async function loadHosts() {
  const alerts = await api('/alerts');
  const hosts = {};
  alerts.forEach(a => {
    const key = (a.host||{}).ip || 'unknown';
    if (!hosts[key]) hosts[key] = { ip: key, hostname: (a.host||{}).hostname||'?', count: 0, last: a.timestamp, severities: {} };
    hosts[key].count++;
    const s = sevClass(a.severity);
    hosts[key].severities[s] = (hosts[key].severities[s]||0) + 1;
    if (a.timestamp > hosts[key].last) hosts[key].last = a.timestamp;
  });
  const tbody = document.querySelector('#hostsTable tbody');
  tbody.innerHTML = Object.values(hosts).sort((a,b) => b.count - a.count).map(h => `<tr>
    <td><strong>${esc(h.hostname)}</strong></td>
    <td>${esc(h.ip)}</td>
    <td><strong>${h.count}</strong> ${(h.severities.critical||0)>0 ? `<span class="badge critical">${h.severities.critical||0}</span>` : ''}</td>
    <td>${renderTime(h.last)} (${renderTimeAgo(h.last)})</td>
  </tr>`).join('') || '<tr><td colspan="4" class="empty-state"><div class="msg">Nenhum host</div></td></tr>';
  setLastUpdate();
}

// Rules
async function loadRules() {
  const alerts = await api('/alerts');
  const rules = {};
  alerts.forEach(a => {
    if (!rules[a.rule_name]) rules[a.rule_name] = { name: a.rule_name, severity: a.severity, source: a.source||'sigma', count: 0, last: a.timestamp };
    rules[a.rule_name].count++;
    if (a.timestamp > rules[a.rule_name].last) rules[a.rule_name].last = a.timestamp;
  });
  const tbody = document.querySelector('#rulesTable tbody');
  tbody.innerHTML = Object.values(rules).sort((a,b) => b.count - a.count).map(r => `<tr>
    <td>${esc(r.name)}</td>
    <td><span class="badge ${sevClass(r.severity)}">${esc(r.severity)}</span></td>
    <td><span class="badge ${esc(r.source)}">${esc(r.source)}</span></td>
    <td><strong>${r.count}</strong></td>
  </tr>`).join('') || '<tr><td colspan="4" class="empty-state"><div class="msg">Nenhuma regra disparou ainda</div></td></tr>';
  setLastUpdate();
}

// Health
async function loadHealth() {
  const alerts = await api('/alerts');
  const newCount = alerts.filter(a => a.status === 'new' || a.status === 'pending_approval').length;
  const mitigatedCount = alerts.filter(a => a.status === 'mitigated').length;
  document.getElementById('hAlertCount').textContent = alerts.length;
  document.getElementById('hNewCount').textContent = newCount;
  document.getElementById('hMitigatedCount').textContent = mitigatedCount;
  document.getElementById('subtitle').textContent = alerts.length + ' alertas totais';
  setLastUpdate();
}

// Agents
async function loadAgents() {
  const agents = await api('/agents');
  document.getElementById('agentTotal').textContent = agents.length;
  const approved = agents.filter(a => a.status === 'approved').length;
  const pending = agents.filter(a => a.status === 'pending').length;
  const blocked = agents.filter(a => a.status === 'blocked').length;
  document.getElementById('agentApproved').textContent = approved;
  document.getElementById('agentPending').textContent = pending;
  document.getElementById('agentBlocked').textContent = blocked;
  const tbody = document.querySelector('#agentsTable tbody');
  tbody.innerHTML = agents.map(a => `<tr>
    <td class="code">${esc(a.agent_id)}</td>
    <td><strong>${esc(a.hostname)}</strong></td>
    <td>${esc(a.ip)}</td>
    <td><span class="badge ${statusClass(a.status)}">${esc(a.status)}</span></td>
    <td>${esc(a.version||'-')}</td>
    <td>${renderTime(a.created_at)}</td>
    <td>${a.last_seen ? renderTime(a.last_seen)+' ('+renderTimeAgo(a.last_seen)+')' : '-'}</td>
    <td>${a.status === 'pending' ? `<button class="btn btn-appr btn-sm" onclick="approveAgent('${a.agent_id}')">Aprovar</button>` : ''}</td>
  </tr>`).join('') || '<tr><td colspan="8" class="empty-state"><div class="msg">Nenhum agente registrado</div></td></tr>';
  setLastUpdate();
}

async function approveAgent(id) {
  if (!confirm(`Aprovar agente ${id}?`)) return;
  await api('/agents/'+id+'/approve', { method: 'PUT' });
  loadAgents();
}

async function registerAgent() {
  const hostname = prompt('Hostname do agente:');
  if (!hostname) return;
  const ip = prompt('IP do agente:');
  await api('/agents/register', { method: 'POST', body: JSON.stringify({ hostname, ip, version: '2.0.0' }) });
  loadAgents();
}

// Clock
function updateClock() {
  document.getElementById('clock').textContent = new Date().toLocaleString('pt-BR', { timeZone: 'America/Porto_Velho' });
}
setInterval(updateClock, 1000);
updateClock();

// Auto-refresh
setInterval(() => { updateBadge(); loadCurrentView(); }, 15000);

// Initial load
updateBadge();
loadCurrentView();
