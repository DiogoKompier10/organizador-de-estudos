const API = '';
const state = { token: localStorage.getItem('token'), user: null, disciplines: [], selectedId: null };

const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

function toast(msg, error = false) {
  const el = $('#toast');
  el.textContent = msg;
  el.className = 'toast show' + (error ? ' error' : '');
  setTimeout(() => el.classList.remove('show'), 2800);
}

async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (opts.body && !(opts.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (state.token) headers['Authorization'] = `Bearer ${state.token}`;
  const res = await fetch(API + path, { ...opts, headers });
  if (res.status === 401) { logout(); throw new Error('Sessão expirada. Entre novamente.'); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || 'Erro na requisição');
  return data;
}

function showApp(loggedIn) {
  $('#auth-section').classList.toggle('hidden', loggedIn);
  $('#app-section').classList.toggle('hidden', !loggedIn);
  $('#user-bar').classList.toggle('hidden', !loggedIn);
  if (loggedIn && state.user) $('#user-name').textContent = state.user.name;
}

function logout() {
  state.token = null; state.user = null; state.disciplines = []; state.selectedId = null;
  localStorage.removeItem('token');
  showApp(false);
}

function statusLabel(s) {
  return { passed: 'Aprovado', failed: 'Reprovado', in_progress: 'Em curso', unreachable: 'Inatingível', no_assessments: 'Sem notas', invalid_weights: 'Pesos inválidos' }[s] || s;
}

function fmtDate(iso) {
  if (!iso) return '-';
  const [y, m, d] = iso.split('-');
  return `${d}/${m}/${y}`;
}

function renderDisciplines() {
  const list = $('#disciplines-list');
  if (!state.disciplines.length) {
    list.innerHTML = '<p style="color:var(--muted);font-size:.9rem;padding:8px 0;">Nenhuma disciplina ainda.</p>';
    return;
  }
  list.innerHTML = state.disciplines.map(d => `
    <button class="discipline-card ${d.id === state.selectedId ? 'active' : ''}" data-id="${d.id}">
      <div class="name">${esc(d.name)}</div>
      <div class="meta">
        <span>${d.current_average !== null ? `Média: ${d.current_average.toFixed(2)}` : 'Sem notas'}</span>
        <span class="badge ${d.status}">${statusLabel(d.status)}</span>
      </div>
    </button>
  `).join('');
  list.querySelectorAll('.discipline-card').forEach(btn => {
    btn.addEventListener('click', () => selectDiscipline(Number(btn.dataset.id)));
  });
}

function esc(s) { return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

async function loadDisciplines() {
  state.disciplines = await api('/disciplines');
  if (state.selectedId && !state.disciplines.find(d => d.id === state.selectedId)) state.selectedId = null;
  renderDisciplines();
  if (state.selectedId) await renderDetail(state.selectedId);
  else renderEmptyDetail();
}

function renderEmptyDetail() {
  $('#empty-detail').classList.remove('hidden');
  $('#discipline-detail').classList.add('hidden');
}

async function selectDiscipline(id) {
  state.selectedId = id;
  renderDisciplines();
  await renderDetail(id);
}

function statValue(label, value, cls = '') {
  return `<div class="stat"><div class="label">${label}</div><div class="value ${cls}">${value}</div></div>`;
}

async function renderDetail(id) {
  const d = await api(`/disciplines/${id}`);
  $('#empty-detail').classList.add('hidden');
  $('#discipline-detail').classList.remove('hidden');
  $('#detail-name').textContent = d.name;
  const s = d.summary;
  const avgCls = s.current_average === null ? '' : (s.current_average >= s.passing_grade ? 'good' : 'bad');
  let neededText = '-';
  let neededCls = '';
  if (s.needed_score_on_remaining !== null) {
    if (s.status === 'passed') { neededText = 'Já passou'; neededCls = 'good'; }
    else if (s.status === 'failed') { neededText = 'Reprovado'; neededCls = 'bad'; }
    else if (s.status === 'unreachable') { neededText = `${s.needed_score_on_remaining.toFixed(2)} (inat.)`; neededCls = 'bad'; }
    else { neededText = s.needed_score_on_remaining.toFixed(2); neededCls = s.needed_score_on_remaining > 7 ? 'warn' : ''; }
  }
  $('#detail-stats').innerHTML = [
    statValue('Média atual', s.current_average !== null ? s.current_average.toFixed(2) : '-', avgCls),
    statValue('Média para passar', s.passing_grade.toFixed(2)),
    statValue('Nota necessária', neededText, neededCls),
    statValue('Peso avaliado', `${s.graded_weight.toFixed(1)} / ${s.total_weight.toFixed(1)}%`),
  ].join('');

  const body = $('#assessments-body');
  if (!d.assessments.length) {
    body.innerHTML = '<tr><td colspan="5" style="color:var(--muted);padding:18px 8px;">Nenhuma avaliação cadastrada.</td></tr>';
  } else {
    body.innerHTML = d.assessments.map(a => `
      <tr>
        <td><strong>${esc(a.title)}</strong></td>
        <td>${fmtDate(a.exam_date)}</td>
        <td>${a.weight.toFixed(1)}%</td>
        <td>${a.score !== null ? a.score.toFixed(2) : '<span class="pill">Pendente</span>'}</td>
        <td class="row-actions">
          <button class="btn btn-ghost btn-small" data-edit="${a.id}">Editar</button>
          <button class="btn btn-danger btn-small" data-del="${a.id}">X</button>
        </td>
      </tr>
    `).join('');
    body.querySelectorAll('[data-edit]').forEach(b => b.addEventListener('click', () => startEditAssessment(d, Number(b.dataset.edit))));
    body.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', () => deleteAssessment(Number(b.dataset.del))));
  }
}

// Auth
$('#login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const msg = $('#auth-msg'); msg.textContent = ''; msg.className = 'msg';
  const fd = new FormData(e.target);
  const body = new URLSearchParams();
  body.set('username', fd.get('email'));
  body.set('password', fd.get('password'));
  try {
    const data = await api('/auth/login', { method: 'POST', body, headers: { 'Content-Type': 'application/x-www-form-urlencoded' } });
    state.token = data.access_token;
    localStorage.setItem('token', state.token);
    state.user = await api('/auth/me');
    showApp(true);
    await loadDisciplines();
    e.target.reset();
  } catch (err) { msg.textContent = err.message; }
});

$('#register-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const msg = $('#auth-msg'); msg.textContent = ''; msg.className = 'msg';
  const fd = new FormData(e.target);
  try {
    await api('/auth/register', { method: 'POST', body: JSON.stringify({ name: fd.get('name'), email: fd.get('email'), password: fd.get('password') }) });
    msg.textContent = 'Conta criada! Faça login.'; msg.classList.add('ok');
    e.target.reset();
    switchTab('login');
  } catch (err) { msg.textContent = err.message; }
});

function switchTab(tab) {
  $$('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === tab));
  $('#login-form').classList.toggle('hidden', tab !== 'login');
  $('#register-form').classList.toggle('hidden', tab !== 'register');
  $('#auth-msg').textContent = '';
}
$$('.tab').forEach(t => t.addEventListener('click', () => switchTab(t.dataset.tab)));
$('#logout-btn').addEventListener('click', logout);

// Disciplines
$('#new-discipline-btn').addEventListener('click', () => {
  const f = $('#discipline-form'); f.reset(); f.id.value = ''; f.classList.remove('hidden'); f.name.focus();
});
$('#cancel-discipline-btn').addEventListener('click', () => $('#discipline-form').classList.add('hidden'));
$('#edit-discipline-btn').addEventListener('click', () => {
  const d = state.disciplines.find(x => x.id === state.selectedId);
  if (!d) return;
  const f = $('#discipline-form');
  f.id.value = d.id; f.name.value = d.name; f.passing_grade.value = d.passing_grade;
  f.classList.remove('hidden'); f.name.focus();
});

$('#discipline-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = e.target;
  const payload = { name: f.name.value.trim(), passing_grade: parseFloat(f.passing_grade.value) };
  try {
    if (f.id.value) {
      await api(`/disciplines/${f.id.value}`, { method: 'PUT', body: JSON.stringify(payload) });
      toast('Disciplina atualizada.');
    } else {
      const created = await api('/disciplines', { method: 'POST', body: JSON.stringify(payload) });
      state.selectedId = created.id;
      toast('Disciplina criada.');
    }
    f.classList.add('hidden'); f.reset();
    await loadDisciplines();
  } catch (err) { toast(err.message, true); }
});

$('#delete-discipline-btn').addEventListener('click', async () => {
  if (!state.selectedId || !confirm('Excluir esta disciplina e todas as avaliações?')) return;
  try {
    await api(`/disciplines/${state.selectedId}`, { method: 'DELETE' });
    toast('Disciplina excluída.');
    state.selectedId = null;
    await loadDisciplines();
  } catch (err) { toast(err.message, true); }
});

// Assessments
function resetAssessmentForm() {
  const f = $('#assessment-form');
  f.reset(); f.id.value = '';
  $('#assessment-submit').textContent = 'Adicionar';
  $('#cancel-assessment-btn').classList.add('hidden');
}
$('#cancel-assessment-btn').addEventListener('click', resetAssessmentForm);

function startEditAssessment(discipline, assessmentId) {
  const a = discipline.assessments.find(x => x.id === assessmentId);
  if (!a) return;
  const f = $('#assessment-form');
  f.id.value = a.id; f.title.value = a.title; f.exam_date.value = a.exam_date;
  f.weight.value = a.weight; f.score.value = a.score === null ? '' : a.score;
  $('#assessment-submit').textContent = 'Salvar';
  $('#cancel-assessment-btn').classList.remove('hidden');
  f.title.focus();
}

$('#assessment-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!state.selectedId) return;
  const f = e.target;
  const payload = {
    title: f.title.value.trim(),
    exam_date: f.exam_date.value,
    weight: parseFloat(f.weight.value),
    score: f.score.value === '' ? null : parseFloat(f.score.value),
  };
  try {
    if (f.id.value) {
      await api(`/disciplines/${state.selectedId}/assessments/${f.id.value}`, { method: 'PUT', body: JSON.stringify(payload) });
      toast('Avaliação atualizada.');
    } else {
      await api(`/disciplines/${state.selectedId}/assessments`, { method: 'POST', body: JSON.stringify(payload) });
      toast('Avaliação adicionada.');
    }
    resetAssessmentForm();
    await loadDisciplines();
  } catch (err) { toast(err.message, true); }
});

async function deleteAssessment(assessmentId) {
  if (!state.selectedId || !confirm('Excluir esta avaliação?')) return;
  try {
    await api(`/disciplines/${state.selectedId}/assessments/${assessmentId}`, { method: 'DELETE' });
    toast('Avaliação excluída.');
    await loadDisciplines();
  } catch (err) { toast(err.message, true); }
}

// Init
(async function init() {
  if (state.token) {
    try {
      state.user = await api('/auth/me');
      showApp(true);
      await loadDisciplines();
      return;
    } catch { logout(); }
  }
  showApp(false);
})();
