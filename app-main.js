(() => {
  const DATA = window.PROJECT_DATA || {};
  const I18N = window.SHOWCASE_I18N || { translations: { en: {}, zh: {} }, pillars: {}, stages: {} };
  const state = { language: 'en', pillar: 'universe', stage: 'discover', chartMode: 'nav', chartPoints: [] };
  const pillarNames = {
    en: { universe:'Universe',data:'Data',factors:'Factors',combination:'Combination',portfolio:'Portfolio',backtest:'Backtest',attribution:'Attribution' },
    zh: { universe:'股票池',data:'数据',factors:'因子',combination:'组合信号',portfolio:'组合',backtest:'回测',attribution:'归因' }
  };
  const stageNames = {
    en: { discover:'Discover',product:'Product',architecture:'Architecture',orchestration:'Orchestration',maker:'Maker',verifier:'Verifier',release:'Release',operate:'Operate' },
    zh: { discover:'发现',product:'产品',architecture:'架构',orchestration:'编排',maker:'Maker',verifier:'验证',release:'发布',operate:'运行' }
  };
  const text = (key, params) => {
    let value = (I18N.translations[state.language] || {})[key] || (I18N.translations.en || {})[key] || key;
    Object.entries(params || {}).forEach(([name, replacement]) => { value = value.split('{' + name + '}').join(String(replacement)); });
    return value;
  };
  const setText = (selector, value) => { const element = document.querySelector(selector); if (element) element.textContent = value; };
  const formatPct = (value, digits = 2) => {
    const number = Number(value);
    return Number.isFinite(number) ? (number < 0 ? '−' : '') + Math.abs(number).toFixed(digits) + '%' : '—';
  };

  function applyTranslations() {
    const zh = state.language === 'zh';
    document.documentElement.lang = zh ? 'zh-CN' : 'en';
    document.title = zh ? '多因子 Alpha 平台 · 让证据说话' : 'Multi-Factor Alpha Platform · Research With Receipts';
    const meta = document.querySelector('meta[name="description"]');
    if (meta) meta.content = zh ? '多因子 Alpha 平台的双语研究与风险工程展示页面。' : 'A bilingual visual research and risk-engineering showcase for the Multi-Factor Alpha Platform.';
    document.querySelectorAll('[data-i18n]').forEach((element) => {
      const value = text(element.dataset.i18n);
      if (element.dataset.i18n === 'loop.progress') element.innerHTML = value;
      else element.textContent = value;
    });
    document.querySelectorAll('.language-button').forEach((button) => {
      const selected = button.dataset.lang === state.language;
      button.classList.toggle('is-selected', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
    document.querySelectorAll('.pillar-button').forEach((button) => {
      const title = button.querySelector('strong');
      if (title) title.textContent = pillarNames[state.language][button.dataset.pillar] || button.dataset.pillar;
    });
    document.querySelectorAll('.stage-button').forEach((button) => {
      const title = button.querySelector('.stage-copy strong');
      if (title) title.textContent = stageNames[state.language][button.dataset.stage] || button.dataset.stage;
    });
    setText('#evidence .ledger-row:nth-child(2) h3', text('evidence.v4Label'));
    setText('#evidence .ledger-row:nth-child(3) h3', text('evidence.pbTitle'));
    setText('#evidence .ledger-row:nth-child(4) h3', text('evidence.attributionTitle'));
    const legend = document.querySelectorAll('#chart-legend > span');
    [text('chart.v65'), text('chart.v62'), text('chart.spy')].forEach((label, index) => {
      const target = legend[index] && legend[index].querySelector('span');
      if (target) target.textContent = label;
    });
    const menu = document.querySelector('#menu-toggle');
    if (menu) menu.setAttribute('aria-label', menu.getAttribute('aria-expanded') === 'true' ? (zh ? '关闭导航' : 'Close navigation') : (zh ? '打开导航' : 'Open navigation'));
    const languageSwitch = document.querySelector('.language-switch');
    if (languageSwitch) languageSwitch.setAttribute('aria-label', zh ? '语言' : 'Language');
    const ribbon = document.querySelector('.metric-ribbon');
    if (ribbon) ribbon.setAttribute('aria-label', zh ? '当前候选指标' : 'Current candidate metrics');
    const canvas = document.querySelector('#window-chart');
    if (canvas) canvas.setAttribute('aria-label', zh ? 'V6.5、V6.2 与 SPY 的真实研究序列' : 'Real V6.5, V6.2, and SPY research series');
    renderPillar();
    renderStage();
    renderChart();
  }

  function populateMetrics() {
    const metrics = DATA.metrics || {};
    setText('#metric-net-sharpe', Number(metrics.netSharpe).toFixed(2));
    setText('#metric-total-return', formatPct(metrics.netTotalReturnPct));
    setText('#metric-drawdown', formatPct(metrics.maxDrawdownPct));
    setText('#metric-turnover', Number(metrics.annualTurnoverX).toFixed(2) + '×');
    setText('#metric-period', (metrics.backtestStart || '—') + ' → ' + (metrics.backtestEnd || '—'));
    const evidence = document.querySelector('#evidence-v65');
    if (evidence) {
      evidence.textContent = state.language === 'zh'
        ? String(metrics.universeStocks || '—') + ' 只流动性核心股票 · ' + formatPct(metrics.netTotalReturnPct) + ' 净收益 · ' + Number(metrics.netSharpe).toFixed(2) + ' 净 Sharpe · ' + Number(metrics.annualTurnoverX).toFixed(2) + '× 换手'
        : String(metrics.universeStocks || '—') + '-stock liquid core · ' + formatPct(metrics.netTotalReturnPct) + ' net return · ' + Number(metrics.netSharpe).toFixed(2) + ' net Sharpe · ' + Number(metrics.annualTurnoverX).toFixed(2) + '× turnover';
    }
  }

  function renderPillar() {
    const group = I18N.pillars[state.pillar];
    const detail = group ? (group[state.language] || group.en) : null;
    if (!detail) return;
    setText('#pillar-stage', detail.stage); setText('#pillar-state', detail.state); setText('#pillar-title', detail.title);
    setText('#pillar-description', detail.description); setText('#pillar-output', detail.output); setText('#pillar-guardrail', detail.guardrail); setText('#pillar-note', detail.note);
    const status = document.querySelector('#pillar-state');
    if (status) status.style.color = detail.state === 'BLOCKED' || detail.state === '已阻塞' ? '#ffd28c' : '';
    document.querySelectorAll('.pillar-button').forEach((button) => {
      const active = button.dataset.pillar === state.pillar;
      button.classList.toggle('is-active', active); button.setAttribute('aria-selected', String(active));
    });
  }

  function renderStage() {
    const group = I18N.stages[state.stage];
    const detail = group ? (group[state.language] || group.en) : null;
    if (!detail) return;
    setText('#detail-stage', detail.stage); setText('#detail-state', detail.state); setText('#detail-title', detail.title);
    setText('#detail-description', detail.description); setText('#detail-input', detail.input); setText('#detail-evidence', detail.evidence);
    setText('#detail-stop', detail.stop); setText('#detail-quote', detail.quote);
    const stateElement = document.querySelector('#detail-state');
    const stateClass = detail.state === 'PASSED' || detail.state === '已通过' ? 'detail-state--done' : detail.state === 'OPEN' || detail.state === '开放' ? 'detail-state--open' : detail.state === 'BLOCKED' || detail.state === '已阻塞' ? 'detail-state--blocked' : 'detail-state--next';
    if (stateElement) stateElement.className = 'detail-state ' + stateClass;
    document.querySelectorAll('.stage-button').forEach((button) => {
      const active = button.dataset.stage === state.stage;
      button.classList.toggle('is-active', active); button.setAttribute('aria-selected', String(active));
    });
  }

  function setupCanvas(canvas) {
    const ratio = window.devicePixelRatio || 1;
    const width = Math.max(260, canvas.clientWidth || 900);
    const height = Math.max(190, canvas.clientHeight || 250);
    canvas.width = Math.floor(width * ratio); canvas.height = Math.floor(height * ratio);
    const ctx = canvas.getContext('2d'); ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    return { ctx, width, height, pad: { top:18, right:16, bottom:25, left:42 } };
  }

  function drawGrid(ctx, width, height, pad, min, max) {
    const y = (value) => pad.top + ((max - value) / Math.max(1, max - min)) * (height - pad.top - pad.bottom);
    ctx.font = '9px SFMono-Regular, Consolas, monospace'; ctx.textAlign = 'right';
    const step = max - min > 70 ? 20 : 10;
    for (let tick = Math.ceil(min / step) * step; tick <= max; tick += step) {
      const position = y(tick); ctx.strokeStyle = tick === 0 ? '#aebbb5' : '#e4e9e5'; ctx.lineWidth = tick === 0 ? 1.1 : 1;
      ctx.beginPath(); ctx.moveTo(pad.left, position); ctx.lineTo(width - pad.right, position); ctx.stroke();
      ctx.fillStyle = '#7d8d8a'; ctx.fillText((tick < 0 ? '−' : '') + Math.abs(tick) + '%', pad.left - 7, position + 3);
    }
    return y;
  }

  function drawDaily(canvas) {
    const points = Array.isArray(DATA.dailySeries) ? DATA.dailySeries : [];
    const geometry = setupCanvas(canvas); const ctx = geometry.ctx; const width = geometry.width; const height = geometry.height; const pad = geometry.pad;
    ctx.clearRect(0, 0, width, height); if (!points.length) return;
    const values = points.flatMap((point) => [point.v65NetReturnPct, point.v62NetReturnPct, point.spyReturnPct]).map(Number).filter(Number.isFinite);
    const min = Math.min(-5, Math.floor(Math.min(...values) / 10) * 10); const max = Math.max(10, Math.ceil(Math.max(...values) / 10) * 10);
    const y = drawGrid(ctx, width, height, pad, min, max); const chartWidth = width - pad.left - pad.right;
    const x = (index) => pad.left + index / Math.max(1, points.length - 1) * chartWidth;
    [{key:'v65NetReturnPct',color:'#e58b2f',line:2.1},{key:'v62NetReturnPct',color:'#2fa37d',line:1.45},{key:'spyReturnPct',color:'#5f8dd0',line:1.45}].forEach((series) => {
      ctx.strokeStyle = series.color; ctx.lineWidth = series.line; ctx.beginPath();
      points.forEach((point, index) => { const px = x(index); const py = y(Number(point[series.key]) || 0); if (!index) ctx.moveTo(px, py); else ctx.lineTo(px, py); }); ctx.stroke();
    });
    state.chartPoints = points.map((point, index) => Object.assign({}, point, { x:x(index) }));
    const years = [...new Set(points.map((point) => String(point.date).slice(0, 4)))]; const axis = document.querySelector('#chart-axis-note');
    if (axis) { axis.hidden = false; axis.innerHTML = years.map((year) => '<span>' + year + '</span>').join(''); axis.style.gridTemplateColumns = 'repeat(' + Math.max(1, years.length) + ', 1fr)'; }
    setText('#chart-title', state.language === 'zh' ? '日度累计收益 · V6.5 / V6.2 / SPY' : 'Daily cumulative return · V6.5 / V6.2 / SPY');
    setText('#chart-caption', text('chart.caption')); setText('#data-source', text('chart.source', { path:(DATA.generatedFrom || {}).v65Daily || 'daily_results.parquet', days:(DATA.metrics || {}).nDays || points.length }));
    const table = document.querySelector('#oos-table'); if (table) table.hidden = true;
  }

  function drawOos(canvas) {
    const windows = Array.isArray(DATA.oosWindows) ? DATA.oosWindows : []; const geometry = setupCanvas(canvas);
    const ctx = geometry.ctx; const width = geometry.width; const height = geometry.height; const pad = geometry.pad; ctx.clearRect(0, 0, width, height); if (!windows.length) return;
    const values = windows.map((item) => Number(item.netReturnPct)).filter(Number.isFinite); const min = Math.min(-10, Math.floor(Math.min(...values) / 10) * 10); const max = Math.max(10, Math.ceil(Math.max(...values) / 10) * 10);
    const y = drawGrid(ctx, width, height, pad, min, max); const baseline = y(0); const groupWidth = (width - pad.left - pad.right) / windows.length; const barWidth = Math.min(82, groupWidth * .55);
    ctx.font = '10px SFMono-Regular, Consolas, monospace'; ctx.textAlign = 'center';
    windows.forEach((item, index) => {
      const value = Number(item.netReturnPct) || 0; const barX = pad.left + groupWidth * index + (groupWidth - barWidth) / 2; const valueY = y(value); const top = Math.min(valueY, baseline); const barHeight = Math.max(2, Math.abs(valueY - baseline));
      ctx.fillStyle = value >= 0 ? '#2fa37d' : '#c86562'; ctx.fillRect(barX, top, barWidth, barHeight); ctx.fillStyle = '#38525a'; ctx.fillText(formatPct(value), barX + barWidth / 2, value >= 0 ? top - 7 : top + barHeight + 14); ctx.fillStyle = '#7d8d8a'; ctx.fillText(String(item.window), barX + barWidth / 2, height - 6);
    });
    state.chartPoints = []; const axis = document.querySelector('#chart-axis-note'); if (axis) axis.hidden = true;
    setText('#chart-title', state.language === 'zh' ? '样本外窗口 · V6.5' : 'Out-of-sample windows · V6.5'); setText('#chart-caption', text('chart.oosFootnote'));
    setText('#data-source', text('chart.source', { path:(DATA.generatedFrom || {}).v65Oos || 'oos_summary.csv', days:windows.reduce((sum, item) => sum + Number(item.nDays || 0), 0) }));
    const table = document.querySelector('#oos-table');
    if (table) {
      const rows = windows.map((item) => '<tr><td>' + item.window + '</td><td>' + formatPct(item.netReturnPct) + '</td><td>' + Number(item.netSharpe).toFixed(2) + '</td><td>' + formatPct(item.maxDrawdownPct) + '</td><td>' + Number(item.annualTurnoverX).toFixed(2) + '×</td><td>' + item.nDays + '</td></tr>').join('');
      table.innerHTML = '<table><thead><tr><th>' + text('chart.oosWindow') + '</th><th>' + text('chart.oosReturn') + '</th><th>' + text('chart.oosSharpe') + '</th><th>' + text('chart.oosDrawdown') + '</th><th>' + text('chart.oosTurnover') + '</th><th>' + text('chart.oosDays') + '</th></tr></thead><tbody>' + rows + '</tbody></table>'; table.hidden = false;
    }
  }

  function renderChart() {
    const canvas = document.querySelector('#window-chart'); if (!canvas) return;
    const tooltip = document.querySelector('#chart-tooltip'); if (tooltip) tooltip.hidden = true;
    if (state.chartMode === 'oos') drawOos(canvas); else drawDaily(canvas);
  }

  function setupChart() {
    document.querySelectorAll('.segment-button').forEach((button) => button.addEventListener('click', () => {
      state.chartMode = button.dataset.chartMode || 'nav'; document.querySelectorAll('.segment-button').forEach((candidate) => candidate.classList.toggle('is-selected', candidate === button)); renderChart();
    }));
    const canvas = document.querySelector('#window-chart'); const tooltip = document.querySelector('#chart-tooltip');
    if (canvas && tooltip) {
      canvas.addEventListener('mousemove', (event) => {
        if (state.chartMode !== 'nav' || !state.chartPoints.length) return;
        const rect = canvas.getBoundingClientRect(); const cursor = event.clientX - rect.left;
        const point = state.chartPoints.reduce((closest, candidate) => Math.abs(candidate.x - cursor) < Math.abs(closest.x - cursor) ? candidate : closest);
        tooltip.innerHTML = '<strong>' + point.date + '</strong><span>' + text('chart.v65') + ': ' + formatPct(point.v65NetReturnPct) + '</span><span>' + text('chart.v62') + ': ' + formatPct(point.v62NetReturnPct) + '</span><span>' + text('chart.spy') + ': ' + formatPct(point.spyReturnPct) + '</span>';
        tooltip.hidden = false; tooltip.style.left = Math.min(Math.max(8, cursor + 12), rect.width - 170) + 'px'; tooltip.style.top = Math.max(8, event.clientY - rect.top - 82) + 'px';
      });
      canvas.addEventListener('mouseleave', () => { tooltip.hidden = true; });
    }
    window.addEventListener('resize', renderChart);
  }

  function setupMenu() {
    const toggle = document.querySelector('#menu-toggle'); const nav = document.querySelector('#sidebar'); if (!toggle || !nav) return;
    toggle.addEventListener('click', () => { const open = nav.classList.toggle('is-open'); toggle.setAttribute('aria-expanded', String(open)); applyTranslations(); });
    nav.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => { nav.classList.remove('is-open'); toggle.setAttribute('aria-expanded', 'false'); applyTranslations(); }));
  }

  function setupScrollSpy() {
    const sections = [...document.querySelectorAll('main section[id]')]; const links = [...document.querySelectorAll('.nav-link')]; if (!('IntersectionObserver' in window)) return;
    const observer = new IntersectionObserver((entries) => entries.forEach((entry) => { if (entry.isIntersecting) links.forEach((link) => link.classList.toggle('is-active', link.getAttribute('href') === '#' + entry.target.id)); }), { rootMargin:'-40% 0px -50% 0px', threshold:0 });
    sections.forEach((section) => observer.observe(section));
  }

  function setupLanguage() {
    document.querySelectorAll('.language-button').forEach((button) => button.addEventListener('click', () => { state.language = button.dataset.lang === 'zh' ? 'zh' : 'en'; try { localStorage.setItem('showcase-language', state.language); } catch (error) {} applyTranslations(); populateMetrics(); }));
    try { const stored = localStorage.getItem('showcase-language'); if (stored === 'zh' || stored === 'en') state.language = stored; } catch (error) {}
  }
  function init() {
    setupLanguage(); setupMenu(); setupScrollSpy();
    document.querySelectorAll('.pillar-button').forEach((button) => button.addEventListener('click', () => { state.pillar = button.dataset.pillar || 'universe'; renderPillar(); }));
    document.querySelectorAll('.stage-button').forEach((button) => button.addEventListener('click', () => { state.stage = button.dataset.stage || 'discover'; renderStage(); }));
    setupChart(); populateMetrics(); applyTranslations();
  }
  init();
})();
