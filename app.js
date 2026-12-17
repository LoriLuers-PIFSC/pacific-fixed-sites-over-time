const map = L.map("map").setView([0.193, -176.479], 12);
L.tileLayer(
  "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
  { attribution: "Tiles &copy; Esri" }
).addTo(map);

let allSites = [];
let selectedSite = null;
let currentMode = "photos"; // "photos" | "orthos"
let orthoLayout = "grid";   // "grid" | "crossfade"
let fadeFrames = [];        // [{ year, thumb, tif }]
let fadeLayers = [];        // <img> elements
let playTimer = null;
const markers = {};

async function init() {
  const res = await fetch("sites.json");
  allSites = await res.json();

  const islands = [...new Set(allSites.map((s) => s.island))].sort();
  const islandFilter = document.getElementById("islandFilter");
  islands.forEach((isl) => {
    const opt = document.createElement("option");
    opt.value = isl;
    opt.textContent = isl;
    islandFilter.appendChild(opt);
  });

  renderSites(allSites);

  if (allSites.length > 0) {
    const bounds = L.latLngBounds(allSites.map((s) => [s.lat, s.lon]));
    map.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 });
  }
}

function renderSites(sites) {
  const listEl = document.getElementById("siteList");
  listEl.innerHTML = "";

  Object.values(markers).forEach((m) => map.removeLayer(m));

  sites.forEach((site) => {
    const p18 = site.photos_2018 || [];
    const p23 = site.photos_2023 || [];
    const p26 = site.photos_2026 || [];
    const yearsCount =
      (p18.length > 0 ? 1 : 0) +
      (p23.length > 0 ? 1 : 0) +
      (p26.length > 0 ? 1 : 0);

    const color =
      yearsCount === 3 ? "#22c55e" : yearsCount === 2 ? "#38bdf8" : "#eab308";

    const marker = L.circleMarker([site.lat, site.lon], {
      radius: 7,
      fillColor: color,
      color: "#fff",
      weight: 1.5,
      fillOpacity: 0.9,
    }).addTo(map);

    marker.bindTooltip(
      `${site.site_id} (${p18.length} / ${p23.length} / ${p26.length})`
    );
    marker.on("click", () => selectSite(site));
    markers[site.site_id] = marker;

    const pill18 = `<span class="pill ${p18.length > 0 ? "active-18" : ""}">18</span>`;
    const pill23 = `<span class="pill ${p23.length > 0 ? "active-23" : ""}">23</span>`;
    const pill26 = `<span class="pill ${p26.length > 0 ? "active-26" : ""}">26</span>`;

    const item = document.createElement("div");
    item.className = "site-item";
    item.dataset.id = site.site_id;
    item.innerHTML = `
      <div>
        <div>${site.site_id}</div>
        <div class="site-meta">${site.island}</div>
      </div>
      <div class="pills" title="Photos: 2018 (${p18.length}), 2023 (${p23.length}), 2026 (${p26.length})">
        ${pill18}${pill23}${pill26}
      </div>
    `;
    item.addEventListener("click", () => {
      selectSite(site);
      map.flyTo([site.lat, site.lon], 15, { duration: 0.6 });
    });
    listEl.appendChild(item);
  });
}

function selectSite(site) {
  selectedSite = site;
  document.querySelectorAll(".site-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === site.site_id);
  });

  document.getElementById("selectedTitle").textContent = `${site.site_id} — ${site.island}`;
  document.getElementById("selectedStats").textContent =
    `${site.lat.toFixed(5)}, ${site.lon.toFixed(5)}`;

  renderActiveView();
}

function renderActiveView() {
  stopPlayback();
  const gridView = document.getElementById("gridView");
  const crossfadeView = document.getElementById("crossfadeView");
  const orthoLayoutToggle = document.getElementById("orthoLayoutToggle");

  orthoLayoutToggle.style.display = currentMode === "orthos" ? "inline-flex" : "none";

  if (!selectedSite) return;

  if (currentMode === "orthos" && orthoLayout === "crossfade") {
    gridView.style.display = "none";
    crossfadeView.classList.add("active");
    renderCrossfade(selectedSite);
  } else {
    crossfadeView.classList.remove("active");
    gridView.style.display = "grid";

    if (currentMode === "photos") {
      renderPhotoGrid("grid2018", "count2018", selectedSite.photos_2018 || []);
      renderPhotoGrid("grid2023", "count2023", selectedSite.photos_2023 || []);
      renderPhotoGrid("grid2026", "count2026", selectedSite.photos_2026 || []);
    } else {
      renderOrthoGrid("grid2018", "count2018", selectedSite.orthos_2018 || []);
      renderOrthoGrid("grid2023", "count2023", selectedSite.orthos_2023 || []);
      renderOrthoGrid("grid2026", "count2026", selectedSite.orthos_2026 || []);
    }
  }
}

function renderPhotoGrid(gridId, countId, urls) {
  const grid = document.getElementById(gridId);
  document.getElementById(countId).textContent = `${urls.length} photo(s)`;
  if (!urls.length) {
    grid.innerHTML = `<div class="empty-msg">No photos found for this year.</div>`;
    return;
  }
  grid.innerHTML = urls
    .map(
      (url) =>
        `<a href="${url}" target="_blank" rel="noopener"><img src="${url}" loading="lazy" alt="Site photo" /></a>`
    )
    .join("");
}

function renderOrthoGrid(gridId, countId, items) {
  const grid = document.getElementById(gridId);
  document.getElementById(countId).textContent = `${items.length} ortho(s)`;
  if (!items.length) {
    grid.innerHTML = `<div class="empty-msg">No orthomosaics found for this year.</div>`;
    return;
  }
  grid.innerHTML = items
    .map((item) => {
      const thumb = typeof item === "string" ? item : item.thumb;
      const tif = typeof item === "string" ? "" : item.tif;
      return `
        <div class="photo-card">
          <a href="${thumb}" target="_blank" rel="noopener">
            <img src="${thumb}" loading="lazy" alt="Orthomosaic thumbnail" />
          </a>
          ${tif ? `<a class="tif-link" href="${tif}" target="_blank" rel="noopener">Download .tif</a>` : ""}
        </div>
      `;
    })
    .join("");
}

function renderCrossfade(site) {
  const stage = document.getElementById("crossfadeStage");
  const slider = document.getElementById("fadeSlider");
  const badge = document.getElementById("fadeYearBadge");
  const label = document.getElementById("fadeLabel");

  stage.querySelectorAll("img").forEach((img) => img.remove());
  fadeFrames = [];
  fadeLayers = [];

  const candidates = [
    { year: "2018", list: site.orthos_2018 || [] },
    { year: "2023", list: site.orthos_2023 || [] },
    { year: "2026", list: site.orthos_2026 || [] },
  ];

  candidates.forEach(({ year, list }) => {
    if (!list.length) return;
    const first = list[0];
    const thumb = typeof first === "string" ? first : first.thumb;
    const tif = typeof first === "string" ? "" : first.tif;
    fadeFrames.push({ year, thumb, tif });
  });

  const emptyEl = document.getElementById("fadeEmpty");
  if (fadeFrames.length === 0) {
    emptyEl.style.display = "block";
    emptyEl.textContent = "No orthomosaic thumbnails found for this site.";
    badge.textContent = "—";
    label.textContent = "—";
    slider.disabled = true;
    return;
  }

  emptyEl.style.display = "none";
  slider.disabled = fadeFrames.length < 2;
  slider.value = 0;

  fadeFrames.forEach((frame, i) => {
    const img = document.createElement("img");
    img.src = frame.thumb;
    img.alt = `${site.site_id} ${frame.year} orthomosaic`;
    img.style.opacity = i === 0 ? "1" : "0";
    stage.appendChild(img);
    fadeLayers.push(img);
  });

  updateCrossfade(0);
}

function updateCrossfade(sliderVal) {
  const badge = document.getElementById("fadeYearBadge");
  const label = document.getElementById("fadeLabel");
  if (!fadeFrames.length) return;
  if (fadeFrames.length === 1) {
    fadeLayers[0].style.opacity = "1";
    badge.textContent = fadeFrames[0].year;
    label.textContent = `${fadeFrames[0].year} only`;
    return;
  }

  const maxIdx = fadeFrames.length - 1;
  const pos = (sliderVal / 100) * maxIdx;
  const idxA = Math.floor(pos);
  const idxB = Math.min(idxA + 1, maxIdx);
  const t = pos - idxA;

  fadeLayers.forEach((img, i) => {
    if (i === idxA) img.style.opacity = String(1 - t);
    else if (i === idxB) img.style.opacity = String(t);
    else img.style.opacity = "0";
  });

  const activeYear = t < 0.5 ? fadeFrames[idxA].year : fadeFrames[idxB].year;
  badge.textContent = activeYear;
  label.textContent =
    idxA === idxB
      ? fadeFrames[idxA].year
      : `${fadeFrames[idxA].year} → ${fadeFrames[idxB].year}`;
}

function stopPlayback() {
  if (playTimer) {
    clearInterval(playTimer);
    playTimer = null;
  }
  document.getElementById("playBtn").textContent = "Play";
}

function applyFilters() {
  const q = document.getElementById("searchInput").value.toLowerCase();
  const isl = document.getElementById("islandFilter").value;
  const req18 = document.getElementById("filter2018").checked;
  const req23 = document.getElementById("filter2023").checked;
  const req26 = document.getElementById("filter2026").checked;
  const reqMultiOrtho = document.getElementById("filterMultiOrtho").checked;

  const filtered = allSites.filter((s) => {
    const matchesText = s.site_id.toLowerCase().includes(q);
    const matchesIsland = isl === "ALL" || s.island === isl;
    const matches18 = !req18 || (s.photos_2018?.length || 0) > 0;
    const matches23 = !req23 || (s.photos_2023?.length || 0) > 0;
    const matches26 = !req26 || (s.photos_2026?.length || 0) > 0;
    const orthoYears =
    ((s.orthos_2018?.length || 0) > 0 ? 1 : 0) +
    ((s.orthos_2023?.length || 0) > 0 ? 1 : 0) +
    ((s.orthos_2026?.length || 0) > 0 ? 1 : 0);
    const matchesMultiOrtho = !reqMultiOrtho || orthoYears >= 2;

    return matchesText && matchesIsland && matches18 && matches23 && matches26 && matchesMultiOrtho;
  });
  renderSites(filtered);
}

// Event Listeners
document.getElementById("playBtn").addEventListener("click", () => {
  if (fadeFrames.length < 2) return;
  if (playTimer) {
    stopPlayback();
    return;
  }
  const slider = document.getElementById("fadeSlider");
  document.getElementById("playBtn").textContent = "Pause";
  playTimer = setInterval(() => {
    let next = parseFloat(slider.value) + 1.5;
    if (next > 100) next = 0;
    slider.value = next;
    updateCrossfade(next);
  }, 60);
});

document.getElementById("fadeSlider").addEventListener("input", (e) => {
  stopPlayback();
  updateCrossfade(parseFloat(e.target.value));
});

document.getElementById("btnPhotos").addEventListener("click", () => {
  currentMode = "photos";
  document.getElementById("btnPhotos").classList.add("active");
  document.getElementById("btnOrthos").classList.remove("active");
  renderActiveView();
});

document.getElementById("btnOrthos").addEventListener("click", () => {
  currentMode = "orthos";
  document.getElementById("btnOrthos").classList.add("active");
  document.getElementById("btnPhotos").classList.remove("active");
  renderActiveView();
});

document.getElementById("btnGrid").addEventListener("click", () => {
  orthoLayout = "grid";
  document.getElementById("btnGrid").classList.add("active");
  document.getElementById("btnCrossfade").classList.remove("active");
  renderActiveView();
});

document.getElementById("btnCrossfade").addEventListener("click", () => {
  orthoLayout = "crossfade";
  document.getElementById("btnCrossfade").classList.add("active");
  document.getElementById("btnGrid").classList.remove("active");
  renderActiveView();
});

document.getElementById("searchInput").addEventListener("input", applyFilters);
document.getElementById("islandFilter").addEventListener("change", applyFilters);
document.getElementById("filter2018").addEventListener("change", applyFilters);
document.getElementById("filter2023").addEventListener("change", applyFilters);
document.getElementById("filter2026").addEventListener("change", applyFilters);
document.getElementById("filterMultiOrtho").addEventListener("change", applyFilters);

init();