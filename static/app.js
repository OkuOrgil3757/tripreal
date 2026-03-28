/* ── TripReal — Chart.js & Interactivity ──────────────────────────────── */

const COLORS = {
    flight: '#264653',
    hotel: '#e63946',
    food: '#e9c46a',
    transport: '#2a9d8f',
};

/* ── Compare Page: Stacked Bar Chart ─────────────────────────────────── */

function initCompareChart() {
    const canvas = document.getElementById('compareChart');
    if (!canvas || typeof compareData === 'undefined') return;

    const data = compareData;
    if (!data.length) return;

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: data.map(c => c.city),
            datasets: [
                {
                    label: 'Flight',
                    data: data.map(c => c.flight_price || c.avg_flight_usd),
                    backgroundColor: COLORS.flight,
                },
                {
                    label: 'Hotel',
                    data: data.map(c => c.hotel_total),
                    backgroundColor: COLORS.hotel,
                },
                {
                    label: 'Food',
                    data: data.map(c => c.food_total),
                    backgroundColor: COLORS.food,
                },
                {
                    label: 'Transport',
                    data: data.map(c => c.transport_total),
                    backgroundColor: COLORS.transport,
                },
            ],
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        font: { family: 'Inter', size: 12, weight: '500' },
                        padding: 16,
                        usePointStyle: true,
                        pointStyle: 'rectRounded',
                    },
                },
                tooltip: {
                    callbacks: {
                        label: function(ctx) {
                            return ctx.dataset.label + ': $' + ctx.raw.toLocaleString();
                        },
                        afterBody: function(tooltipItems) {
                            const idx = tooltipItems[0].dataIndex;
                            const city = compareData[idx];
                            return '\nTotal: $' + city.total.toLocaleString();
                        },
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    ticks: {
                        callback: v => '$' + v.toLocaleString(),
                        font: { family: 'Inter', size: 11 },
                    },
                    grid: { color: 'rgba(0,0,0,0.04)' },
                },
                y: {
                    stacked: true,
                    ticks: {
                        font: { family: 'Inter', size: 13, weight: '500' },
                    },
                    grid: { display: false },
                },
            },
        },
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
            labels: ['Flight', 'Hotel', 'Food', 'Transport'],
            datasets: [{
                data: [cityData.flight, hotelTotal, foodTotal, transportTotal],
                backgroundColor: [COLORS.flight, COLORS.hotel, COLORS.food, COLORS.transport],
                borderWidth: 2,
                borderColor: '#fff',
            }],
        },
        options: {
            responsive: true,
            cutout: '60%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        font: { family: 'Inter', size: 12, weight: '500' },
                        padding: 16,
                        usePointStyle: true,
                        pointStyle: 'rectRounded',
                    },
                },
                tooltip: {
                    callbacks: {
                        label: function(ctx) {
                            const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
                            const pct = ((ctx.raw / total) * 100).toFixed(1);
                            return ctx.label + ': $' + ctx.raw.toLocaleString() + ' (' + pct + '%)';
                        },
                    },
                },
            },
        },
    });
}

/* ── Compare Page: Pill Toggle ───────────────────────────────────────── */

function initPillToggles() {
    document.querySelectorAll('.pill').forEach(pill => {
        pill.addEventListener('click', function(e) {
            const checkbox = this.querySelector('input[type="checkbox"]');
            setTimeout(() => {
                this.classList.toggle('active', checkbox.checked);
            }, 0);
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

            // Update active tab
            tabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');

            // Show/hide sections
            sections.forEach(section => {
                if (region === 'all' || section.dataset.region === region) {
                    section.style.display = '';
                } else {
                    section.style.display = 'none';
                }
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

            // Toggle parent pill style
            this.parentElement.classList.toggle('inactive', !active);

            // Show/hide city pills in this region
            pills.forEach(pill => {
                if (pill.dataset.region === region) {
                    pill.style.display = active ? '' : 'none';
                    const innerCb = pill.querySelector('input[type="checkbox"]');
                    if (innerCb) {
                        innerCb.checked = active;
                        pill.classList.toggle('active', active);
                    }
                }
            });
        });
    });
}

/* ── Select All / Clear All (Compare Page) ─────────────────────────── */

function initSelectClear() {
    const selectAll = document.getElementById('selectAll');
    const clearAll = document.getElementById('clearAll');
    if (!selectAll || !clearAll) return;

    selectAll.addEventListener('click', function() {
        document.querySelectorAll('.city-pills .pill').forEach(pill => {
            if (pill.style.display === 'none') return;
            const cb = pill.querySelector('input[type="checkbox"]');
            if (cb) { cb.checked = true; pill.classList.add('active'); }
        });
    });

    clearAll.addEventListener('click', function() {
        document.querySelectorAll('.city-pills .pill').forEach(pill => {
            const cb = pill.querySelector('input[type="checkbox"]');
            if (cb) { cb.checked = false; pill.classList.remove('active'); }
        });
    });
}

/* ── Init ────────────────────────────────────────────────────────────── */

document.addEventListener('DOMContentLoaded', function() {
    initCompareChart();
    initDoughnutChart();
    initPillToggles();
    initRegionTabs();
    initRegionFilter();
    initSelectClear();
});
