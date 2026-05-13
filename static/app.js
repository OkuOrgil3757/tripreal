/* ── TripReal — Chart.js & Interactivity ──────────────────────────────── */

const COLORS = {
    flight:    '#264653',
    hotel:     '#e63946',
    food:      '#e9c46a',
    transport: '#2a9d8f',
    value:     '#6a4c93',
    scatter:   '#f4a261',
};

const PALETTE = [
    '#264653','#e63946','#2a9d8f','#e9c46a','#f4a261','#6a4c93',
    '#457b9d','#a8dadc','#e76f51','#52b788','#b5838d','#ffb703',
    '#023e8a','#80b918','#d62828','#023047','#8338ec','#06d6a0',
];

/* ── Helpers ─────────────────────────────────────────────────────────── */

function fmtUSD(v) { return '$' + Math.round(v).toLocaleString(); }

function makeGradient(ctx, color, alpha1 = 0.9, alpha2 = 0.5) {
    const grad = ctx.createLinearGradient(0, 0, 0, 400);
    const hex = color.replace('#','');
    const r = parseInt(hex.slice(0,2),16), g = parseInt(hex.slice(2,4),16), b = parseInt(hex.slice(4,6),16);
    grad.addColorStop(0, `rgba(${r},${g},${b},${alpha1})`);
    grad.addColorStop(1, `rgba(${r},${g},${b},${alpha2})`);
    return grad;
}

/* ── Chart Tab Switcher ──────────────────────────────────────────────── */

function initChartTabs() {
    const tabs = document.querySelectorAll('.chart-tab');
    const panels = document.querySelectorAll('.chart-panel');
    if (!tabs.length) return;

    tabs.forEach(tab => {
        tab.addEventListener('click', function() {
            tabs.forEach(t => t.classList.remove('active'));
            panels.forEach(p => p.classList.remove('active'));
            this.classList.add('active');
            const panelId = 'panel-' + this.dataset.chart;
            const panel = document.getElementById(panelId);
            if (panel) panel.classList.add('active');
        });
    });
}

/* ── 1. Total Cost Bar Chart ─────────────────────────────────────────── */

function initTotalCostChart() {
    const canvas = document.getElementById('totalCostChart');
    if (!canvas || typeof compareData === 'undefined' || !compareData.length) return;

    const sorted = [...compareData].sort((a, b) => a.total - b.total);
    const ctx = canvas.getContext('2d');

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: sorted.map(c => c.city),
            datasets: [
                {
                    label: 'Flight',
                    data: sorted.map(c => c.flight_price || c.avg_flight_usd),
                    backgroundColor: COLORS.flight,
                    borderRadius: { topLeft: 0, topRight: 0 },
                },
                {
                    label: 'Hotel',
                    data: sorted.map(c => c.hotel_total),
                    backgroundColor: COLORS.hotel,
                },
                {
                    label: 'Food',
                    data: sorted.map(c => c.food_total),
                    backgroundColor: COLORS.food,
                },
                {
                    label: 'Transport',
                    data: sorted.map(c => c.transport_total),
                    backgroundColor: COLORS.transport,
                    borderRadius: { topLeft: 4, topRight: 4 },
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { font: { family: 'Inter', size: 12, weight: '500' }, padding: 16, usePointStyle: true },
                },
                tooltip: {
                    callbacks: {
                        label: ctx => ' ' + ctx.dataset.label + ': ' + fmtUSD(ctx.raw),
                        afterBody: items => {
                            const city = sorted[items[0].dataIndex];
                            return ['', 'Total: ' + fmtUSD(city.total)];
                        },
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    ticks: { font: { family: 'Inter', size: 11 } },
                    grid: { display: false },
                },
                y: {
                    stacked: true,
                    ticks: { callback: v => fmtUSD(v), font: { family: 'Inter', size: 11 } },
                    grid: { color: 'rgba(0,0,0,0.05)' },
                },
            },
        },
    });
}

/* ── 2. Per-Category Grouped Bar ─────────────────────────────────────── */

function initCategoryChart() {
    const canvas = document.getElementById('categoryChart');
    if (!canvas || typeof compareData === 'undefined' || !compareData.length) return;

    const sorted = [...compareData].sort((a, b) => a.total - b.total);

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: sorted.map(c => c.city),
            datasets: [
                {
                    label: 'Flight',
                    data: sorted.map(c => c.flight_price || c.avg_flight_usd),
                    backgroundColor: COLORS.flight + 'cc',
                    borderColor: COLORS.flight,
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Hotel (' + compareDays + 'n)',
                    data: sorted.map(c => c.hotel_total),
                    backgroundColor: COLORS.hotel + 'cc',
                    borderColor: COLORS.hotel,
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Food (' + compareDays + 'd)',
                    data: sorted.map(c => c.food_total),
                    backgroundColor: COLORS.food + 'cc',
                    borderColor: COLORS.food,
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Transport (' + compareDays + 'd)',
                    data: sorted.map(c => c.transport_total),
                    backgroundColor: COLORS.transport + 'cc',
                    borderColor: COLORS.transport,
                    borderWidth: 1,
                    borderRadius: 4,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { font: { family: 'Inter', size: 12, weight: '500' }, padding: 16, usePointStyle: true },
                },
                tooltip: {
                    callbacks: {
                        label: ctx => ' ' + ctx.dataset.label + ': ' + fmtUSD(ctx.raw),
                    },
                },
            },
            scales: {
                x: { ticks: { font: { family: 'Inter', size: 11 } }, grid: { display: false } },
                y: {
                    ticks: { callback: v => fmtUSD(v), font: { family: 'Inter', size: 11 } },
                    grid: { color: 'rgba(0,0,0,0.05)' },
                },
            },
        },
    });
}

/* ── 3. Daily Spend Chart ─────────────────────────────────────────────── */

function initDailyChart() {
    const canvas = document.getElementById('dailyChart');
    if (!canvas || typeof compareData === 'undefined' || !compareData.length) return;

    const sorted = [...compareData].sort((a, b) =>
        (a.avg_food_per_day_usd + a.avg_transport_per_day_usd) - (b.avg_food_per_day_usd + b.avg_transport_per_day_usd)
    );

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: sorted.map(c => c.city),
            datasets: [
                {
                    label: 'Food / day',
                    data: sorted.map(c => c.avg_food_per_day_usd),
                    backgroundColor: COLORS.food,
                    borderRadius: { topLeft: 0, topRight: 0 },
                },
                {
                    label: 'Transport / day',
                    data: sorted.map(c => c.avg_transport_per_day_usd),
                    backgroundColor: COLORS.transport,
                    borderRadius: { topLeft: 4, topRight: 4 },
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { font: { family: 'Inter', size: 12, weight: '500' }, padding: 16, usePointStyle: true },
                },
                tooltip: {
                    callbacks: {
                        label: ctx => ' ' + ctx.dataset.label + ': ' + fmtUSD(ctx.raw),
                        afterBody: items => {
                            const c = sorted[items[0].dataIndex];
                            const daily = c.avg_food_per_day_usd + c.avg_transport_per_day_usd;
                            return ['', 'Daily total: ' + fmtUSD(daily), compareDays + '-day on-ground: ' + fmtUSD(daily * compareDays)];
                        },
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    ticks: { font: { family: 'Inter', size: 11 } },
                    grid: { display: false },
                },
                y: {
                    stacked: true,
                    ticks: { callback: v => fmtUSD(v), font: { family: 'Inter', size: 11 } },
                    grid: { color: 'rgba(0,0,0,0.05)' },
                    title: { display: true, text: 'USD per day', font: { family: 'Inter', size: 11 }, color: '#6b7280' },
                },
            },
        },
    });
}

/* ── 4. Value Score Chart ─────────────────────────────────────────────── */

function initValueChart() {
    const canvas = document.getElementById('valueChart');
    if (!canvas || typeof compareData === 'undefined' || !compareData.length) return;

    const withScore = compareData.map(c => ({
        ...c,
        valueScore: c.safety_index ? Math.round((c.safety_index / c.total) * 10000) / 10 : 0,
    })).sort((a, b) => b.valueScore - a.valueScore);

    const colors = withScore.map((_, i) => PALETTE[i % PALETTE.length]);

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: withScore.map(c => c.city),
            datasets: [{
                label: 'Value Score',
                data: withScore.map(c => c.valueScore),
                backgroundColor: colors.map(c => c + 'cc'),
                borderColor: colors,
                borderWidth: 1,
                borderRadius: 6,
            }],
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: ctx => {
                            const c = withScore[ctx.dataIndex];
                            return [
                                ' Value Score: ' + ctx.raw,
                                ' Safety Index: ' + (c.safety_index ? c.safety_index.toFixed(0) : 'N/A'),
                                ' Total Cost: ' + fmtUSD(c.total),
                            ];
                        },
                    },
                },
            },
            scales: {
                x: {
                    ticks: { font: { family: 'Inter', size: 11 } },
                    grid: { color: 'rgba(0,0,0,0.05)' },
                    title: { display: true, text: 'Value Score (Safety ÷ Cost × 10,000)', font: { family: 'Inter', size: 11 }, color: '#6b7280' },
                },
                y: {
                    ticks: { font: { family: 'Inter', size: 12, weight: '500' } },
                    grid: { display: false },
                },
            },
        },
    });
}

/* ── 5. Safety vs Cost Scatter ───────────────────────────────────────── */

function initScatterChart() {
    const canvas = document.getElementById('scatterChart');
    if (!canvas || typeof compareData === 'undefined' || !compareData.length) return;

    const points = compareData.filter(c => c.safety_index).map((c, i) => ({
        x: Math.round(c.total),
        y: c.safety_index,
        label: c.city,
        color: PALETTE[i % PALETTE.length],
    }));

    new Chart(canvas, {
        type: 'scatter',
        data: {
            datasets: points.map(p => ({
                label: p.label,
                data: [{ x: p.x, y: p.y }],
                backgroundColor: p.color + 'bb',
                borderColor: p.color,
                borderWidth: 2,
                pointRadius: 10,
                pointHoverRadius: 13,
            })),
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: ctx => {
                            return ctx.dataset.label + ' — Cost: ' + fmtUSD(ctx.parsed.x) + ' | Safety: ' + ctx.parsed.y.toFixed(0);
                        },
                    },
                },
            },
            scales: {
                x: {
                    ticks: { callback: v => fmtUSD(v), font: { family: 'Inter', size: 11 } },
                    grid: { color: 'rgba(0,0,0,0.05)' },
                    title: { display: true, text: 'Total Trip Cost (USD)', font: { family: 'Inter', size: 12 }, color: '#374151' },
                },
                y: {
                    ticks: { font: { family: 'Inter', size: 11 } },
                    grid: { color: 'rgba(0,0,0,0.05)' },
                    title: { display: true, text: 'Safety Index (0–100)', font: { family: 'Inter', size: 12 }, color: '#374151' },
                    min: 0, max: 100,
                },
            },
        },
        plugins: [{
            afterDraw(chart) {
                const ctx2 = chart.ctx;
                chart.data.datasets.forEach((ds, i) => {
                    const meta = chart.getDatasetMeta(i);
                    if (!meta.hidden && meta.data.length) {
                        const pt = meta.data[0];
                        ctx2.save();
                        ctx2.font = '600 11px Inter, sans-serif';
                        ctx2.fillStyle = '#374151';
                        ctx2.textAlign = 'center';
                        ctx2.fillText(ds.label, pt.x, pt.y - 14);
                        ctx2.restore();
                    }
                });
            },
        }],
    });
}

/* ── City Detail: Doughnut Chart ─────────────────────────────────────── */

function initDoughnutChart() {
    const canvas = document.getElementById('doughnutChart');
    if (!canvas || typeof cityData === 'undefined') return;

    const hotelTotal = cityData.hotel * 7;
    const foodTotal = cityData.food * 7;
    const transportTotal = cityData.transport * 7;

    new Chart(canvas, {
        type: 'doughnut',
        data: {
            labels: ['Flight', 'Hotel (7n)', 'Food (7d)', 'Transport (7d)'],
            datasets: [{
                data: [cityData.flight, hotelTotal, foodTotal, transportTotal],
                backgroundColor: [COLORS.flight, COLORS.hotel, COLORS.food, COLORS.transport],
                borderWidth: 3,
                borderColor: '#fff',
                hoverOffset: 8,
            }],
        },
        options: {
            responsive: true,
            cutout: '62%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { font: { family: 'Inter', size: 12, weight: '500' }, padding: 16, usePointStyle: true },
                },
                tooltip: {
                    callbacks: {
                        label: ctx => {
                            const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
                            const pct = ((ctx.raw / total) * 100).toFixed(1);
                            return ' ' + ctx.label + ': ' + fmtUSD(ctx.raw) + ' (' + pct + '%)';
                        },
                    },
                },
            },
        },
    });
}

/* ── Heatmap Coloring ────────────────────────────────────────────────── */

function applyHeatmap() {
    const cols = ['flight', 'hotel', 'food', 'transport', 'meal', 'beer', 'coffee', 'cocktail', 'hostel'];
    cols.forEach(col => {
        const cells = document.querySelectorAll(`.heat-cell[data-col="${col}"]`);
        const vals = [...cells].map(c => parseFloat(c.dataset.val)).filter(v => !isNaN(v));
        if (!vals.length) return;
        const min = Math.min(...vals), max = Math.max(...vals), range = max - min || 1;

        cells.forEach(cell => {
            const v = parseFloat(cell.dataset.val);
            if (isNaN(v)) return;
            const t = (v - min) / range; // 0 = cheapest, 1 = most expensive
            // green → yellow → red
            let r, g, b;
            if (t < 0.5) {
                r = Math.round(t * 2 * 255); g = 200; b = 80;
            } else {
                r = 230; g = Math.round((1 - (t - 0.5) * 2) * 160 + 40); b = 50;
            }
            cell.style.backgroundColor = `rgba(${r},${g},${b},0.18)`;
            cell.style.color = t > 0.7 ? '#b91c1c' : t < 0.3 ? '#166534' : '#374151';
            cell.style.fontWeight = t > 0.8 || t < 0.2 ? '700' : '500';
        });

        // Color total column
        const totalCells = document.querySelectorAll('.heat-total');
        const totals = [...totalCells].map(c => {
            return parseFloat(c.textContent.replace(/[$,]/g, ''));
        }).filter(v => !isNaN(v));
        if (!totals.length) return;
        const tMin = Math.min(...totals), tMax = Math.max(...totals), tRange = tMax - tMin || 1;
        totalCells.forEach(cell => {
            const v = parseFloat(cell.textContent.replace(/[$,]/g, ''));
            if (isNaN(v)) return;
            const t = (v - tMin) / tRange;
            let r, g, b;
            if (t < 0.5) { r = Math.round(t * 2 * 200); g = 180; b = 80; }
            else { r = 220; g = Math.round((1 - (t - 0.5) * 2) * 140 + 40); b = 50; }
            cell.style.backgroundColor = `rgba(${r},${g},${b},0.15)`;
        });
    });
}

/* ── Compare Page: Pill Toggle ───────────────────────────────────────── */

function initPillToggles() {
    document.querySelectorAll('.pill').forEach(pill => {
        pill.addEventListener('click', function() {
            const checkbox = this.querySelector('input[type="checkbox"]');
            setTimeout(() => { this.classList.toggle('active', checkbox.checked); }, 0);
        });
    });
}

/* ── Region Tabs (Landing Page) ──────────────────────────────────────── */

function initRegionTabs() {
    const tabs = document.querySelectorAll('.region-tab');
    const sections = document.querySelectorAll('.region-section');
    if (!tabs.length) return;

    tabs.forEach(tab => {
        tab.addEventListener('click', function() {
            const region = this.dataset.region;
            tabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');
            sections.forEach(section => {
                section.style.display = (region === 'all' || section.dataset.region === region) ? '' : 'none';
            });
        });
    });
}

/* ── Region Filter (Compare Page) ────────────────────────────────────── */

function initRegionFilter() {
    const checkboxes = document.querySelectorAll('.region-filter-checkbox');
    const pills = document.querySelectorAll('.pill[data-region]');
    if (!checkboxes.length) return;

    checkboxes.forEach(cb => {
        cb.addEventListener('change', function() {
            const region = this.dataset.region;
            const active = this.checked;
            this.parentElement.classList.toggle('inactive', !active);
            pills.forEach(pill => {
                if (pill.dataset.region === region) {
                    pill.style.display = active ? '' : 'none';
                    const innerCb = pill.querySelector('input[type="checkbox"]');
                    if (innerCb) { innerCb.checked = active; pill.classList.toggle('active', active); }
                }
            });
        });
    });
}

/* ── Select All / Clear All ─────────────────────────────────────────── */

function initSelectClear() {
    const selectAll = document.getElementById('selectAll');
    const clearAll = document.getElementById('clearAll');
    if (!selectAll || !clearAll) return;

    selectAll.addEventListener('click', () => {
        document.querySelectorAll('.city-pills .pill').forEach(pill => {
            if (pill.style.display === 'none') return;
            const cb = pill.querySelector('input[type="checkbox"]');
            if (cb) { cb.checked = true; pill.classList.add('active'); }
        });
    });

    clearAll.addEventListener('click', () => {
        document.querySelectorAll('.city-pills .pill').forEach(pill => {
            const cb = pill.querySelector('input[type="checkbox"]');
            if (cb) { cb.checked = false; pill.classList.remove('active'); }
        });
    });
}

/* ── Init ────────────────────────────────────────────────────────────── */

document.addEventListener('DOMContentLoaded', function() {
    initChartTabs();
    initTotalCostChart();
    initCategoryChart();
    initDailyChart();
    initValueChart();
    initScatterChart();
    initDoughnutChart();
    initPillToggles();
    initRegionTabs();
    initRegionFilter();
    initSelectClear();
    applyHeatmap();
});
