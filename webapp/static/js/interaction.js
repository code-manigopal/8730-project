const interData = JSON.parse(document.getElementById("interaction-data").textContent);

const COLORS = { signal: "#00884E", negative: "#C6394F", muted: "#5B6B63", border: "#DCE8E1" };
Chart.defaults.font.family = "'IBM Plex Mono', monospace";
Chart.defaults.color = COLORS.muted;
Chart.defaults.borderColor = COLORS.border;

new Chart(document.getElementById("interactionChart"), {
    type: "line",
    data: {
        labels: interData.tuition_range.map(v => `$${Math.round(v).toLocaleString()}`),
        datasets: [
            {
                label: "AACSB-accredited",
                data: interData.predicted_accredited,
                borderColor: COLORS.signal,
                backgroundColor: "rgba(0, 136, 78, 0.08)",
                fill: false,
                tension: 0.3,
                pointRadius: 0,
                borderWidth: 2.5,
            },
            {
                label: "Not accredited",
                data: interData.predicted_non_accredited,
                borderColor: COLORS.negative,
                backgroundColor: "rgba(198, 57, 79, 0.08)",
                fill: false,
                tension: 0.3,
                pointRadius: 0,
                borderWidth: 2.5,
                borderDash: [5, 4],
            },
        ],
    },
    options: {
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: COLORS.muted } } },
        scales: {
            x: { title: { display: true, text: "International Tuition Fee (CAD)" }, grid: { color: COLORS.border }, ticks: { maxTicksLimit: 8 } },
            y: { title: { display: true, text: "Predicted PG Intl. Students" }, grid: { color: COLORS.border } },
        },
    },
});
