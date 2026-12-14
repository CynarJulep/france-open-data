(() => {
  const searchInput = document.getElementById("searchInput");
  const searchResults = document.getElementById("searchResults");
  const communeView = document.getElementById("communeView");
  const footerMeta = document.getElementById("footerMeta");

  let meta = null;
  let searchIndex = [];
  const depCache = new Map();
  let activeMatches = [];
  let selectedIdx = -1;
  let currentCommune = null;
  let santeMode = "all";

  const fmtInt = (n) => (n === null || n === undefined ? "—" : new Intl.NumberFormat("fr-FR").format(n));
  const fmtDec = (n, d = 1) =>
    n === null || n === undefined
      ? "—"
      : new Intl.NumberFormat("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }).format(n);

  const normalize = (s) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();

  function esc(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  async function loadBootstrap() {
    const [metaRes, idxRes] = await Promise.all([
      fetch("/data/meta.json"),
      fetch("/data/search_index.json"),
    ]);
    meta = await metaRes.json();
    searchIndex = await idxRes.json();

    if (footerMeta && meta?.generated_utc) {
      const dateStr = meta.generated_utc.slice(0, 10);
      footerMeta.textContent = `Sources : INSEE, ANCT, DEPP, DREES, SSMSI · Licence Ouverte v2.0 · Données exportées le ${dateStr}`;
    }

    const params = new URLSearchParams(window.location.search);
    const requested = params.get("com") || "75105";
    await selectCommuneByCode(requested);
  }

  async function fetchDepartment(dep) {
    if (depCache.has(dep)) return depCache.get(dep);
    const res = await fetch(`/data/deps/${encodeURIComponent(dep)}.json`);
    if (!res.ok) throw new Error(`HTTP ${res.status} for dep ${dep}`);
    const data = await res.json();
    depCache.set(dep, data);
    return data;
  }

  async function selectCommuneByCode(code) {
    const clean = String(code).trim().toUpperCase().padStart(5, "0");
    const entry = searchIndex.find((row) => row[0] === clean) || searchIndex.find((row) => row[0] === "75105");
    if (!entry) return;

    const [comCode, , dep] = entry;
    communeView.innerHTML = `<div class="loading-state">Chargement de ${esc(entry[1])}…</div>`;
    const depData = await fetchDepartment(dep);
    currentCommune = depData[comCode];
    if (!currentCommune) {
      communeView.innerHTML = `<div class="empty-note">Commune introuvable.</div>`;
      return;
    }

    const url = new URL(window.location.href);
    url.searchParams.set("com", comCode);
    window.history.replaceState({}, "", url);

    renderCommune();
  }

  function renderSanteBody(c) {
    const s = c.sante;
    if (!s) {
      return `<p class="empty-note">Hors champ DREES APL (Mayotte non couverte par cet indicateur).</p>`;
    }

    let val = s.apl_2024;
    let bench = meta?.national_benchmarks?.apl_total_2024;
    let label = "APL 2024 (tous généralistes)";
    if (santeMode === "65") {
      val = s.apl_65;
      bench = meta?.national_benchmarks?.apl_65_2024;
      label = "APL 2024 (médecins ≤ 65 ans)";
    } else if (santeMode === "60") {
      val = s.apl_60;
      bench = null;
      label = "APL 2024 (médecins ≤ 60 ans)";
    }

    const deltaStr =
      s.delta_2022_2024 === null
        ? "—"
        : `${s.delta_2022_2024 >= 0 ? "+" : ""}${fmtDec(s.delta_2022_2024, 2)}`;

    return `
      <div class="metrics-grid">
        <div class="metric">
          <span class="metric-label">${label}</span>
          <span class="metric-value ${val !== null && val < 2.5 ? "is-warn" : "is-accent"}">${fmtDec(val, 2)}</span>
          <span class="metric-sub">${bench ? `Moy. nationale : ${fmtDec(bench, 2)}` : "Consultations / hab. std."}</span>
        </div>
        <div class="metric">
          <span class="metric-label">Décile national (2024)</span>
          <span class="metric-value">D${s.decile_2024} / 10</span>
          <span class="metric-sub">D1 = 10 % les moins dotés</span>
        </div>
        <div class="metric">
          <span class="metric-label">Effet départ &gt; 65 ans</span>
          <span class="metric-value is-warn">${s.pct_drop_65 !== null ? `${fmtDec(s.pct_drop_65, 1)} %` : "—"}</span>
          <span class="metric-sub">Variation si retrait des &gt; 65 ans</span>
        </div>
        <div class="metric">
          <span class="metric-label">Évolution 2022 → 2024</span>
          <span class="metric-value">${deltaStr}</span>
          <span class="metric-sub">APL 2022 : ${fmtDec(s.apl_2022, 2)}</span>
        </div>
      </div>
    `;
  }

  function renderCommune() {
    const c = currentCommune;
    if (!c) return;
    const t = c.territoire;
    const edu = c.education;
    const sec = c.securite;

    const filosofiStatus = (val) => {
      if (val !== null && val !== undefined) return null;
      if (t.filosofi_secret) return "Secret statistique";
      if (["971", "973", "976"].includes(c.dep)) return "Hors champ Filosofi";
      return "Non disponible";
    };

    const medNote = filosofiStatus(t.niveau_vie_median);
    const povNote = filosofiStatus(t.taux_pauvrete_60);

    let eduHtml = `<p class="empty-note">Aucun collège recensé dans cette commune pour la rentrée 2024–2025.</p>`;
    if (edu) {
      const rows = edu.colleges
        .map(
          (col) => `
          <tr>
            <td>${esc(col.nom)}</td>
            <td>${esc(col.secteur)}</td>
            <td class="num">${col.ips !== null ? fmtDec(col.ips, 1) : "—"}</td>
            <td class="num">${col.taux_reussite_g !== null ? `${fmtDec(col.taux_reussite_g, 1)} %` : "—"}</td>
            <td class="num">${col.va_taux_reussite_g !== null ? `${col.va_taux_reussite_g > 0 ? "+" : ""}${fmtDec(col.va_taux_reussite_g, 1)}` : "—"}</td>
          </tr>`
        )
        .join("");

      eduHtml = `
        <div class="metrics-grid">
          <div class="metric">
            <span class="metric-label">Collèges (2024–2025)</span>
            <span class="metric-value">${edu.n_colleges}</span>
            <span class="metric-sub">${edu.n_public} public · ${edu.n_prive} privé</span>
          </div>
          <div class="metric">
            <span class="metric-label">IPS moyen</span>
            <span class="metric-value">${edu.ips_mean !== null ? fmtDec(edu.ips_mean, 1) : "—"}</span>
            <span class="metric-sub">Moy. nationale : ${meta?.national_benchmarks?.ips_mean_2024_2025 ? fmtDec(meta.national_benchmarks.ips_mean_2024_2025, 1) : "—"}</span>
          </div>
          <div class="metric">
            <span class="metric-label">VA DNB moyenne (2025)</span>
            <span class="metric-value">${edu.va_dnb_mean !== null ? `${edu.va_dnb_mean > 0 ? "+" : ""}${fmtDec(edu.va_dnb_mean, 1)}` : "—"}</span>
            <span class="metric-sub">Points de réussite (IVAC)</span>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Établissement</th>
                <th>Secteur</th>
                <th class="num">IPS</th>
                <th class="num">Réussite DNB</th>
                <th class="num">VA DNB</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      `;
    }

    let secHtml = `<p class="empty-note">Aucune donnée communale SSMSI pour 2025.</p>`;
    if (sec) {
      const rows = sec.indicateurs
        .map(
          (ind) => `
          <tr>
            <td>${esc(ind.nom)}</td>
            <td>${esc(ind.unite)}</td>
            <td class="num">${fmtInt(ind.nombre)}</td>
            <td class="num">${ind.taux_pour_mille !== null ? `${fmtDec(ind.taux_pour_mille, 2)} / ${esc(ind.denominateur)}` : "—"}</td>
          </tr>`
        )
        .join("");

      secHtml = `
        <p class="method-note">
          Délinquance enregistrée ≠ délinquance réelle. Les <strong>${sec.suppressed_count}</strong> indicateur(s) sous secret statistique (<code>ndiff</code>) ne sont jamais imputés à zéro ; les unités de compte ne s'additionnent pas.
        </p>
        ${
          sec.indicateurs.length > 0
            ? `<div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Indicateur (2025, diffusé)</th>
                      <th>Unité</th>
                      <th class="num">Faits</th>
                      <th class="num">Taux</th>
                    </tr>
                  </thead>
                  <tbody>${rows}</tbody>
                </table>
              </div>`
            : `<p class="empty-note">Tous les indicateurs de cette commune sont couverts par le secret statistique en 2025.</p>`
        }
      `;
    }

    communeView.innerHTML = `
      <div class="commune-header">
        <h2 class="commune-title">${esc(c.nom)}</h2>
        <div class="commune-meta">
          <span>INSEE ${esc(c.code)} · Dép. ${esc(c.dep)}</span>
          <span>Pop. ${fmtInt(t.pop)}</span>
          <button class="copy-btn" id="copyLinkBtn" type="button">Copier le lien</button>
        </div>
      </div>

      <section class="pillar" aria-labelledby="p-territoire">
        <div class="pillar-head">
          <h3 class="pillar-title" id="p-territoire">Territoire &amp; revenus</h3>
          <span class="pillar-source">INSEE Filosofi 2021 · ANCT QPV 2024</span>
        </div>
        <div class="metrics-grid">
          <div class="metric">
            <span class="metric-label">Niveau de vie médian</span>
            <span class="metric-value">${t.niveau_vie_median !== null ? `${fmtInt(t.niveau_vie_median)} €` : "—"}</span>
            <span class="metric-sub">${medNote || "Par unité de consommation / an"}</span>
          </div>
          <div class="metric">
            <span class="metric-label">Taux de pauvreté (60 %)</span>
            <span class="metric-value">${t.taux_pauvrete_60 !== null ? `${fmtDec(t.taux_pauvrete_60, 1)} %` : "—"}</span>
            <span class="metric-sub">${povNote || "Part des ménages sous le seuil"}</span>
          </div>
          <div class="metric">
            <span class="metric-label">Quartiers prioritaires (QPV)</span>
            <span class="metric-value">${t.qpv_count}</span>
            <span class="metric-sub">${t.qpv ? "Commune contenant au moins un QPV" : "Aucun QPV dans la commune"}</span>
          </div>
        </div>
      </section>

      <section class="pillar" aria-labelledby="p-sante">
        <div class="pillar-head">
          <h3 class="pillar-title" id="p-sante">Santé · Médecins généralistes</h3>
          <div class="segmented" role="group" aria-label="Filtre d'âge des médecins">
            <button class="seg-btn ${santeMode === "all" ? "is-active" : ""}" type="button" data-sante="all">Tous</button>
            <button class="seg-btn ${santeMode === "65" ? "is-active" : ""}" type="button" data-sante="65">≤ 65 ans</button>
            <button class="seg-btn ${santeMode === "60" ? "is-active" : ""}" type="button" data-sante="60">≤ 60 ans</button>
          </div>
        </div>
        <div id="santeBody">${renderSanteBody(c)}</div>
      </section>

      <section class="pillar" aria-labelledby="p-edu">
        <div class="pillar-head">
          <h3 class="pillar-title" id="p-edu">Éducation · Collèges</h3>
          <span class="pillar-source">DEPP IPS 2024–2025 · IVAC 2025</span>
        </div>
        ${eduHtml}
      </section>

      <section class="pillar" aria-labelledby="p-sec">
        <div class="pillar-head">
          <h3 class="pillar-title" id="p-sec">Sécurité · Délinquance enregistrée</h3>
          <span class="pillar-source">Ministère de l'Intérieur SSMSI 2025</span>
        </div>
        ${secHtml}
      </section>
    `;

    const copyBtn = document.getElementById("copyLinkBtn");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(window.location.href);
          copyBtn.textContent = "Lien copié";
          setTimeout(() => { copyBtn.textContent = "Copier le lien"; }, 1800);
        } catch {
          copyBtn.textContent = window.location.search;
        }
      });
    }

    document.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        santeMode = btn.dataset.sante || "all";
        document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        const body = document.getElementById("santeBody");
        if (body) body.innerHTML = renderSanteBody(currentCommune);
      });
    });
  }

  function renderSearchResults(query) {
    const q = normalize(query);
    if (q.length < 2) {
      searchResults.hidden = true;
      searchInput.setAttribute("aria-expanded", "false");
      activeMatches = [];
      selectedIdx = -1;
      return;
    }

    const starts = [];
    const contains = [];
    for (const row of searchIndex) {
      const code = row[0].toLowerCase();
      const nameNorm = normalize(row[1]);
      if (code.startsWith(q) || nameNorm.startsWith(q)) {
        starts.push(row);
      } else if (nameNorm.includes(q)) {
        contains.push(row);
      }
      if (starts.length >= 12) break;
    }

    activeMatches = starts.concat(contains).slice(0, 12);
    selectedIdx = activeMatches.length > 0 ? 0 : -1;

    if (activeMatches.length === 0) {
      searchResults.innerHTML = `<li class="search-item"><span>Aucun résultat</span></li>`;
    } else {
      searchResults.innerHTML = activeMatches
        .map(
          (row, i) => `
          <li class="search-item" role="option" data-code="${esc(row[0])}" aria-selected="${i === 0 ? "true" : "false"}">
            <span>${esc(row[1])}</span>
            <span class="search-item-meta">${esc(row[0])} · Dép. ${esc(row[2])}${row[3] ? ` · ${fmtInt(row[3])} hab.` : ""}</span>
          </li>`
        )
        .join("");
    }

    searchResults.hidden = false;
    searchInput.setAttribute("aria-expanded", "true");
  }

  function updateSelectionHighlight() {
    const items = searchResults.querySelectorAll(".search-item[data-code]");
    items.forEach((el, idx) => {
      el.setAttribute("aria-selected", idx === selectedIdx ? "true" : "false");
    });
  }

  searchInput.addEventListener("input", () => renderSearchResults(searchInput.value));

  searchInput.addEventListener("keydown", (e) => {
    if (searchResults.hidden || activeMatches.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      selectedIdx = (selectedIdx + 1) % activeMatches.length;
      updateSelectionHighlight();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      selectedIdx = (selectedIdx - 1 + activeMatches.length) % activeMatches.length;
      updateSelectionHighlight();
    } else if (e.key === "Enter" && selectedIdx >= 0) {
      e.preventDefault();
      const chosen = activeMatches[selectedIdx];
      searchResults.hidden = true;
      searchInput.setAttribute("aria-expanded", "false");
      searchInput.value = chosen[1];
      selectCommuneByCode(chosen[0]);
    } else if (e.key === "Escape") {
      searchResults.hidden = true;
      searchInput.setAttribute("aria-expanded", "false");
    }
  });

  searchResults.addEventListener("click", (e) => {
    const item = e.target.closest(".search-item[data-code]");
    if (!item) return;
    searchResults.hidden = true;
    searchInput.setAttribute("aria-expanded", "false");
    searchInput.value = item.querySelector("span")?.textContent || "";
    selectCommuneByCode(item.dataset.code);
  });

  document.addEventListener("click", (e) => {
    if (!document.getElementById("searchWrap")?.contains(e.target)) {
      searchResults.hidden = true;
      searchInput.setAttribute("aria-expanded", "false");
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== searchInput) {
      e.preventDefault();
      searchInput.focus();
      searchInput.select();
    }
  });

  document.querySelectorAll(".chip[data-code]").forEach((btn) => {
    btn.addEventListener("click", () => {
      searchInput.value = "";
      searchResults.hidden = true;
      selectCommuneByCode(btn.dataset.code);
    });
  });

  loadBootstrap().catch((err) => {
    communeView.innerHTML = `<div class="empty-note">Erreur de chargement des données : ${esc(err.message)}</div>`;
  });
})();
