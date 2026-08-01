const rawData = JSON.parse(document.getElementById("results-data").textContent);

const COLORS = {
    signal: "#00884E",
    negative: "#C6394F",
    muted: "#5B6B63",
    border: "#DCE8E1",
    text: "#1A2B24",
};

Chart.defaults.font.family = "'IBM Plex Mono', monospace";
Chart.defaults.color = COLORS.muted;
Chart.defaults.borderColor = COLORS.border;

function buildCharts(data) {
    // ── 1. Significant predictor coefficients (horizontal bar) ──────────
    const sig = [...data.significant_predictors].sort((a, b) => Math.abs(b.coefficient) - Math.abs(a.coefficient));
    new Chart(document.getElementById("coefChart"), {
        type: "bar",
        data: {
            labels: sig.map(p => p.predictor),
            datasets: [{
                data: sig.map(p => p.coefficient),
                backgroundColor: sig.map(p => p.coefficient > 0 ? COLORS.signal : COLORS.negative),
                borderRadius: 4,
                barPercentage: 0.85,
                categoryPercentage: 0.85,
            }],
        },
        options: {
            indexAxis: "y",
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { title: { display: true, text: "Coefficient (sqrt(y) scale)", font: { size: 13 } }, grid: { color: COLORS.border }, ticks: { font: { size: 12 } } },
                y: { grid: { display: false }, ticks: { font: { size: 13, family: "'IBM Plex Mono', monospace" } } },
            },
        },
    });

    // ── 2. Actual vs Predicted (scatter with perfect-fit reference line) ─
    const av = data.charts.actual_vs_predicted;
    const points = av.actual.map((a, i) => ({ x: a, y: av.predicted[i] }));
    const maxVal = Math.max(...av.actual, ...av.predicted);
    new Chart(document.getElementById("fitChart"), {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "Universities",
                    data: points,
                    backgroundColor: "rgba(0, 136, 78, 0.25)",
                    pointRadius: 3,
                },
                {
                    label: "Perfect fit",
                    data: [{ x: 0, y: 0 }, { x: maxVal, y: maxVal }],
                    type: "line",
                    borderColor: COLORS.negative,
                    borderDash: [4, 4],
                    pointRadius: 0,
                    borderWidth: 1.5,
                },
            ],
        },
        options: {
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: COLORS.muted } } },
            scales: {
                x: { title: { display: true, text: "Actual PG Intl. Students" }, grid: { color: COLORS.border } },
                y: { title: { display: true, text: "Predicted" }, grid: { color: COLORS.border } },
            },
        },
    });

    // ── 3. Residuals vs Fitted ────────────────────────────────────────
    const rv = data.charts.residuals_vs_fitted;
    new Chart(document.getElementById("residChart"), {
        type: "scatter",
        data: {
            datasets: [{
                label: "Residual",
                data: rv.fitted.map((f, i) => ({ x: f, y: rv.residuals[i] })),
                backgroundColor: "rgba(0, 136, 78, 0.25)",
                pointRadius: 3,
            }],
        },
        options: {
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { title: { display: true, text: "Fitted (sqrt scale)" }, grid: { color: COLORS.border } },
                y: {
                    title: { display: true, text: "Residual" },
                    grid: { color: COLORS.border },
                    grace: "10%",
                },
            },
        },
    });

    // ── 4. Q-Q plot of residuals (theoretical vs sample quantiles) ──────
    const qq = data.charts.qq_plot;
    const qqLineX = [Math.min(...qq.theoretical), Math.max(...qq.theoretical)];
    const qqLineY = qqLineX.map(x => qq.line_slope * x + qq.line_intercept);
    new Chart(document.getElementById("qqChart"), {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "Residuals",
                    data: qq.theoretical.map((t, i) => ({ x: t, y: qq.sample[i] })),
                    backgroundColor: "rgba(0, 136, 78, 0.35)",
                    pointRadius: 3,
                },
                {
                    label: "Normal reference",
                    data: qqLineX.map((x, i) => ({ x, y: qqLineY[i] })),
                    type: "line",
                    borderColor: COLORS.negative,
                    borderDash: [4, 4],
                    pointRadius: 0,
                    borderWidth: 1.5,
                },
            ],
        },
        options: {
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: COLORS.muted } } },
            scales: {
                x: { title: { display: true, text: "Theoretical Quantiles" }, grid: { color: COLORS.border } },
                y: { title: { display: true, text: "Sample Quantiles" }, grid: { color: COLORS.border } },
            },
        },
    });

    // ── 5. DV distribution (raw vs sqrt, two histograms) ─────────────
    function histogram(values, binCount) {
        const min = Math.min(...values), max = Math.max(...values);
        const width = (max - min) / binCount || 1;
        const bins = new Array(binCount).fill(0);
        values.forEach(v => {
            let idx = Math.floor((v - min) / width);
            if (idx >= binCount) idx = binCount - 1;
            bins[idx]++;
        });
        return { labels: bins.map((_, i) => Math.round(min + i * width)), counts: bins };
    }
    const rawHist = histogram(data.charts.dv_distribution.raw, 20);
    new Chart(document.getElementById("dvChart"), {
        type: "bar",
        data: {
            labels: rawHist.labels,
            datasets: [{
                label: "Total PG International Students (raw)",
                data: rawHist.counts,
                backgroundColor: "rgba(228, 182, 94, 0.55)",
                borderRadius: 2,
            }],
        },
        options: {
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: COLORS.muted } } },
            scales: {
                x: { grid: { display: false }, ticks: { maxTicksLimit: 10 } },
                y: { grid: { color: COLORS.border } },
            },
        },
    });
}

buildCharts(rawData);

// ── Table toggle ──────────────────────────────────────────────────────
document.querySelectorAll(".toggle-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".toggle-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".data-table").forEach(t => t.classList.add("hidden"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.target).classList.remove("hidden");
    });
});

// ── Refresh button — re-fetches /api/results and reloads the page ─────
const refreshBtn = document.getElementById("refresh-btn");
if (refreshBtn) {
    refreshBtn.addEventListener("click", async () => {
        refreshBtn.classList.add("spinning");
        refreshBtn.textContent = "↻ Checking...";
        try {
            const res = await fetch("/api/results");
            if (res.ok) {
                location.reload();
            } else {
                refreshBtn.textContent = "No new data — rerun pipeline";
                setTimeout(() => { refreshBtn.textContent = "↻ Refresh data"; refreshBtn.classList.remove("spinning"); }, 2500);
            }
        } catch (e) {
            refreshBtn.textContent = "↻ Refresh failed";
            setTimeout(() => { refreshBtn.textContent = "↻ Refresh data"; refreshBtn.classList.remove("spinning"); }, 2500);
        }
    });
}