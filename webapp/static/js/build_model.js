const checkboxes = document.querySelectorAll(".predictor-checkbox");
const runBtn = document.getElementById("runModelBtn");
const selectionCount = document.getElementById("selectionCount");
const interactionA = document.getElementById("interactionA");
const interactionB = document.getElementById("interactionB");

let currentChart = null;

function updateSelectionCount() {
    const n = document.querySelectorAll(".predictor-checkbox:checked").length;
    selectionCount.textContent = `${n} predictor${n === 1 ? "" : "s"} selected`;
}
checkboxes.forEach(cb => cb.addEventListener("change", updateSelectionCount));

function getSelectedColumns() {
    return Array.from(document.querySelectorAll(".predictor-checkbox:checked")).map(cb => cb.value);
}

function getInteraction() {
    const a = interactionA.value, b = interactionB.value;
    if (a && b && a !== b) return [a, b];
    return null;
}

async function runModel() {
    const columns = getSelectedColumns();
    if (columns.length === 0) {
        alert("Select at least one predictor first.");
        return;
    }

    runBtn.textContent = "Running...";
    runBtn.disabled = true;

    try {
        const res = await fetch("/api/build-model", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ columns, interaction: getInteraction() }),
        });
        const data = await res.json();

        if (!res.ok) {
            alert(data.message || "Could not fit that combination.");
            return;
        }

        renderResults(data);
    } catch (e) {
        alert("Something went wrong running the model.");
        console.error(e);
    } finally {
        runBtn.textContent = "Run Model";
        runBtn.disabled = false;
    }
}
runBtn.addEventListener("click", runModel);

function renderResults(data) {
    // Thesis question
    document.getElementById("resultsSection").style.display = "block";
    document.getElementById("thesisQuestion").textContent = data.thesis.question || "";
    document.getElementById("thesisHypothesis").textContent = data.thesis.hypothesis || "";

    // Auto-drop notice
    const dropSection = document.getElementById("dropNotice");
    if (data.dropped_for_vif && data.dropped_for_vif.length > 0) {
        document.getElementById("dropNoticeText").textContent =
            `${data.dropped_for_vif.length} column${data.dropped_for_vif.length === 1 ? "" : "s"} automatically removed for high collinearity (VIF > 10): ${data.dropped_for_vif.join(", ")}`;
        dropSection.style.display = "block";
    } else {
        dropSection.style.display = "none";
    }

    // Diagnostics
    document.getElementById("diagnosticsSection").style.display = "grid";
    document.getElementById("resultR2").textContent = data.diagnostics.r_squared.toFixed(4);
    document.getElementById("resultAdjR2").textContent = data.diagnostics.adj_r_squared.toFixed(4);
    document.getElementById("resultAIC").textContent = data.diagnostics.aic.toFixed(1);
    document.getElementById("resultN").textContent = data.diagnostics.n_predictors;

    if (data.delta_vs_published) {
        document.getElementById("resultPubR2").textContent = data.delta_vs_published.published_r_squared.toFixed(4);
        const dr2 = data.delta_vs_published.r_squared_delta;
        document.getElementById("resultDeltaR2").textContent = (dr2 >= 0 ? "+" : "") + dr2.toFixed(4);
        const daic = data.delta_vs_published.aic_delta;
        document.getElementById("resultDeltaAIC").textContent = daic != null ? (daic >= 0 ? "+" : "") + daic.toFixed(1) : "—";
    }

    // Coefficient chart
    document.getElementById("coefSection").style.display = "block";
    const coefs = [...data.coefficients].sort((a, b) => Math.abs(b.coefficient) - Math.abs(a.coefficient));
    const ctx = document.getElementById("customCoefChart");
    if (currentChart) currentChart.destroy();
    const stale = Chart.getChart(ctx);
    if (stale) stale.destroy();
    currentChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: coefs.map(c => c.predictor),
            datasets: [{
                data: coefs.map(c => c.coefficient),
                backgroundColor: coefs.map(c => c.p_value < 0.05
                    ? (c.coefficient > 0 ? "#00884E" : "#C6394F")
                    : "rgba(91, 107, 99, 0.22)"),
                borderColor: coefs.map(c => c.p_value < 0.05 ? "transparent" : "rgba(91, 107, 99, 0.5)"),
                borderWidth: coefs.map(c => c.p_value < 0.05 ? 0 : 1),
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
                x: {
                    title: { display: true, text: "Coefficient (sqrt(y) scale) — solid = significant at p<0.05, faint = not significant", font: { size: 13 } },
                    grid: { color: "#DCE8E1" },
                    ticks: { font: { size: 12 } },
                },
                y: {
                    grid: { display: false },
                    ticks: { font: { size: 13, family: "'IBM Plex Mono', monospace" } },
                },
            },
        },
    });

    document.getElementById("resultsSection").scrollIntoView({ behavior: "smooth", block: "start" });
}
