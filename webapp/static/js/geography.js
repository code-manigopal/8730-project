const cities = JSON.parse(document.getElementById("geo-data").textContent);

// ── Calibration for this specific map image ────────────────────────────
// world-map.gif is a standard equirectangular (Plate Carrée) projection.
// The Pacific is cut (not the standard -180/180 antimeridian) — Alaska's
// Aleutian tail visibly wraps onto both the left and right edges of the
// image, which places the seam at roughly -169°/+191° rather than ±180°.
// Vertical bounds match what the image actually shows: full Arctic
// (Svalbard visible near the top) down to the Southern Ocean, with no
// Antarctica landmass included.
//
// This is a best-effort calibration for this exact graphic, not a
// pixel-measured one — if any city looks visibly offset once you view
// the live page, tell me which one and I'll refine these four numbers.
const MAP_LON_MIN = -169;
const MAP_LON_MAX = 191;
const MAP_LAT_MIN = -58;
const MAP_LAT_MAX = 83;

function lonToPercentX(lon) {
    let l = lon;
    // normalize into the map's actual seam range, not the standard -180/180
    while (l < MAP_LON_MIN) l += 360;
    while (l > MAP_LON_MAX) l -= 360;
    return ((l - MAP_LON_MIN) / (MAP_LON_MAX - MAP_LON_MIN)) * 100;
}

function latToPercentY(lat) {
    return ((MAP_LAT_MAX - lat) / (MAP_LAT_MAX - MAP_LAT_MIN)) * 100;
}

const container = document.getElementById("mapContainer");
const tooltip = document.getElementById("mapTooltip");
const maxN = Math.max(...cities.map(c => c.n_universities), 1);

function renderMarkers() {
    container.querySelectorAll(".map-marker").forEach(el => el.remove());

    cities.forEach(c => {
        const marker = document.createElement("div");
        marker.className = "map-marker " + (c.residual < 0 ? "marker-over" : "marker-under");

        const size = 8 + (c.n_universities / maxN) * 22;
        marker.style.width = size + "px";
        marker.style.height = size + "px";
        marker.style.left = lonToPercentX(c.lon) + "%";
        marker.style.top = latToPercentY(c.lat) + "%";

        marker.addEventListener("mouseenter", (e) => {
            tooltip.textContent = `${c.city}, ${c.country} — avg ${Math.round(c.avg_actual)} students (residual ${c.residual > 0 ? "+" : ""}${Math.round(c.residual)})`;
            tooltip.style.display = "block";
        });
        marker.addEventListener("mousemove", (e) => {
            const rect = container.getBoundingClientRect();
            tooltip.style.left = (e.clientX - rect.left + 14) + "px";
            tooltip.style.top = (e.clientY - rect.top + 14) + "px";
        });
        marker.addEventListener("mouseleave", () => {
            tooltip.style.display = "none";
        });

        container.appendChild(marker);
    });
}

const img = document.getElementById("mapImage");
if (img.complete) {
    renderMarkers();
} else {
    img.addEventListener("load", renderMarkers);
}

