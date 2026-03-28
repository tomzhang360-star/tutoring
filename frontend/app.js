'use strict';

// ===== State =====
const state = {
  meta: null,
  materials: [],
  total: 0,
  currentMaterial: null,
  filter: { curriculum: null, subject: null, search: '' },
  enhanceMaterialId: null,
  editMaterialId: null,
  searchTimer: null
};

// ===== Helpers =====
const API = (path) => path;

async function api(method, path, body = null) {
  const opts = { method, headers: {} };
  if (body && !(body instanceof FormData)) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  } else if (body) {
    opts.body = body;
  }
  const res = await fetch(API(path), opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

function showToast(msg, type = 'info') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className = `toast ${type}`;
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.add('hidden'), 4000);
}

function showLoading(msg = '正在生成资料，请稍候...') {
  document.getElementById('loading-message').textContent = msg;
  document.getElementById('loading-overlay').classList.remove('hidden');
}

function hideLoading() {
  document.getElementById('loading-overlay').classList.add('hidden');
}

function formatDate(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleDateString('zh-CN', { year: 'numeric', month: 'short', day: 'numeric' });
}

const TYPE_ICONS = {
  HANDOUT: '📖', WORKSHEET: '📝', TEST: '📋', EXAM: '🎓',
  NOTES: '📓', FORMULA_SHEET: '📐', OTHER: '📄'
};

function getTypeIcon(type) { return TYPE_ICONS[type] || '📄'; }

// ===== Initialization =====
async function init() {
  try {
    state.meta = await api('GET', '/api/meta');
    buildCurriculumTree();
    populateFormSelects();
    await loadMaterials();
    loadStats();
  } catch (e) {
    showToast('连接服务器失败: ' + e.message, 'error');
  }
}

async function loadStats() {
  try {
    const stats = await api('GET', '/api/stats');
    document.getElementById('stat-total').textContent = `${stats.total} 份资料`;
  } catch {}
}

// ===== Sidebar tree =====
function buildCurriculumTree() {
  const { curricula } = state.meta;
  const tree = document.getElementById('curriculum-tree');
  tree.innerHTML = '';

  // "All" link
  const allRow = document.createElement('div');
  allRow.className = 'tree-subject' + (!state.filter.curriculum ? ' active' : '');
  allRow.id = 'tree-all';
  allRow.innerHTML = `<span>📚 全部资料</span>`;
  allRow.onclick = () => { state.filter.curriculum = null; state.filter.subject = null; updateTree(); loadMaterials(); };
  tree.appendChild(allRow);

  for (const [currKey, curr] of Object.entries(curricula)) {
    const section = document.createElement('div');
    section.className = 'tree-section';

    const header = document.createElement('div');
    header.className = 'tree-curriculum';
    header.dataset.key = currKey;
    header.innerHTML = `<span>${curr.label}</span><span class="arrow">▶</span>`;
    header.onclick = () => {
      header.classList.toggle('open');
      if (header.classList.contains('open')) {
        state.filter.curriculum = currKey;
        state.filter.subject = null;
        updateTree();
        loadMaterials();
      }
    };

    const subjects = document.createElement('div');
    subjects.className = 'tree-subjects';

    for (const [subKey, subLabel] of Object.entries(curr.subjects)) {
      const subEl = document.createElement('div');
      subEl.className = 'tree-subject';
      subEl.dataset.curr = currKey;
      subEl.dataset.sub = subKey;
      subEl.innerHTML = `<span>${subLabel}</span><span class="count" id="cnt-${currKey}-${subKey}">0</span>`;
      subEl.onclick = (e) => {
        e.stopPropagation();
        state.filter.curriculum = currKey;
        state.filter.subject = subKey;
        header.classList.add('open');
        updateTree();
        loadMaterials();
      };
      subjects.appendChild(subEl);
    }

    section.appendChild(header);
    section.appendChild(subjects);
    tree.appendChild(section);
  }
}

function updateTree() {
  // Update active states
  document.querySelectorAll('.tree-subject, .tree-curriculum').forEach(el => el.classList.remove('active'));
  if (!state.filter.curriculum) {
    document.getElementById('tree-all')?.classList.add('active');
  } else {
    const header = document.querySelector(`.tree-curriculum[data-key="${state.filter.curriculum}"]`);
    if (header) {
      header.classList.add('open');
      if (!state.filter.subject) header.classList.add('active');
    }
    if (state.filter.subject) {
      const sub = document.querySelector(`.tree-subject[data-curr="${state.filter.curriculum}"][data-sub="${state.filter.subject}"]`);
      if (sub) sub.classList.add('active');
    }
  }
  updateBreadcrumb();
}

function updateBreadcrumb() {
  const { curricula } = state.meta;
  const bc = document.getElementById('breadcrumb');
  let html = `<span class="crumb" onclick="showAll()">全部资料</span>`;
  if (state.filter.curriculum) {
    const curr = curricula[state.filter.curriculum];
    html += `<span class="crumb-sep">/</span><span class="crumb">${curr.label}</span>`;
    if (state.filter.subject) {
      const sub = curr.subjects[state.filter.subject];
      html += `<span class="crumb-sep">/</span><span class="crumb active">${sub}</span>`;
    }
  }
  if (state.filter.search) {
    html += `<span class="crumb-sep">·</span><span class="crumb active">搜索: "${state.filter.search}"</span>`;
  }
  bc.innerHTML = html;
}

function showAll() {
  state.filter.curriculum = null;
  state.filter.subject = null;
  updateTree();
  loadMaterials();
}

// ===== Materials list =====
async function loadMaterials() {
  const params = new URLSearchParams();
  if (state.filter.curriculum) params.set('curriculum', state.filter.curriculum);
  if (state.filter.subject) params.set('subject', state.filter.subject);
  if (state.filter.search) params.set('search', state.filter.search);

  try {
    const data = await api('GET', `/api/materials?${params}`);
    state.materials = data.items;
    state.total = data.total;
    renderMaterials();
    updateBreadcrumb();
  } catch (e) {
    showToast('加载资料失败: ' + e.message, 'error');
  }
}

function renderMaterials() {
  const grid = document.getElementById('materials-grid');
  if (state.materials.length === 0) {
    grid.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <p>暂无资料</p>
        <small>上传现有资料或点击「AI 生成」创建新资料</small>
      </div>`;
    return;
  }

  grid.innerHTML = state.materials.map(m => {
    const currLabel = state.meta.curricula[m.curriculum]?.label || m.curriculum;
    const subLabel = state.meta.curricula[m.curriculum]?.subjects[m.subject] || m.subject;
    const typeLabel = state.meta.material_types[m.material_type] || m.material_type;
    const isAI = !m.file_name;
    const tags = m.tags.slice(0, 3);
    return `
      <div class="material-card ${state.currentMaterial?.id === m.id ? 'selected' : ''}"
           onclick="openDetail(${m.id})">
        <div class="card-top">
          <div class="card-icon">${getTypeIcon(m.material_type)}</div>
          <div class="card-title-area">
            <div class="card-title">${escHtml(m.title)}</div>
            <div class="card-meta">${escHtml(m.topic || '')}</div>
          </div>
        </div>
        <div class="card-badges">
          <span class="badge badge-curriculum">${escHtml(currLabel)} · ${escHtml(subLabel)}</span>
          <span class="badge badge-type">${escHtml(typeLabel)}</span>
          ${isAI ? '<span class="badge badge-ai">AI</span>' : ''}
          ${tags.map(t => `<span class="badge badge-tag">${escHtml(t)}</span>`).join('')}
        </div>
        <div class="card-date">${formatDate(m.created_at)}${m.grade_level ? ' · ' + escHtml(m.grade_level) : ''}</div>
      </div>`;
  }).join('');
}

function escHtml(str) {
  if (!str) return '';
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// ===== Detail panel =====
async function openDetail(id) {
  try {
    const m = await api('GET', `/api/materials/${id}`);
    state.currentMaterial = m;
    renderDetail(m);
    document.getElementById('detail-panel').classList.remove('hidden');
    document.getElementById('app').classList.add('detail-open');
    renderMaterials(); // update selected state
  } catch (e) {
    showToast('加载资料失败: ' + e.message, 'error');
  }
}

function renderDetail(m) {
  const currLabel = state.meta.curricula[m.curriculum]?.label || m.curriculum;
  const subLabel = state.meta.curricula[m.curriculum]?.subjects[m.subject] || m.subject;
  const typeLabel = state.meta.material_types[m.material_type] || m.material_type;
  const isAI = !m.file_name;

  // Action buttons
  const actions = document.getElementById('detail-actions');
  actions.innerHTML = `
    <button class="btn-sm btn-secondary" onclick="openEditModal(${m.id})" title="编辑信息">✏️</button>
    ${m.content ? `<button class="btn-sm btn-secondary" onclick="openEnhanceModal(${m.id})" title="AI优化">✨</button>` : ''}
    ${m.content ? `<button class="btn-sm btn-secondary" onclick="exportMaterial(${m.id})" title="导出文本">⬇</button>` : ''}
    ${m.file_path ? `<button class="btn-sm btn-primary" onclick="downloadFile(${m.id})" title="下载文件">📥 下载</button>` : ''}
    <button class="btn-sm btn-danger" onclick="deleteMaterial(${m.id})" title="删除">🗑</button>
  `;

  // Content
  const content = document.getElementById('detail-content');
  content.innerHTML = `
    <div class="detail-title">${escHtml(m.title)}</div>
    <div class="detail-badges">
      <span class="badge badge-curriculum">${escHtml(currLabel)}</span>
      <span class="badge badge-curriculum">${escHtml(subLabel)}</span>
      <span class="badge badge-type">${escHtml(typeLabel)}</span>
      ${isAI ? '<span class="badge badge-ai">AI 生成</span>' : ''}
    </div>
    <dl class="detail-info">
      ${m.topic ? `<dt>主题</dt><dd>${escHtml(m.topic)}</dd>` : ''}
      ${m.grade_level ? `<dt>年级</dt><dd>${escHtml(m.grade_level)}</dd>` : ''}
      ${m.tags.length ? `<dt>标签</dt><dd>${m.tags.map(t => escHtml(t)).join(', ')}</dd>` : ''}
      ${m.file_name ? `<dt>文件</dt><dd>${escHtml(m.file_name)}</dd>` : ''}
      ${m.notes ? `<dt>备注</dt><dd>${escHtml(m.notes)}</dd>` : ''}
      <dt>创建</dt><dd>${formatDate(m.created_at)}</dd>
    </dl>
    ${m.content ? `
      <div class="detail-content-body" id="content-body">${renderContent(m.content)}</div>
    ` : '<p style="color:var(--text-muted);font-size:13px;">（此资料为文件上传，无文本预览。请下载查看。）</p>'}
  `;

  // Re-run MathJax
  if (window.MathJax && m.content) {
    MathJax.typesetPromise([document.getElementById('content-body')]).catch(() => {});
  }
}

function renderContent(text) {
  // Basic markdown-like rendering
  return text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^#{3}\s+(.+)$/gm, '<h3 style="font-size:14px;font-weight:700;margin:12px 0 4px;color:var(--primary)">$1</h3>')
    .replace(/^#{2}\s+(.+)$/gm, '<h2 style="font-size:15px;font-weight:700;margin:14px 0 6px;color:var(--primary)">$1</h2>')
    .replace(/^#{1}\s+(.+)$/gm, '<h1 style="font-size:16px;font-weight:700;margin:16px 0 8px;color:var(--primary)">$1</h1>')
    // Restore LaTeX (was escaped)
    .replace(/\$\$(.+?)\$\$/gs, (m, p) => `$$${p.replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>')}$$`)
    .replace(/\$(.+?)\$/g, (m, p) => `$${p.replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>')}$`);
}

function closeDetail() {
  document.getElementById('detail-panel').classList.add('hidden');
  document.getElementById('app').classList.remove('detail-open');
  state.currentMaterial = null;
  renderMaterials();
}

// ===== Download / Export =====
function downloadFile(id) {
  window.location.href = `/api/materials/${id}/download`;
}

async function exportMaterial(id) {
  window.location.href = `/api/materials/${id}/export`;
}

// ===== Delete =====
async function deleteMaterial(id) {
  if (!confirm('确定删除这份资料？此操作不可恢复。')) return;
  try {
    await api('DELETE', `/api/materials/${id}`);
    closeDetail();
    loadMaterials();
    loadStats();
    showToast('已删除', 'success');
  } catch (e) {
    showToast('删除失败: ' + e.message, 'error');
  }
}

// ===== Upload Modal =====
function openUploadModal() {
  document.getElementById('upload-form').reset();
  document.getElementById('upload-modal').classList.remove('hidden');
}
function closeUploadModal() {
  document.getElementById('upload-modal').classList.add('hidden');
}

async function submitUpload(e) {
  e.preventDefault();
  const form = e.target;
  const fd = new FormData(form);
  showLoading('正在上传资料...');
  try {
    const m = await api('POST', '/api/materials/upload', fd);
    closeUploadModal();
    hideLoading();
    showToast('上传成功！', 'success');
    loadMaterials();
    loadStats();
    openDetail(m.id);
  } catch (err) {
    hideLoading();
    showToast('上传失败: ' + err.message, 'error');
  }
}

// ===== Generate Modal =====
function openGenerateModal() {
  document.getElementById('generate-form').reset();
  document.getElementById('topic-suggestions').innerHTML = '';
  document.getElementById('topic-suggestions').classList.add('hidden');
  document.getElementById('generate-modal').classList.remove('hidden');
}
function closeGenerateModal() {
  document.getElementById('generate-modal').classList.add('hidden');
}

async function loadSuggestedTopics() {
  const curriculum = document.getElementById('gen-curriculum').value;
  const subject = document.getElementById('gen-subject').value;
  if (!curriculum || !subject) return;

  const container = document.getElementById('topic-suggestions');
  container.innerHTML = '<span style="color:var(--text-muted);font-size:12px;">加载建议主题...</span>';
  container.classList.remove('hidden');

  try {
    const data = await api('GET', `/api/suggest-topics?curriculum=${curriculum}&subject=${subject}`);
    container.innerHTML = data.topics.map(t =>
      `<span class="topic-chip" onclick="selectTopic('${escHtml(t)}')">${escHtml(t)}</span>`
    ).join('');
  } catch {
    container.classList.add('hidden');
  }
}

function selectTopic(topic) {
  document.getElementById('gen-topic').value = topic;
}

async function submitGenerate(e) {
  e.preventDefault();
  const form = e.target;
  const fd = new FormData(form);
  const body = {
    curriculum: fd.get('curriculum'),
    subject: fd.get('subject'),
    material_type: fd.get('material_type'),
    topic: fd.get('topic'),
    grade_level: fd.get('grade_level') || '',
    difficulty: fd.get('difficulty'),
    num_questions: parseInt(fd.get('num_questions')) || 10,
    language: fd.get('language'),
    additional_instructions: fd.get('additional_instructions') || ''
  };

  closeGenerateModal();
  showLoading('AI 正在生成资料，可能需要 30-60 秒...');
  try {
    const m = await api('POST', '/api/generate', body);
    hideLoading();
    showToast('生成成功！', 'success');
    loadMaterials();
    loadStats();
    openDetail(m.id);
  } catch (err) {
    hideLoading();
    showToast('生成失败: ' + err.message, 'error');
  }
}

// ===== Enhance Modal =====
function openEnhanceModal(id) {
  state.enhanceMaterialId = id;
  document.getElementById('enhance-instructions').value = '';
  document.getElementById('enhance-modal').classList.remove('hidden');
}
function closeEnhanceModal() {
  document.getElementById('enhance-modal').classList.add('hidden');
}

async function submitEnhance() {
  const instructions = document.getElementById('enhance-instructions').value.trim();
  if (!instructions) { showToast('请输入修改要求', 'error'); return; }
  closeEnhanceModal();
  showLoading('AI 正在修改资料...');
  try {
    const m = await api('POST', `/api/materials/${state.enhanceMaterialId}/enhance`, { material_id: state.enhanceMaterialId, instructions });
    hideLoading();
    showToast('修改完成！', 'success');
    renderDetail(m);
    loadMaterials();
  } catch (err) {
    hideLoading();
    showToast('修改失败: ' + err.message, 'error');
  }
}

// ===== Edit Modal =====
function openEditModal(id) {
  const m = state.currentMaterial;
  if (!m || m.id !== id) return;
  state.editMaterialId = id;
  document.getElementById('edit-title').value = m.title || '';
  document.getElementById('edit-topic').value = m.topic || '';
  document.getElementById('edit-tags').value = m.tags.join(', ');
  document.getElementById('edit-notes').value = m.notes || '';
  document.getElementById('edit-modal').classList.remove('hidden');
}
function closeEditModal() {
  document.getElementById('edit-modal').classList.add('hidden');
}

async function submitEdit() {
  const body = {
    title: document.getElementById('edit-title').value.trim() || undefined,
    topic: document.getElementById('edit-topic').value.trim() || undefined,
    tags: document.getElementById('edit-tags').value.split(',').map(t => t.trim()).filter(Boolean),
    notes: document.getElementById('edit-notes').value.trim() || undefined
  };
  try {
    const m = await api('PATCH', `/api/materials/${state.editMaterialId}`, body);
    state.currentMaterial = m;
    closeEditModal();
    renderDetail(m);
    loadMaterials();
    showToast('已保存', 'success');
  } catch (err) {
    showToast('保存失败: ' + err.message, 'error');
  }
}

// ===== Form select helpers =====
function populateFormSelects() {
  const { curricula, material_types, grade_levels } = state.meta;

  // Populate curriculum selects
  ['upload-curriculum', 'gen-curriculum'].forEach(id => {
    const sel = document.getElementById(id);
    Object.entries(curricula).forEach(([key, val]) => {
      const opt = document.createElement('option');
      opt.value = key;
      opt.textContent = val.label;
      sel.appendChild(opt);
    });
  });

  // Populate material type selects
  ['upload-type', 'gen-type'].forEach(id => {
    const sel = document.getElementById(id);
    Object.entries(material_types).forEach(([key, val]) => {
      const opt = document.createElement('option');
      opt.value = key;
      opt.textContent = val;
      sel.appendChild(opt);
    });
  });
}

function updateSubjectSelect(currSelectId, subSelectId, gradeSelectId) {
  const curriculum = document.getElementById(currSelectId).value;
  const subSel = document.getElementById(subSelectId);
  const gradeSel = document.getElementById(gradeSelectId);

  subSel.innerHTML = '<option value="">-- 选择科目 --</option>';
  gradeSel.innerHTML = '<option value="">-- 选择年级 --</option>';

  if (!curriculum || !state.meta) return;

  const subjects = state.meta.curricula[curriculum]?.subjects || {};
  Object.entries(subjects).forEach(([key, label]) => {
    const opt = document.createElement('option');
    opt.value = key;
    opt.textContent = label;
    subSel.appendChild(opt);
  });

  const grades = state.meta.grade_levels[curriculum] || [];
  grades.forEach(g => {
    const opt = document.createElement('option');
    opt.value = g;
    opt.textContent = g;
    gradeSel.appendChild(opt);
  });
}

// ===== Search =====
function debounceSearch() {
  clearTimeout(state.searchTimer);
  state.searchTimer = setTimeout(() => {
    state.filter.search = document.getElementById('search-input').value.trim();
    loadMaterials();
  }, 350);
}

// ===== Start =====
init();
