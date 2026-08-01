const cities = JSON.parse(document.getElementById("geo-data").textContent);

const COLORS = { over: "#C6394F", under: "#00884E", muted: "#5B6B63", border: "#DCE8E1" };
Chart.defaults.font.family = "'IBM Plex Mono', monospace";
Chart.defaults.color = COLORS.muted;
Chart.defaults.borderColor = COLORS.border;

const maxN = Math.max(...cities.map(c => c.n_universities), 1);

new Chart(document.getElementById("geoChart"), {
    type: "bubble",
    data: {
        datasets: [{
            label: "Cities",
            data: cities.map(c => ({
                x: c.lon,
                y: c.lat,
                r: 5 + (c.n_universities / maxN) * 18,
                city: c.city,
                country: c.country,
                avg_actual: c.avg_actual,
                residual: c.residual,
            })),
            backgroundColor: cities.map(c =>
                c.residual < 0 ? "rgba(198, 57, 79, 0.45)" : "rgba(0, 136, 78, 0.45)"
            ),
            borderColor: cities.map(c =>
                c.residual < 0 ? COLORS.over : COLORS.under
            ),
            borderWidth: 1,
        }],
    },
    options: {
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: {
                callbacks: {
                    label: (ctx) => {
                        const d = ctx.raw;
                        return `${d.city}, ${d.country} — avg ${Math.round(d.avg_actual)} students (residual ${d.residual > 0 ? "+" : ""}${Math.round(d.residual)})`;
                    },
                },
            },
        },
        scales: {
            x: { title: { display: true, text: "Longitude" }, grid: { color: COLORS.border }, min: -170, max: 170 },
            y: { title: { display: true, text: "Latitude" }, grid: { color: COLORS.border }, min: -60, max: 75 },
        },
    },
});
