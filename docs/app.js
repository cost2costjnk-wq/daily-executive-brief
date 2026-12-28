let archiveData = null;

function esc(str) {
  return String(str ?? '').replace(/[&<>"']/g, s => ({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
  }[s]));
}

function setTab(tabName) {
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tabName));
  document.querySelectorAll('.tab-view').forEach(v => v.classList.toggle('hidden', v.id !== 'view-' + tabName));
}

function renderDaily() {
  const q = (document.getElementById('search-input')?.value || '').toLowerCase().trim();
  const riskFilter = document.getElementById('risk-filter')?.value || '';
  const container = document.getElementById('daily-grid');
  const items = [...(archiveData.editions || [])].reverse().filter(ed => {
    const hay = `${ed.date} ${ed.book_title} ${ed.book_category} ${ed.marketing_name} ${ed.capital_name} ${ed.capital_risk_tier}`.toLowerCase();
    const okQ = !q || hay.includes(q);
    const okR = !riskFilter || ed.capital_risk_tier.includes(riskFilter);
    return okQ && okR;
  });
  if (!items.length) {
    container.innerHTML = '<div class="panel"><p>No matching editions found.</p></div>';
    return;
  }
  container.innerHTML = items.map(ed => `
    <article class="card">
      <a href="reports/daily/${esc(ed.date)}/index.html">
        <img src="reports/daily/${esc(ed.date)}/hero-card.png" alt="Edition #${ed.edition_number} cover poster" loading="lazy" />
      </a>
      <div class="card-body">
        <div class="card-date mono">Edition #${String(ed.edition_number).padStart(3,'0')} · ${esc(ed.date)}</div>
        <h3>${esc(ed.book_title)}</h3>
        <ul class="card-list">
          <li><strong>Marketing:</strong> ${esc(ed.marketing_name)} (${Number(ed.marketing_impact).toFixed(1)}/10)</li>
          <li><strong>Capital:</strong> ${esc(ed.capital_name)} (${esc(ed.capital_risk_tier)})</li>
          <li><strong>Illustrative Rate:</strong> ${Number(ed.capital_rate_pct).toFixed(1)}% / yr</li>
        </ul>
      </div>
      <div class="card-foot">
        <a href="reports/daily/${esc(ed.date)}/index.html">Read Full Report →</a>
        <a href="reports/daily/${esc(ed.date)}/report.pdf" download>PDF</a>
      </div>
    </article>
  `).join('');
}

function renderWeekly() {
  const container = document.getElementById('weekly-grid');
  const weeks = [...(archiveData.weekly_recaps || [])].reverse();
  if (!weeks.length) {
    container.innerHTML = '<div class="panel"><p>No weekly recaps generated yet. Recaps publish automatically every Sunday at 8:00 AM NPT.</p></div>';
    return;
  }
  container.innerHTML = weeks.map(w => `
    <article class="card">
      <a href="reports/weekly/${esc(w.week_label)}/index.html">
        <img src="reports/weekly/${esc(w.week_label)}/weekly-card.png" alt="Weekly recap ${esc(w.week_label)}" loading="lazy" />
      </a>
      <div class="card-body">
        <div class="card-date mono">${esc(w.week_label)} · ${esc(w.days_covered)} Days</div>
        <h3>${esc(w.start_date)} → ${esc(w.end_date)}</h3>
        <ul class="card-list">
          <li><strong>Avg Marketing Impact:</strong> ${Number(w.avg_marketing_impact).toFixed(1)} / 10</li>
          <li><strong>Avg Capital Benchmark:</strong> ${Number(w.avg_capital_rate_pct).toFixed(1)}% / yr</li>
        </ul>
      </div>
      <div class="card-foot">
        <a href="reports/weekly/${esc(w.week_label)}/index.html">Open Weekly Recap →</a>
        <a href="reports/weekly/${esc(w.week_label)}/weekly-recap.pdf" download>PDF</a>
      </div>
    </article>
  `).join('');
}

function renderLedger() {
  const tbody = document.getElementById('ledger-body');
  const rows = [...(archiveData.editions || [])].reverse();
  tbody.innerHTML = rows.map(ed => `
    <tr>
      <td class="mono">${esc(ed.date)}</td>
      <td><strong>${esc(ed.book_title)}</strong> <span class="badge-used mono">${esc(ed.book_id)}</span></td>
      <td>${esc(ed.marketing_name)} <span class="badge-used mono">${esc(ed.marketing_id)}</span></td>
      <td>${esc(ed.capital_name)} <span class="badge-used mono">${esc(ed.capital_id)}</span></td>
    </tr>
  `).join('');
}

async function init() {
  if (window.__ARCHIVE_DATA__) {
    archiveData = window.__ARCHIVE_DATA__;
  } else {
    const res = await fetch('archive-data.json');
    archiveData = await res.json();
  }
  document.querySelectorAll('.tab').forEach(b => b.addEventListener('click', () => setTab(b.dataset.tab)));
  document.getElementById('search-input')?.addEventListener('input', renderDaily);
  document.getElementById('risk-filter')?.addEventListener('change', renderDaily);
  renderDaily();
  renderWeekly();
  renderLedger();
}
init();
