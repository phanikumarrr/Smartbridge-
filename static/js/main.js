// Custom Frontend scripts and Plotly dashboards for Global Prosperity Predictor

document.addEventListener('DOMContentLoaded', () => {
    // 1. Sliders Synchronization
    const simSliders = [
        { id: 'life-expectancy', valId: 'life-exp-val' },
        { id: 'expected-schooling', valId: 'expected-sch-val' },
        { id: 'mean-schooling', valId: 'mean-sch-val' }
    ];

    simSliders.forEach(s => {
        const slider = document.getElementById(s.id);
        const display = document.getElementById(s.valId);
        if (slider && display) {
            slider.addEventListener('input', (e) => {
                display.textContent = parseFloat(e.target.value).toFixed(1);
            });
        }
    });

    // 2. Load Country Presets
    const countryPresetSelect = document.getElementById('country-preset');
    if (countryPresetSelect) {
        fetch('/api/countries')
            .then(res => res.json())
            .then(countries => {
                countries.forEach(c => {
                    const opt = document.createElement('option');
                    opt.value = c;
                    opt.textContent = c;
                    countryPresetSelect.appendChild(opt);
                });
            })
            .catch(err => console.error("Error fetching country list preset:", err));

        countryPresetSelect.addEventListener('change', (e) => {
            const countryName = e.target.value;
            if (countryName && countryName !== 'custom') {
                fetch(`/api/countries/${encodeURIComponent(countryName)}`)
                    .then(res => res.json())
                    .then(data => {
                        // Bind values to sliders
                        updateSliderValue('life-expectancy', 'life-exp-val', data.life_expectancy);
                        updateSliderValue('expected-schooling', 'expected-sch-val', data.expected_schooling);
                        updateSliderValue('mean-schooling', 'mean-sch-val', data.mean_schooling);
                        
                        const gniInput = document.getElementById('gni-per-capita');
                        if (gniInput) {
                            gniInput.value = Math.round(data.gni_per_capita);
                        }
                    })
                    .catch(err => console.error("Error fetching country data preset:", err));
            }
        });
    }

    function updateSliderValue(id, valId, val) {
        const slider = document.getElementById(id);
        const display = document.getElementById(valId);
        if (slider && display) {
            slider.value = val;
            display.textContent = parseFloat(val).toFixed(1);
        }
    }

    // 3. Form Submission (AJAX POST)
    const predictForm = document.getElementById('prosperity-predict-form');
    if (predictForm) {
        predictForm.addEventListener('submit', (e) => {
            e.preventDefault();
            
            const life_exp = parseFloat(document.getElementById('life-expectancy').value);
            const expected_sch = parseFloat(document.getElementById('expected-schooling').value);
            const mean_sch = parseFloat(document.getElementById('mean-schooling').value);
            const gni = parseFloat(document.getElementById('gni-per-capita').value);

            const payload = {
                life_expectancy: life_exp,
                expected_schooling: expected_sch,
                mean_schooling: mean_sch,
                gni_per_capita: gni
            };

            fetch('/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            })
            .then(res => res.json())
            .then(result => {
                if (result.success) {
                    renderPredictionResults(result);
                } else {
                    alert("Simulation error: " + result.error);
                }
            })
            .catch(err => {
                console.error("AJAX error:", err);
                alert("An error occurred during simulation running.");
            });
        });
    }

    // 4. Render Projections
    function renderPredictionResults(data) {
        const placeholder = document.getElementById('result-placeholder');
        const content = document.getElementById('result-content');
        if (placeholder && content) {
            placeholder.classList.add('hidden');
            content.classList.remove('hidden');
        }

        const scoreDisplay = document.getElementById('predicted-score');
        const tierBadge = document.getElementById('predicted-tier');
        
        scoreDisplay.textContent = data.prosperity_score.toFixed(3);
        tierBadge.textContent = data.tier + " Prosperity";
        
        // Reset classes and apply the tier color
        tierBadge.className = 'tier-status-badge';
        const classSuffix = data.tier.toLowerCase().replace(/ /g, '-');
        tierBadge.classList.add('tier-' + classSuffix);

        // Plotly Gauge Render
        renderWarmGaugeChart(data.prosperity_score, data.tier);

        // Set diagnostics text
        document.getElementById('diagnostics-text').innerHTML = data.diagnostic;

        // Set recommendations
        const recsBox = document.getElementById('recommendations-list');
        recsBox.innerHTML = '';
        data.recommendations.forEach(r => {
            const row = document.createElement('div');
            row.className = 'rec-item';
            row.innerHTML = `<i class="fa-solid fa-angles-right"></i> <span>${r}</span>`;
            recsBox.appendChild(row);
        });
    }

    // Warm-toned Gauge
    function renderWarmGaugeChart(score, tier) {
        let barColor = '#eab308'; // Default Gold
        if (tier === 'Very High') barColor = '#34d399';
        else if (tier === 'High') barColor = '#fb923c';
        else if (tier === 'Medium') barColor = '#facc15';
        else if (tier === 'Low') barColor = '#f87171';

        const data = [
            {
                type: "indicator",
                mode: "gauge+number",
                value: score,
                number: { font: { size: 1, color: "transparent" } }, // Hide default number
                gauge: {
                    axis: { range: [0.3, 1.0], tickwidth: 1, tickcolor: "#94a3b8" },
                    bar: { color: barColor, thickness: 0.35 },
                    bgcolor: "rgba(255, 255, 255, 0.03)",
                    borderwidth: 1,
                    bordercolor: "rgba(255,255,255,0.08)",
                    steps: [
                        { range: [0.3, 0.55], color: "rgba(248, 113, 113, 0.04)" },
                        { range: [0.55, 0.70], color: "rgba(250, 204, 21, 0.04)" },
                        { range: [0.70, 0.80], color: "rgba(251, 146, 60, 0.04)" },
                        { range: [0.80, 1.0], color: "rgba(52, 211, 153, 0.04)" }
                    ],
                    threshold: {
                        line: { color: "#fff", width: 2 },
                        thickness: 0.75,
                        value: score
                    }
                }
            }
        ];

        const layout = {
            width: 320,
            height: 170,
            margin: { t: 20, r: 20, l: 20, b: 20 },
            paper_bgcolor: "transparent",
            font: { color: "#f8fafc", family: "Space Grotesk, sans-serif" }
        };

        Plotly.newPlot('plotly-gauge-chart', data, layout, { responsive: true, displayModeBar: false });
    }

    // 5. Load Dashboard Analytics
    const canvasCheck = document.getElementById('plotly-bubble-chart');
    if (canvasCheck) {
        fetch('/api/data')
            .then(res => res.json())
            .then(data => {
                drawWarmDashboardCharts(data);
            })
            .catch(err => console.error("Error loading dashboard data:", err));
    }
});

// Tab Switcher
window.switchTab = function(tabId) {
    const tabTriggers = document.querySelectorAll('.tab-trigger');
    const tabPanels = document.querySelectorAll('.tab-panel');

    tabTriggers.forEach(t => {
        t.classList.remove('active');
        if (t.getAttribute('onclick').includes(tabId)) {
            t.classList.add('active');
        }
    });

    tabPanels.forEach(p => {
        p.classList.add('hidden');
        p.classList.remove('active');
    });

    const targetPanel = document.getElementById('tab-' + tabId);
    if (targetPanel) {
        targetPanel.classList.remove('hidden');
        targetPanel.classList.add('active');
    }
};

// Draw Plotly Dashboard Charts for Friend (Warm/Cyberpunk Orange-Gold Accent)
function drawWarmDashboardCharts(dataset) {
    // 1. Bubble Chart: GNI vs Life Exp vs Prosperity Score
    const bubbleTrace = {
        x: dataset.map(d => d.gni_per_capita),
        y: dataset.map(d => d.life_expectancy),
        text: dataset.map(d => `${d.country}<br>Prosperity Score: ${d.prosperity_score.toFixed(3)}`),
        mode: 'markers',
        marker: {
            size: dataset.map(d => d.expected_schooling),
            sizeref: 0.5,
            sizemode: 'area',
            color: dataset.map(d => d.prosperity_score),
            colorscale: 'YlOrRd', // Warm Yellow-Orange-Red
            showscale: true,
            colorbar: {
                title: 'Prosperity Score',
                thickness: 15,
                tickfont: { color: '#94a3b8' },
                titlefont: { color: '#94a3b8' }
            },
            opacity: 0.8,
            line: { width: 0.5, color: '#06070c' }
        }
    };

    const bubbleLayout = {
        paper_bgcolor: 'transparent',
        plot_bgcolor: 'rgba(255,255,255,0.01)',
        xaxis: {
            title: { text: 'Gross National Income per Capita (GNI PPP $)', font: { color: '#94a3b8' } },
            type: 'log',
            gridcolor: 'rgba(255,255,255,0.03)',
            tickfont: { color: '#94a3b8' }
        },
        yaxis: {
            title: { text: 'Life Expectancy at Birth (Years)', font: { color: '#94a3b8' } },
            gridcolor: 'rgba(255,255,255,0.03)',
            tickfont: { color: '#94a3b8' }
        },
        margin: { t: 15, r: 15, b: 45, l: 55 },
        hovermode: 'closest',
        font: { color: '#f8fafc', family: 'Space Grotesk' }
    };

    Plotly.newPlot('plotly-bubble-chart', [bubbleTrace], bubbleLayout, { responsive: true });

    // 2. Education Chart: EYS vs MYS (developed vs developing status)
    const devTrace = {
        x: dataset.filter(d => d.status === 'Developed').map(d => d.expected_schooling),
        y: dataset.filter(d => d.status === 'Developed').map(d => d.mean_schooling),
        text: dataset.filter(d => d.status === 'Developed').map(d => d.country),
        mode: 'markers',
        name: 'Developed Countries',
        marker: { color: '#ff5722', size: 9, opacity: 0.85, line: { color: '#06070c', width: 0.5 } } // Neon Orange
    };

    const developingTrace = {
        x: dataset.filter(d => d.status !== 'Developed').map(d => d.expected_schooling),
        y: dataset.filter(d => d.status !== 'Developed').map(d => d.mean_schooling),
        text: dataset.filter(d => d.status !== 'Developed').map(d => d.country),
        mode: 'markers',
        name: 'Developing Countries',
        marker: { color: '#eab308', size: 8, opacity: 0.8, line: { color: '#06070c', width: 0.5 } } // Warm Gold
    };

    const eduLayout = {
        paper_bgcolor: 'transparent',
        plot_bgcolor: 'rgba(255,255,255,0.01)',
        xaxis: {
            title: { text: 'Expected Years of Schooling (Years)', font: { color: '#94a3b8' } },
            gridcolor: 'rgba(255,255,255,0.03)',
            tickfont: { color: '#94a3b8' }
        },
        yaxis: {
            title: { text: 'Mean Years of Schooling (Years)', font: { color: '#94a3b8' } },
            gridcolor: 'rgba(255,255,255,0.03)',
            tickfont: { color: '#94a3b8' }
        },
        margin: { t: 15, r: 15, b: 45, l: 55 },
        legend: { font: { color: '#94a3b8' } },
        hovermode: 'closest',
        font: { color: '#f8fafc', family: 'Space Grotesk' }
    };

    Plotly.newPlot('plotly-education-chart', [devTrace, developingTrace], eduLayout, { responsive: true });

    // 3. Pie Chart: count of countries in each tier
    const scores = dataset.map(d => d.prosperity_score);
    const tierCounts = { 'Very High': 0, 'High': 0, 'Medium': 0, 'Low': 0 };
    scores.forEach(s => {
        if (s >= 0.8) tierCounts['Very High']++;
        else if (s >= 0.7) tierCounts['High']++;
        else if (s >= 0.55) tierCounts['Medium']++;
        else tierCounts['Low']++;
    });

    const pieTrace = {
        values: Object.values(tierCounts),
        labels: Object.keys(tierCounts),
        type: 'pie',
        hole: 0.45,
        marker: {
            colors: ['#34d399', '#fb923c', '#facc15', '#f87171'] // mint, warm orange, amber gold, light red
        },
        textfont: { color: '#fff' }
    };

    const pieLayout = {
        paper_bgcolor: 'transparent',
        margin: { t: 15, r: 15, b: 15, l: 15 },
        legend: { font: { color: '#94a3b8' } },
        font: { color: '#f8fafc', family: 'Space Grotesk' }
    };

    Plotly.newPlot('plotly-pie-chart', [pieTrace], pieLayout, { responsive: true });
}
