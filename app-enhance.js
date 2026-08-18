(() => {
  const titleSelector = [
    '[data-i18n="hero.title1"]',
    '[data-i18n="hero.title2"]',
    '.section-heading h2',
    '.signal-note h3',
    '#pillar-title',
    '#detail-title',
    '#chart-title',
    '.ledger-main h3',
    '.closeout-inner h2 span'
  ].join(',');

  function cleanTitle(value) {
    const characters = Array.from(value);
    const cleaned = characters.map((character, index) => {
      if (character === '.' && /\d/.test(characters[index - 1] || '') && /\d/.test(characters[index + 1] || '')) {
        return character;
      }
      if (character === '.' || /[，。！？；：、,!?;:"“”'‘’（）()—–·\/-]/u.test(character)) {
        return ' ';
      }
      return character;
    }).join('');
    return cleaned.replace(/\s+/g, ' ').trim();
  }

  function sanitizeTitles() {
    const zh = document.documentElement.lang === 'zh-CN';
    const attributionTitle = document.querySelector('#evidence .ledger-row:nth-child(4) h3');
    const attributionText = zh ? '516 个标的中覆盖 416 个' : '416 of 516 names';
    if (attributionTitle && attributionTitle.textContent !== attributionText) {
      attributionTitle.textContent = attributionText;
    }
    document.querySelectorAll(titleSelector).forEach((element) => {
      const cleaned = cleanTitle(element.textContent);
      if (cleaned !== element.textContent) element.textContent = cleaned;
    });
  }

  function syncUnkeyedLabels() {
    const zh = document.documentElement.lang === 'zh-CN';
    const artifact = document.querySelector('.artifact-topline > span:first-child');
    if (artifact) artifact.textContent = zh ? '产物 / gross_vs_net_pnl.png' : 'Artifact / gross_vs_net_pnl.png';

    const labels = zh ? ['V6.5 累计收益', 'V6.2 累计收益', 'SPY'] : ['V6.5 cumulative', 'V6.2 cumulative', 'SPY'];
    document.querySelectorAll('#chart-legend > span').forEach((item, index) => {
      const icon = item.querySelector('i');
      item.textContent = '';
      if (icon) item.appendChild(icon);
      const label = document.createElement('span');
      label.textContent = labels[index];
      item.appendChild(label);
    });
    sanitizeTitles();
  }

  let scheduled = false;
  const observer = new MutationObserver(() => {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(() => {
      scheduled = false;
      sanitizeTitles();
    });
  });
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });

  document.querySelectorAll('.language-button, .pillar-button, .stage-button, .segment-button, #menu-toggle, .nav-link').forEach((control) => {
    control.addEventListener('click', () => window.setTimeout(syncUnkeyedLabels, 0));
  });
  syncUnkeyedLabels();
})();
