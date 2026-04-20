// ===== 街霸6角色攻略查阅器 - 前端应用 =====

// 全局数据（按需加载，缓存已获取的角色数据）
let CHAR_LIST = [];       // 角色名称列表
let IMAGE_MAP = {};       // 角色图片映射
let CHAR_DATA = {};       // 缓存: 角色名 -> combo文本
let FRAME_DATA = {};      // 缓存: 角色名 -> 帧数据
let DETAIL_DATA = {};     // 缓存: 角色名 -> 详情数据
let GIF_DATA = {};        // 缓存: 角色名 -> [{name, v}] 数组

function isMobileLayout() {
  return window.innerWidth <= 768;
}

function setSidebarOpen(open) {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  sidebar.classList.toggle('open', open);
  overlay.classList.toggle('visible', open && isMobileLayout());
}

// ===== 数据加载：初始只加载角色列表和图片映射 =====
async function loadInitialData() {
  try {
    const [listRes, imageRes] = await Promise.all([
      fetch('/api/character-list'),
      fetch('/api/images'),
    ]);
    CHAR_LIST = await listRes.json();
    IMAGE_MAP = await imageRes.json();
    return true;
  } catch (err) {
    console.error('数据加载失败:', err);
    return false;
  }
}

// 按需加载单个角色的所有数据（combo + frame + detail）
async function loadCharacterData(name) {
  // 已缓存则跳过
  if (CHAR_DATA[name] !== undefined) return;
  try {
    const encodedName = encodeURIComponent(name);
    const [charRes, frameRes, detailRes, gifsRes] = await Promise.all([
      fetch(`/api/characters/${encodedName}`),
      fetch(`/api/frame-data/${encodedName}`),
      fetch(`/api/detail/${encodedName}`),
      fetch(`/api/gifs/${encodedName}`),
    ]);
    if (charRes.ok) {
      const d = await charRes.json();
      CHAR_DATA[name] = d.content;
    }
    if (frameRes.ok) {
      FRAME_DATA[name] = await frameRes.json();
    }
    if (detailRes.ok) {
      DETAIL_DATA[name] = await detailRes.json();
    }
    if (gifsRes.ok) {
      const raw = await gifsRes.json();
      // 标准化：兼容旧格式 ["file.gif"] 和新格式 [{name,v}]
      GIF_DATA[name] = raw.map(g => typeof g === 'string' ? { name: g, v: '' } : g);
      preloadComboGifs(name);
    }
  } catch (err) {
    console.error('加载角色数据失败:', name, err);
  }
}

// ===== Section config =====
const SECTION_CONFIG = {
  '进攻': { icon: '⚔️', color: '#e63946' },
  '进攻+对应连段': { icon: '⚔️', color: '#e63946' },
  '确反': { icon: '🛡️', color: '#4ea8de' },
  '确反连段': { icon: '🛡️', color: '#4ea8de' },
  '压起身': { icon: '⬇️', color: '#2ec4b6' },
  '特殊': { icon: '✨', color: '#f4a261' },
  '斩杀': { icon: '💀', color: '#e63946' },
  '全资源斩杀连': { icon: '💀', color: '#e63946' },
};

function getSectionMeta(name) {
  for (const [key, val] of Object.entries(SECTION_CONFIG)) {
    if (name.includes(key)) return val;
  }
  return { icon: '📋', color: '#888' };
}

// ===== Parse content into sections =====
function parseContent(text) {
  const lines = text.split('\n');
  const sections = [];
  let currentSection = null;
  let buffer = [];
  let startIdx = 0;
  if (lines.length > 0 && /^[\u4e00-\u9fff]+[：:]?\s*$/.test(lines[0].trim())) {
    startIdx = 1;
  }
  for (let i = startIdx; i < lines.length; i++) {
    const line = lines[i];
    const sectionMatch = line.match(/^[\s]*【(.+?)】/);
    if (sectionMatch) {
      if (currentSection) {
        currentSection.lines = buffer;
        sections.push(currentSection);
      }
      currentSection = { name: sectionMatch[1], lines: [] };
      buffer = [];
      const rest = line.replace(/^[\s]*【.+?】\s*/, '');
      if (rest.trim()) buffer.push(rest);
    } else {
      buffer.push(line);
    }
  }
  if (currentSection) {
    currentSection.lines = buffer;
    sections.push(currentSection);
  }
  if (sections.length === 0 && text.trim()) {
    sections.push({ name: '攻略内容', lines: lines });
  }
  return sections;
}

// ===== Render a line with highlighting =====
function renderLine(text) {
  let html = escapeHtml(text);
  html = html.replace(/^(└+)/, '<span class="tree-marker">$1</span>');
  html = html.replace(/&quot;([^&]*?)&quot;/g, '<span class="combo-input">&quot;$1&quot;</span>');
  html = html.replace(/[\u201c]([^\u201d]+)[\u201d]/g, '<span class="combo-input">\u201c$1\u201d</span>');
  html = html.replace(/【([+-]?\d+[^】]*)】/g, '<span class="combo-frame">【$1】</span>');
  html = html.replace(/——(.+?)$/g, '<span class="combo-note">—— $1</span>');
  html = html.replace(/`([^`]+)`/g, '<span class="combo-section-ref" onclick="jumpToSection(this.textContent)">$1</span>');
  return html;
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ===== Render character view =====
let currentTab = 'guide';

function renderCharacter(name) {
  const text = CHAR_DATA[name];
  if (!text) return;
  const contentEl = document.getElementById('content');
  const hasFrame = !!FRAME_DATA[name];
  const hasDetail = !!DETAIL_DATA[name];

  const imgPath = IMAGE_MAP[name];
  let html = '';

  const bgEl = document.getElementById('charBg');
  if (imgPath) {
    bgEl.innerHTML = `<img class="char-bg-img" src="${imgPath}" alt=""><div class="char-bg-dim"></div>`;
    bgEl.style.display = '';
  } else {
    bgEl.innerHTML = '';
    bgEl.style.display = 'none';
  }

  if (imgPath) {
    html += `<div class="hero-title-bar">`;
    html += `<div class="hero-title-name">${escapeHtml(name)}</div>`;
    html += `<div class="hero-title-sub">STREET FIGHTER 6 \u00b7 \u89d2\u8272\u653b\u7565\u5b9d\u5178</div>`;
    html += `</div>`;
  } else {
    html += `<div class="char-title">${escapeHtml(name)}</div>`;
  }

  if (hasFrame || hasDetail) {
    html += `<div class="view-tabs">`;
    html += `<button class="view-tab${currentTab === 'guide' ? ' active' : ''}" onclick="switchTab('guide','${escapeHtml(name)}')">📋 攻略</button>`;
    if (hasFrame) html += `<button class="view-tab${currentTab === 'frame' ? ' active' : ''}" onclick="switchTab('frame','${escapeHtml(name)}')">🎯 帧数据</button>`;
    if (hasDetail) html += `<button class="view-tab${currentTab === 'detail' ? ' active' : ''}" onclick="switchTab('detail','${escapeHtml(name)}')">🔬 详情</button>`;
    html += `</div>`;
  }

  if (currentTab === 'detail' && hasDetail) {
    html += renderDetailView(name);
  } else if (currentTab === 'frame' && hasFrame) {
    html += renderFrameData(name);
  } else {
    html += renderGuideContent(text, name);
  }

  contentEl.innerHTML = html;
  contentEl.scrollTop = 0;
}

function switchTab(tab, name) {
  currentTab = tab;
  renderCharacter(name);
}

function renderGuideContent(text, charName) {
  const sections = parseContent(text);
  const gifList = (charName && GIF_DATA[charName]) || [];
  // 从文件名前缀解析全局索引，构建 index→{name,v} 查找表
  const gifMap = {};
  for (const g of gifList) {
    const idx = parseInt(g.name.split('_')[0], 10);
    if (!isNaN(idx)) gifMap[idx] = g;
  }
  let html = '';
  let mainComboIdx = 0;

  if (sections.length > 1) {
    html += '<div class="section-nav">';
    sections.forEach((sec, idx) => {
      const meta = getSectionMeta(sec.name);
      html += `<button class="section-nav-btn" onclick="scrollToSection(${idx})">${meta.icon} ${escapeHtml(sec.name)}</button>`;
    });
    html += '</div>';
  }

  sections.forEach((sec, idx) => {
    const meta = getSectionMeta(sec.name);
    html += `<div class="section" id="section-${idx}">`;
    html += `<div class="section-header" onclick="toggleSection(this)">`;
    html += `<h3><span class="section-icon">${meta.icon}</span> ${escapeHtml(sec.name)}</h3>`;
    html += `<span class="arrow">▼</span></div>`;
    html += `<div class="section-body">`;
    html += renderLinesWithGifs(sec.lines, charName, gifMap, mainComboIdx);
    mainComboIdx += countMainCombos(sec.lines);
    html += `</div></div>`;
  });

  return html;
}

function countMainCombos(lines) {
  let count = 0;
  for (const line of lines) {
    if (!line.trim()) continue;
    const stripped = line.replace(/^\t+/, '');
    const tabCount = line.length - stripped.length;
    const isTree = stripped.startsWith('\u2514');
    if (!isTree && tabCount === 0 && stripped.match(/^[^\s\u2514]/)) {
      if (stripped.match(/["\u201c]|：|贴身|近距离|中距离|远距离|较远|极远|跳入|版[中边]|远版|近版|换边|墙崩|晕连|反迸|打拆投|确反|全屏|低空|空对空|命中|轻\//)) {
        count++;
      }
    }
  }
  return count;
}

function renderLinesWithGifs(lines, charName, gifMap, startIdx) {
  let html = '';
  let prevWasEmpty = false;
  let mainIdx = startIdx;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim()) {
      if (prevWasEmpty) {
        html = html.replace(/<div class="combo-group-sep"><\/div>$/, '<div class="combo-group-sep" style="height:22px"></div>');
      } else {
        html += '<div class="combo-group-sep"></div>';
      }
      prevWasEmpty = true;
      continue;
    }
    prevWasEmpty = false;
    const stripped = line.replace(/^\t+/, '');
    const tabCount = line.length - line.replace(/^\t+/, '').length;
    const isTree = stripped.startsWith('\u2514');
    let className = 'combo-line';
    let isMain = false;
    if (!isTree && tabCount === 0 && stripped.match(/^[^\s\u2514]/)) {
      if (stripped.match(/["\u201c]|：|贴身|近距离|中距离|远距离|较远|极远|跳入|版[中边]|远版|近版|换边|墙崩|晕连|反迸|打拆投|确反|全屏|低空|空对空|命中|轻\//)) {
        className += ' main-combo';
        isMain = true;
      }
    }
    if (isTree || tabCount > 0) {
      const depth = tabCount + (stripped.startsWith('\u2514\u2514\u2514') ? 3 : stripped.startsWith('\u2514\u2514') ? 2 : stripped.startsWith('\u2514') ? 1 : 0);
      if (depth >= 3) className += ' sub sub-deeper';
      else if (depth >= 2) className += ' sub sub-deep';
      else className += ' sub';
    }
    let lineHtml = renderLine(stripped);
    // 通过全局索引精确查找对应 GIF
    if (isMain && gifMap[mainIdx] !== undefined) {
      const gifFile = gifMap[mainIdx].name;
      const gifVer = gifMap[mainIdx].v || '';
      const gifLabel = gifFile.replace(/^\d+_/, '').replace(/\.gif$/i, '').replace(/_/g, ' ');
      lineHtml += ` <button class="combo-gif-btn" onclick="openComboGif('${escapeHtml(charName)}','${escapeHtml(gifFile)}','${escapeHtml(gifLabel)}','${gifVer}')" title="${escapeHtml(gifLabel)}">▶ GIF</button>`;
    }
    if (isMain) mainIdx++;
    html += `<div class="${className}">${lineHtml}</div>`;
  }
  return html;
}

// ===== Frame Data Rendering =====
function formatFrameValue(val, field) {
  if (!val || val === '-' || val.trim() === '') return '<span style="color:var(--text-dim)">-</span>';
  val = val.trim();
  if (field === 'hit' || field === 'block') {
    if (val === 'D') return '<span class="frame-down">D</span>';
    const num = parseInt(val);
    if (!isNaN(num)) {
      if (num > 0) return `<span class="frame-plus">+${num}</span>`;
      if (num < 0) return `<span class="frame-minus">${num}</span>`;
      return `<span style="color:var(--text-dim)">0</span>`;
    }
  }
  if (field === 'cancel' && val) {
    return `<span class="frame-cancel">${escapeHtml(val)}</span>`;
  }
  return escapeHtml(val);
}

function renderFrameData(name) {
  const data = FRAME_DATA[name];
  if (!data) return '<p>暂无帧数据</p>';

  const cols = [
    { key: 'name', label: '招式' },
    { key: 'startup', label: '发生' },
    { key: 'active', label: '持续' },
    { key: 'recovery', label: '硬直' },
    { key: 'hit', label: '命中' },
    { key: 'block', label: '防御' },
    { key: 'cancel', label: '取消' },
    { key: 'damage', label: '伤害' },
    { key: 'type', label: '判定' },
  ];

  let html = '';

  html += '<div class="frame-filter" id="frameFilter">';
  html += '<button class="frame-filter-btn active" onclick="filterFrameSection(\'all\',this)">全部</button>';
  if (data.sections) {
    data.sections.forEach(s => {
      html += `<button class="frame-filter-btn" onclick="filterFrameSection('${escapeHtml(s.name)}',this)">${escapeHtml(s.name)}</button>`;
    });
  }
  html += '<input type="text" class="frame-search" id="frameSearch" placeholder="搜索招式..." oninput="filterFrameMoves()">';
  html += '</div>';

  if (data.sections) {
    data.sections.forEach(sec => {
      html += `<div class="frame-section" data-section="${escapeHtml(sec.name)}">`;
      html += `<div class="frame-section-title">${escapeHtml(sec.name)}</div>`;
      html += '<div class="frame-table-wrap"><table class="frame-table">';
      html += '<thead><tr>';
      cols.forEach(c => { html += `<th>${c.label}</th>`; });
      html += '<th>备注</th>';
      html += '</tr></thead><tbody>';
      sec.rows.forEach(row => {
        html += `<tr class="frame-row frame-entry" data-name="${escapeHtml((row.name || '').toLowerCase())}">`;
        cols.forEach(c => {
          const val = row[c.key] || '';
          html += `<td>${formatFrameValue(val, c.key)}</td>`;
        });
        const notes = row.notes || '';
        html += `<td style="white-space:normal;max-width:240px;font-size:0.75rem;color:var(--text-dim)">${escapeHtml(notes)}</td>`;
        html += '</tr>';
      });
      html += '</tbody></table></div>';

      html += '<div class="frame-cards">';
      sec.rows.forEach(row => {
        html += renderFrameCard(row);
      });
      html += '</div></div>';
    });
  }

  return html;
}

function renderFrameCard(row) {
  const safeName = escapeHtml(row.name || '未命名招式');
  const safeType = formatFrameValue(row.type || '', 'type');
  const safeNotes = row.notes ? escapeHtml(row.notes) : '';
  let html = `<div class="frame-card frame-entry" data-name="${escapeHtml(((row.name || '')).toLowerCase())}">`;
  html += '<div class="frame-card-head">';
  html += `<div class="frame-card-name">${safeName}</div>`;
  html += `<div class="frame-card-type">${safeType}</div>`;
  html += '</div>';
  html += '<div class="frame-card-grid">';
  html += `<div class="frame-card-stat"><span class="frame-card-label">发生</span><span class="frame-card-value">${formatFrameValue(row.startup || '', 'startup')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">持续</span><span class="frame-card-value">${formatFrameValue(row.active || '', 'active')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">硬直</span><span class="frame-card-value">${formatFrameValue(row.recovery || '', 'recovery')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">命中</span><span class="frame-card-value">${formatFrameValue(row.hit || '', 'hit')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">防御</span><span class="frame-card-value">${formatFrameValue(row.block || '', 'block')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">取消</span><span class="frame-card-value">${formatFrameValue(row.cancel || '', 'cancel')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">伤害</span><span class="frame-card-value">${formatFrameValue(row.damage || '', 'damage')}</span></div>`;
  html += `<div class="frame-card-stat"><span class="frame-card-label">判定</span><span class="frame-card-value">${safeType}</span></div>`;
  html += '</div>';
  if (safeNotes) {
    html += `<div class="frame-card-notes">${safeNotes}</div>`;
  }
  html += '</div>';
  return html;
}

function filterFrameSection(sectionName, btn) {
  document.querySelectorAll('.frame-filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.frame-section').forEach(el => {
    if (sectionName === 'all') {
      el.style.display = '';
    } else {
      el.style.display = el.dataset.section === sectionName ? '' : 'none';
    }
  });
}

function filterFrameMoves() {
  const q = document.getElementById('frameSearch').value.toLowerCase();
  document.querySelectorAll('.frame-entry').forEach(entry => {
    const name = (entry.dataset.name || '').toLowerCase();
    entry.style.display = !q || name.includes(q) ? '' : 'none';
  });
}

// ===== Detail View (ultimateframedata style) =====

const DETAIL_SECTION_ICONS = {
  '通常技': '👊', '特殊技': '🦶', '连续技': '🔗', '跳跃技': '🦅',
  '必杀技': '🔥', '超必杀': '💥', '其他': '📊',
};

function fmtFrameVal(val) {
  if (!val || val === '--' || val.trim() === '') return '<span class="dim">--</span>';
  val = val.trim();
  // Check for knockdown
  if (/knockdown/i.test(val)) return `<span class="frame-kd">${escapeHtml(val)}</span>`;
  // Check for positive/negative
  const num = parseInt(val);
  if (!isNaN(num)) {
    if (num > 0) return `<span class="frame-plus">+${num}</span>`;
    if (num < 0) return `<span class="frame-minus">${num}</span>`;
    return `<span class="dim">0</span>`;
  }
  return escapeHtml(val);
}

function renderDetailView(name) {
  const data = DETAIL_DATA[name];
  if (!data || !data.sections) return '<p>暂无详细数据</p>';

  let html = '';

  // Section filter bar
  html += '<div class="detail-filter">';
  html += '<button class="detail-filter-btn active" onclick="filterDetailSection(\'all\',this)">全部</button>';
  data.sections.forEach(s => {
    const icon = DETAIL_SECTION_ICONS[s.name] || '📋';
    html += `<button class="detail-filter-btn" onclick="filterDetailSection('${escapeHtml(s.name)}',this)">${icon} ${escapeHtml(s.name)}</button>`;
  });
  html += '<input type="text" class="detail-search" id="detailSearch" placeholder="搜索招式..." oninput="filterDetailMoves()">';
  html += '</div>';

  // Render each section
  data.sections.forEach(sec => {
    const icon = DETAIL_SECTION_ICONS[sec.name] || '📋';
    html += `<div class="detail-section" data-section="${escapeHtml(sec.name)}">`;
    html += `<div class="detail-section-title">${icon} ${escapeHtml(sec.name)}</div>`;
    html += '<div class="detail-moves">';

    sec.moves.forEach(move => {
      html += renderMoveCard(name, move);
    });

    html += '</div></div>';
  });

  return html;
}

function renderMoveCard(charName, move) {
  const hitboxSrc = move.hitbox_img
    ? `/images/${encodeURIComponent(charName)}/${move.hitbox_img}`
    : '';
  // 压缩版路径：hitbox/thumb/ 下同名文件
  const hitboxThumb = move.hitbox_img
    ? `/images/${encodeURIComponent(charName)}/hitbox/thumb/${move.hitbox_img.replace('hitbox/','')}`
    : '';

  let html = '<div class="move-card">';

  // Hitbox image (full-width top area): preview uses compressed thumb, click opens original
  if (hitboxSrc) {
    const previewTitle = escapeHtml(`${charName} · ${move.name}`);
    html += `<div class="move-hitbox" data-lightbox-src="${hitboxSrc}" data-lightbox-caption="${previewTitle}" onclick="openImageLightbox(this.dataset.lightboxSrc,this.dataset.lightboxCaption)"><img src="${hitboxThumb}" alt="${previewTitle}" loading="lazy"></div>`;
  }

  // Name + startup bar
  html += '<div class="move-top">';
  html += '<div class="move-identity">';
  html += `<div class="move-name">${escapeHtml(move.name)}</div>`;
  if (move.input) html += `<div class="move-input">${escapeHtml(move.input)}</div>`;
  html += '</div>';
  html += `<div class="move-startup-big"><span class="val">${escapeHtml(move.startup || '--')}</span><span class="label">发生</span></div>`;
  html += '</div>';

  // Frame data grid
  html += '<div class="move-stats">';

  html += `<div class="move-stat"><span class="stat-val">${escapeHtml(move.total_frames || '--')}</span><span class="stat-label">全体帧</span></div>`;
  html += `<div class="move-stat"><span class="stat-val">${escapeHtml(move.damage || '--')}</span><span class="stat-label">伤害</span></div>`;
  html += `<div class="move-stat"><span class="stat-val">${escapeHtml(move.attack_type || '--')}</span><span class="stat-label">判定</span></div>`;
  html += `<div class="move-stat"><span class="stat-val">${escapeHtml(move.cancellable || '--')}</span><span class="stat-label">取消</span></div>`;

  // On hit / On block with color
  html += `<div class="move-stat">${fmtFrameVal(move.on_hit)}<span class="stat-label">命中</span></div>`;
  html += `<div class="move-stat">${fmtFrameVal(move.on_block)}<span class="stat-label">防御</span></div>`;

  html += `<div class="move-stat"><span class="stat-val">${escapeHtml(move.active || '--')}</span><span class="stat-label">持续</span></div>`;
  html += `<div class="move-stat"><span class="stat-val">${escapeHtml(move.recovery || '--')}</span><span class="stat-label">硬直</span></div>`;

  html += '</div>';

  // Note
  if (move.note) {
    html += `<div class="move-note">${escapeHtml(move.note)}</div>`;
  }

  html += '</div>';
  return html;
}

function filterDetailSection(sectionName, btn) {
  document.querySelectorAll('.detail-filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.detail-section').forEach(el => {
    el.style.display = (sectionName === 'all' || el.dataset.section === sectionName) ? '' : 'none';
  });
}

function filterDetailMoves() {
  const q = document.getElementById('detailSearch').value.toLowerCase();
  document.querySelectorAll('.move-card').forEach(card => {
    const name = card.querySelector('.move-name').textContent.toLowerCase();
    card.style.display = !q || name.includes(q) ? '' : 'none';
  });
}

function openImageLightbox(src, caption) {
  const lightbox = document.getElementById('imageLightbox');
  const img = document.getElementById('imageLightboxImg');
  const captionEl = document.getElementById('imageLightboxCaption');
  img.src = src;
  captionEl.textContent = caption || '';
  lightbox.classList.add('visible');
  lightbox.setAttribute('aria-hidden', 'false');
  document.body.style.overflow = 'hidden';
}

function closeImageLightbox() {
  const lightbox = document.getElementById('imageLightbox');
  const img = document.getElementById('imageLightboxImg');
  lightbox.classList.remove('visible');
  lightbox.setAttribute('aria-hidden', 'true');
  img.removeAttribute('src');
  document.body.style.overflow = '';
}

// ===== GIF 预加载 =====
const _gifPreloadCache = {}; // charName -> Set of preloaded URLs

function preloadComboGifs(charName) {
  const gifs = GIF_DATA[charName];
  if (!gifs || !gifs.length) return;
  _gifPreloadCache[charName] = _gifPreloadCache[charName] || new Set();
  const cache = _gifPreloadCache[charName];
  let idx = 0;
  function next() {
    if (idx >= gifs.length) return;
    const g = gifs[idx];
    let url = `/images/${encodeURIComponent(charName)}/gifs/${encodeURIComponent(g.name)}`;
    if (g.v) url += `?v=${g.v}`;
    if (cache.has(url)) { idx++; next(); return; }
    const img = new Image();
    img.onload = img.onerror = () => { cache.add(url); idx++; next(); };
    img.src = url;
  }
  // 逐个串行加载，避免并发占带宽影响页面
  next();
}

// openComboGif / closeComboGif：GIF 底部抽屉弹窗
function openComboGif(charName, gifFile, label, ver) {
  const modal = document.getElementById('gif-modal');
  const img = document.getElementById('gif-modal-img');
  const title = document.getElementById('gif-modal-title');
  let url = `/images/${encodeURIComponent(charName)}/gifs/${encodeURIComponent(gifFile)}`;
  if (ver) url += `?v=${ver}`;
  title.textContent = label || gifFile;
  img.src = url;
  modal.style.display = 'flex';
  document.body.style.overflow = 'hidden';
}

function closeComboGif() {
  const modal = document.getElementById('gif-modal');
  const img = document.getElementById('gif-modal-img');
  modal.style.display = 'none';
  img.src = '';
  document.body.style.overflow = '';
}

// 绑定 GIF 弹窗关闭
window.addEventListener('DOMContentLoaded', () => {
  const modal = document.getElementById('gif-modal');
  if (modal) {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) closeComboGif();
    });
    const closeBtn = document.getElementById('gif-modal-close');
    if (closeBtn) closeBtn.addEventListener('click', closeComboGif);
  }
});

function toggleSection(header) {
  header.classList.toggle('collapsed');
  const body = header.nextElementSibling;
  body.classList.toggle('hidden');
}

function scrollToSection(idx) {
  const el = document.getElementById(`section-${idx}`);
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    const hdr = el.querySelector('.section-header');
    const body = el.querySelector('.section-body');
    if (body.classList.contains('hidden')) {
      hdr.classList.remove('collapsed');
      body.classList.remove('hidden');
    }
  }
}

function jumpToSection(sectionText) {
  const headers = document.querySelectorAll('.section-header h3');
  for (let i = 0; i < headers.length; i++) {
    if (headers[i].textContent.includes(sectionText)) {
      scrollToSection(i);
      const sec = headers[i].closest('.section');
      sec.style.boxShadow = '0 0 0 2px var(--blue)';
      setTimeout(() => { sec.style.boxShadow = ''; }, 1500);
      return;
    }
  }
}

// ===== Character list =====
function buildCharList() {
  const names = CHAR_LIST;
  const listEl = document.getElementById('charList');
  listEl.innerHTML = '';
  names.forEach(name => {
    const item = document.createElement('div');
    item.className = 'char-item';
    item.dataset.name = name;
    const imgPath = IMAGE_MAP[name];
    if (imgPath) {
      item.innerHTML = `<div class="char-icon"><img src="${imgPath}" alt="${name}"></div><span>${escapeHtml(name)}</span>`;
    } else {
      item.innerHTML = `<div class="char-icon"><div class="char-icon-fallback">${name[0]}</div></div><span>${escapeHtml(name)}</span>`;
    }
    item.addEventListener('click', () => selectChar(name));
    listEl.appendChild(item);
  });
}

let currentChar = null;
async function selectChar(name) {
  currentChar = name;
  currentTab = 'guide';
  document.getElementById('globalSearch').value = '';
  const blurEl = document.getElementById('bgBlur');
  const imgPath = IMAGE_MAP[name];
  if (imgPath) {
    blurEl.style.backgroundImage = `url('${imgPath}')`;
    blurEl.classList.add('active');
  } else {
    blurEl.classList.remove('active');
  }
  document.querySelectorAll('.char-item').forEach(el => {
    el.classList.toggle('active', el.dataset.name === name);
  });

  // 按需加载角色数据（带加载提示）
  if (!CHAR_DATA[name]) {
    document.getElementById('content').innerHTML =
      '<div class="loading"><div class="loading-spinner"></div><p>正在加载角色数据...</p></div>';
    await loadCharacterData(name);
  }

  renderCharacter(name);
  setSidebarOpen(false);
}

// ===== Character filter =====
document.getElementById('charFilter').addEventListener('input', function () {
  const q = this.value.toLowerCase();
  document.querySelectorAll('.char-item').forEach(el => {
    el.style.display = el.dataset.name.toLowerCase().includes(q) ? '' : 'none';
  });
});

// ===== Global search =====
let searchTimeout = null;
document.getElementById('globalSearch').addEventListener('input', function () {
  clearTimeout(searchTimeout);
  const val = this.value.trim();
  if (!val) {
    if (currentChar) renderCharacter(currentChar);
    else renderWelcomeGallery();
    return;
  }
  searchTimeout = setTimeout(() => performSearch(val), 200);
});

function performSearch(query) {
  const keywords = query.split(/\s+/).filter(Boolean);
  if (keywords.length === 0) return;

  // 使用服务端搜索 API
  fetch(`/api/search?q=${encodeURIComponent(query)}`)
    .then(res => res.json())
    .then(results => renderSearchResults(results, keywords))
    .catch(() => {
      document.getElementById('content').innerHTML =
        '<div class="welcome"><h2>搜索失败</h2><p>请重试</p></div>';
    });
}

function renderSearchResults(results, keywords) {
  const contentEl = document.getElementById('content');
  if (results.length === 0) {
    contentEl.innerHTML = `<div class="welcome"><h2>未找到结果</h2><p>试试其他关键词</p></div>`;
    return;
  }

  let total = results.reduce((sum, r) => sum + r.matches.length, 0);
  let html = `<div class="search-results"><div style="color:var(--text-dim);margin-bottom:16px">找到 <b style="color:var(--accent3)">${total}</b> 条结果（来自 ${results.length} 位角色）</div>`;

  for (const { name, matches } of results) {
    html += `<div class="result-char">`;
    html += `<div class="result-char-name" style="cursor:pointer" onclick="selectChar('${escapeHtml(name)}')">${escapeHtml(name)}（${matches.length} 条）</div>`;
    const shown = matches.slice(0, 20);
    for (const text of shown) {
      let highlighted = escapeHtml(text);
      for (const kw of keywords) {
        const re = new RegExp(`(${kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
        highlighted = highlighted.replace(re, '<mark>$1</mark>');
      }
      html += `<div class="result-item" onclick="selectChar('${escapeHtml(name)}')">${highlighted}</div>`;
    }
    if (matches.length > 20) {
      html += `<div style="color:var(--text-dim);padding:4px 12px;font-size:0.85rem">还有 ${matches.length - 20} 条结果...</div>`;
    }
    html += `</div>`;
  }
  html += `</div>`;
  contentEl.innerHTML = html;
  contentEl.scrollTop = 0;
}

// ===== Mobile toggle =====
document.getElementById('mobileToggle').addEventListener('click', () => {
  const sidebar = document.getElementById('sidebar');
  setSidebarOpen(!sidebar.classList.contains('open'));
});
document.getElementById('sidebarOverlay').addEventListener('click', () => {
  setSidebarOpen(false);
});
document.getElementById('imageLightbox').addEventListener('click', (e) => {
  if (e.target === e.currentTarget) {
    closeImageLightbox();
  }
});
document.getElementById('imageLightboxClose').addEventListener('click', () => {
  closeImageLightbox();
});
document.getElementById('charFilter').addEventListener('focus', () => {
  if (isMobileLayout()) {
    setSidebarOpen(true);
  }
});

// ===== Back to top =====
const contentArea = document.getElementById('content');
const backBtn = document.getElementById('backToTop');
contentArea.addEventListener('scroll', () => {
  backBtn.classList.toggle('visible', contentArea.scrollTop > 300);
});
backBtn.addEventListener('click', () => {
  contentArea.scrollTo({ top: 0, behavior: 'smooth' });
});

// ===== Keyboard shortcuts =====
document.addEventListener('keydown', (e) => {
  if (e.ctrlKey && e.key === 'k') {
    e.preventDefault();
    document.getElementById('globalSearch').focus();
  }
  if (e.key === 'Escape') {
    closeImageLightbox();
    document.getElementById('globalSearch').blur();
    document.getElementById('charFilter').blur();
    setSidebarOpen(false);
  }
});

window.addEventListener('resize', () => {
  if (!isMobileLayout()) {
    setSidebarOpen(false);
  }
});

// ===== Welcome Gallery =====
function renderWelcomeGallery() {
  const names = CHAR_LIST;
  let html = '<div class="gallery-title">';
  html += '<h2>街霸6 攻略宝典</h2>';
  html += `<p>共收录 ${names.length} 位角色的详细攻略，选择角色开始查阅</p>`;
  html += '</div>';
  html += '<div class="char-gallery">';
  names.forEach(name => {
    const imgPath = IMAGE_MAP[name];
    html += `<div class="gallery-card" onclick="selectChar('${name}')">`;
    if (imgPath) {
      html += `<img src="${imgPath}" alt="${name}" loading="lazy">`;
    } else {
      html += `<div class="gallery-card-fallback">${name[0]}</div>`;
    }
    html += `<div class="gallery-card-name">${escapeHtml(name)}</div>`;
    html += '</div>';
  });
  html += '</div>';
  document.getElementById('content').innerHTML = html;
  document.getElementById('bgBlur').classList.remove('active');
  document.getElementById('charBg').style.display = 'none';
  document.getElementById('charBg').innerHTML = '';
}

function showWelcome() {
  currentChar = null;
  document.querySelectorAll('.char-item').forEach(el => el.classList.remove('active'));
  renderWelcomeGallery();
}

// ===== 初始化：只加载角色列表和图片后启动应用 =====
async function init() {
  const ok = await loadInitialData();
  if (ok) {
    buildCharList();
    renderWelcomeGallery();
  } else {
    document.getElementById('content').innerHTML =
      '<div class="welcome"><h2>加载失败</h2><p>无法连接到服务端，请检查服务是否启动</p></div>';
  }
}

init();
