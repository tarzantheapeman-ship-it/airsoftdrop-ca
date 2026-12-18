(() => {
  "use strict";

  const STORAGE_SAVED = "airsoftdrop_ca_saved_v1";

  // Google AdSense config — pre-wired with publisher ID; set enabled: true
  // and add slot IDs once this domain is approved in Google AdSense.
  const AD_CONFIG = {
    enabled: false,
    previewPlaceholders: false,
    clientId: "ca-pub-7504928624643329",
    inFeedInterval: 12,
    maxInFeedAds: 5,
    slots: {
      top: "",
      inFeed: "",
      bottom: "",
    },
  };

  let adsenseScriptLoaded = false;
  function isLiveAdConfig(slotKey) {
    const slot = AD_CONFIG.slots?.[slotKey] || "";
    return Boolean(
      AD_CONFIG.enabled &&
      /^ca-pub-\d{10,}$/.test(AD_CONFIG.clientId) &&
      slot &&
      !slot.includes("REPLACE")
    );
  }

  function ensureAdSenseScript() {
    if (adsenseScriptLoaded || !AD_CONFIG.enabled || !/^ca-pub-\d{10,}$/.test(AD_CONFIG.clientId)) return;
    if (document.querySelector('script[src*="pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"]')) {
      adsenseScriptLoaded = true;
      return;
    }
    adsenseScriptLoaded = true;
    const s = document.createElement("script");
    s.async = true;
    s.crossOrigin = "anonymous";
    s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${encodeURIComponent(AD_CONFIG.clientId)}`;
    document.head.appendChild(s);
  }

  function adSlotHtml(slotKey, label, sizeHint, format = "horizontal") {
    if (isLiveAdConfig(slotKey)) {
      return `<ins class="adsbygoogle" style="display:block" data-ad-client="${esc(AD_CONFIG.clientId)}" data-ad-slot="${esc(AD_CONFIG.slots[slotKey])}" data-ad-format="${esc(format)}" data-full-width-responsive="true"></ins>`;
    }
    if (!AD_CONFIG.previewPlaceholders) return "";
    return `<div class="ad-placeholder"><span class="ad-placeholder-tag">AdSense Slot · ${esc(label)}</span><span class="ad-placeholder-meta">${esc(sizeHint)}</span></div>`;
  }

  function pushAdSlots(root = document) {
    if (!AD_CONFIG.enabled) return;
    ensureAdSenseScript();
    root.querySelectorAll("ins.adsbygoogle:not([data-ad-pushed])").forEach((el) => {
      el.setAttribute("data-ad-pushed", "1");
      try {
        (window.adsbygoogle = window.adsbygoogle || []).push({});
      } catch {
        /* ignore before script ready */
      }
    });
  }

  const CATEGORIES = [
    "All",
    "AEG Rifles",
    "GBB & Pistols",
    "HPA & Snipers",
    "Magazines & BBs",
    "Batteries & Tech",
    "Optics & Tracers",
    "Tactical Gear",
    "Parts & Accessories",
  ];

  const POWER_SOURCES = ["AEG", "GBB / Gas", "CO2", "HPA", "Spring"];
  const PLATFORMS = ["M4 / AR-15", "AK", "Hi-Capa", "Glock", "MP5 / SMG", "HK416", "Sniper / DMR", "1911 / SIG"];
  const COLORS = ["Black", "Tan / FDE", "OD / Ranger Green", "MultiCam", "Two-Tone / Silver"];

  const state = {
    raw: null,
    deals: [],
    retailers: {},
    category: "All",
    search: "",
    brandSearch: "",
    retailersSelected: new Set(),
    brandsSelected: new Set(),
    dealTypesSelected: new Set(),
    powersSelected: new Set(),
    platformsSelected: new Set(),
    colorsSelected: new Set(),
    priceMin: null,
    priceMax: 1500,
    absMaxPrice: 1500,
    minDiscount: 0,
    playstyleFilter: "all",
    inStockOnly: true,
    replicasOnly: false,
    mosfetOnly: false,
    fullMetalOnly: false,
    canadianOnly: false,
    noFinalSale: false,
    freeShipOnly: false,
    compareOnly: false,
    savedOnly: false,
    sort: "value",
    view: "grid",
    energyUnit: "FPS", // "FPS" or "J" (0.20g BB)
    saved: new Set(loadJson(STORAGE_SAVED, [])),
    compare: new Set(),
  };

  function loadJson(key, fallback) {
    try {
      const val = localStorage.getItem(key);
      return val ? JSON.parse(val) : fallback;
    } catch {
      return fallback;
    }
  }

  function saveJson(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* ignore quota / privacy mode */
    }
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(url) {
    try {
      const u = new URL(url);
      return u.protocol === "https:" || u.protocol === "http:" ? u.href : "#";
    } catch {
      return "#";
    }
  }

  function fmtCAD(n) {
    return "$" + Number(n).toLocaleString("en-CA", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function fmtVelocity(fps) {
    if (fps === null || fps === undefined) return "";
    if (state.energyUnit === "J") {
      // Kinetic energy for standard 0.20g BB: 0.5 * 0.0002 kg * (fps * 0.3048 m/s)^2
      const v = fps * 0.3048;
      const joules = 0.5 * 0.0002 * v * v;
      return `${joules.toFixed(2)} J`;
    }
    return `${fps} FPS`;
  }

  function gearSvg(category) {
    const common = 'class="gear-art" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"';
    switch (category) {
      case "AEG Rifles":
        return `<svg ${common}><path d="M8 30h38l4 4v4H36l-4 10h-6l2-10H16l-6 6H6v-10l2-4Z"/><path d="M46 32h12"/><path d="M22 30v-5h12v5"/><path d="M31 38l3 10"/></svg>`;
      case "GBB & Pistols":
        return `<svg ${common}><path d="M12 22h36v10H30l-5 18H15l5-18h-8V22Z"/><path d="M30 32v6h6v-6"/><line x1="18" y1="26" x2="36" y2="26"/></svg>`;
      case "HPA & Snipers":
        return `<svg ${common}><circle cx="32" cy="32" r="16"/><line x1="32" y1="10" x2="32" y2="22"/><line x1="32" y1="42" x2="32" y2="54"/><line x1="10" y1="32" x2="22" y2="32"/><line x1="42" y1="32" x2="54" y2="32"/><circle cx="32" cy="32" r="3"/></svg>`;
      case "Magazines & BBs":
        return `<svg ${common}><path d="M22 14h18l4 36H26L22 14Z"/><line x1="25" y1="24" x2="39" y2="24"/><line x1="26" y1="34" x2="41" y2="34"/><circle cx="14" cy="44" r="3"/><circle cx="18" cy="51" r="3"/></svg>`;
      case "Batteries & Tech":
        return `<svg ${common}><rect x="14" y="20" width="32" height="24" rx="4"/><path d="M46 27h4v10h-4"/><path d="M31 25l-5 8h6l-3 7 8-9h-6l3-6Z"/></svg>`;
      case "Optics & Tracers":
        return `<svg ${common}><rect x="12" y="22" width="40" height="16" rx="5"/><circle cx="32" cy="30" r="4"/><path d="M22 38v8h20v-8"/><line x1="16" y1="46" x2="48" y2="46"/></svg>`;
      case "Tactical Gear":
        return `<svg ${common}><path d="M20 14h8l4 6 4-6h8l4 10v26H16V24l4-10Z"/><rect x="22" y="30" width="6" height="12" rx="1"/><rect x="29" y="30" width="6" height="12" rx="1"/><rect x="36" y="30" width="6" height="12" rx="1"/></svg>`;
      default:
        return `<svg ${common}><circle cx="32" cy="32" r="8"/><path d="M32 12v6M32 46v6M12 32h6M46 32h6M18 18l4 4M42 42l4 4M46 18l-4 4M22 42l-4 4"/></svg>`;
    }
  }

  const $ = (id) => document.getElementById(id);

  function computeCompareIndex(deals) {
    const groups = new Map();
    for (const d of deals) {
      if (!d.compareGroup || !d.inStock) continue;
      if (!groups.has(d.compareGroup)) groups.set(d.compareGroup, []);
      groups.get(d.compareGroup).push(d);
    }
    const meta = new Map();
    for (const [, list] of groups.entries()) {
      if (list.length < 2) continue;
      const sorted = [...list].sort((a, b) => a.salePrice - b.salePrice);
      const lowest = sorted[0];
      const runnerUp = sorted[1];
      for (const item of list) {
        meta.set(item.id, {
          count: list.length,
          isLowest: item.id === lowest.id,
          lowest,
          diffVsLowest: item.salePrice - lowest.salePrice,
          diffVsRunnerUp: runnerUp.salePrice - item.salePrice,
          runnerUp,
        });
      }
    }
    return { groups, meta };
  }

  function qualifiesFreeShip(deal) {
    const info = state.retailers[deal.retailer];
    if (!info || info.freeShippingOver == null) return false;
    return deal.salePrice >= info.freeShippingOver;
  }

  function hydrateData(payload) {
    state.raw = payload;
    state.retailers = payload.retailers || {};
    state.deals = (payload.deals || []).map((d) => ({
      ...d,
      salePrice: Number(d.salePrice),
      regularPrice: Number(d.regularPrice),
      discountPct: d.discountPct ?? Math.round((1 - d.salePrice / d.regularPrice) * 100),
      savings: Number((d.regularPrice - d.salePrice).toFixed(2)),
    }));
    const maxP = Math.ceil(Math.max(200, ...state.deals.map((d) => d.salePrice)) / 50) * 50;
    state.absMaxPrice = maxP;
    state.priceMax = maxP;
    $("price-slider").max = String(maxP);
    $("price-slider").value = String(maxP);
    $("price-max").placeholder = String(maxP);

    if (payload.generatedAt) {
      const dateStr = payload.generatedAt.slice(0, 10);
      $("footer-timestamp").textContent = `Snapshot: ${dateStr}`;
    }
    if (payload.note) {
      $("snapshot-note").textContent = payload.note;
    }

    applyUrlParams();
    renderPromos();
    buildStaticFacets();
    render();
  }

  const BASE_TITLE = "AirsoftDrop CA — Canadian Airsoft Gun & Tactical Gear Deals";

  function applyUrlParams() {
    const params = new URLSearchParams(window.location.search);
    const q = (params.get("q") || "").trim();
    if (q) {
      state.search = q;
      $("search-input").value = q;
    }
    const cat = (params.get("category") || "").trim().toLowerCase();
    if (cat) {
      const match = CATEGORIES.find((c) => c.toLowerCase() === cat);
      if (match) state.category = match;
    }
    const ret = (params.get("retailer") || "").trim();
    if (ret) {
      const known = [...new Set(state.deals.map((d) => d.retailer))];
      for (const part of ret.split(",")) {
        const needle = part.trim().toLowerCase();
        const match = known.find((r) => r.toLowerCase() === needle);
        if (match) state.retailersSelected.add(match);
      }
    }
  }

  function syncUrlAndTitle() {
    const q = state.search.trim();
    if (q) {
      document.title = `“${q}” Airsoft Deals in Canada — AirsoftDrop CA`;
    } else if (state.category !== "All") {
      document.title = `${state.category} Deals in Canada — AirsoftDrop CA`;
    } else if (state.retailersSelected.size === 1) {
      document.title = `${[...state.retailersSelected][0]} Deals — AirsoftDrop CA`;
    } else {
      document.title = BASE_TITLE;
    }
    try {
      const params = new URLSearchParams();
      if (q) params.set("q", q);
      if (state.category !== "All") params.set("category", state.category);
      if (state.retailersSelected.size) params.set("retailer", [...state.retailersSelected].sort().join(","));
      const qs = params.toString();
      const next = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
      if (next !== `${window.location.pathname}${window.location.search}`) {
        window.history.replaceState(null, "", next);
      }
    } catch {
      /* ignore in restricted contexts */
    }
  }

  function renderPromos() {
    const el = $("promo-strip");
    const items = Object.values(state.retailers)
      .filter((r) => r.promoNote)
      .sort((a, b) => a.name.localeCompare(b.name));
    if (!items.length) {
      el.classList.add("hidden");
      return;
    }
    el.classList.remove("hidden");
    const listHtml = items
      .map((r) => `<div class="promo-tag"><strong>${esc(r.name)}:</strong> ${esc(r.promoNote)}</div>`)
      .join("");
    el.innerHTML = `
      <details class="promo-dropdown">
        <summary class="promo-summary">
          <span class="promo-summary-main">
            <span class="promo-summary-label">Canadian store deal highlights</span>
            <span class="promo-summary-count">${items.length}</span>
          </span>
          <svg class="promo-chevron" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>
        </summary>
        <div class="promo-list">${listHtml}</div>
      </details>`;
  }

  function countBy(deals, fn) {
    const map = new Map();
    for (const d of deals) {
      const k = fn(d);
      if (k == null || k === "") continue;
      map.set(k, (map.get(k) || 0) + 1);
    }
    return map;
  }

  function buildStaticFacets() {
    $("power-chips").innerHTML = POWER_SOURCES
      .map((p) => `<button type="button" class="mini-chip" data-power="${esc(p)}">${esc(p)}</button>`)
      .join("");

    $("platform-chips").innerHTML = PLATFORMS
      .map((p) => `<button type="button" class="mini-chip" data-platform="${esc(p)}">${esc(p)}</button>`)
      .join("");

    $("color-chips").innerHTML = COLORS
      .map((c) => `<button type="button" class="mini-chip" data-color="${esc(c)}">${esc(c)}</button>`)
      .join("");
  }

  function getFilteredDeals(ignoreKey = null) {
    const q = state.search.trim().toLowerCase();
    const { meta } = computeCompareIndex(state.deals);

    return state.deals.filter((d) => {
      if (ignoreKey !== "category" && state.category !== "All" && d.category !== state.category) return false;
      if (state.inStockOnly && !d.inStock) return false;
      if (state.replicasOnly && !d.isReplica) return false;
      if (state.mosfetOnly && !d.mosfet) return false;
      if (state.fullMetalOnly && !d.fullMetal) return false;
      if (state.canadianOnly && !d.canadianBrand) return false;
      if (state.noFinalSale && d.finalSale) return false;
      if (state.freeShipOnly && !qualifiesFreeShip(d)) return false;
      if (state.compareOnly && !meta.has(d.id)) return false;
      if (state.savedOnly && !state.saved.has(d.id)) return false;

      if (state.priceMin !== null && d.salePrice < state.priceMin) return false;
      if (state.priceMax !== null && d.salePrice > state.priceMax) return false;
      if (d.discountPct < state.minDiscount) return false;

      if (ignoreKey !== "retailer" && state.retailersSelected.size && !state.retailersSelected.has(d.retailer)) return false;
      if (ignoreKey !== "brand" && state.brandsSelected.size && !state.brandsSelected.has(d.brand)) return false;
      if (ignoreKey !== "dealType" && state.dealTypesSelected.size && !state.dealTypesSelected.has(d.dealType)) return false;
      if (state.powersSelected.size && !state.powersSelected.has(d.powerSource)) return false;
      if (state.platformsSelected.size && !state.platformsSelected.has(d.platform)) return false;
      if (state.colorsSelected.size && !state.colorsSelected.has(d.color)) return false;

      if (state.playstyleFilter !== "all" && d.playstyle !== state.playstyleFilter) return false;

      if (q) {
        const hay = `${d.brand} ${d.title} ${d.retailer} ${d.category} ${d.color || ""} ${d.dealType} ${d.powerSource || ""} ${d.platform || ""} ${d.playstyle || ""} ${d.fps ? d.fps + "fps" : ""}`.toLowerCase();
        if (!q.split(/\s+/).every((tok) => hay.includes(tok))) return false;
      }
      return true;
    });
  }

  function valueScore(d, compareMeta) {
    const cm = compareMeta.get(d.id);
    const lowestBonus = cm && cm.isLowest ? 12 : 0;
    const replicaBonus = d.isReplica ? 6 : 0;
    const stockPenalty = d.inStock ? 0 : -50;
    return d.discountPct * 1.4 + Math.min(d.savings / 18, 28) + lowestBonus + replicaBonus + stockPenalty;
  }

  function sortDeals(list, compareMeta) {
    const copy = [...list];
    switch (state.sort) {
      case "discount":
        return copy.sort((a, b) => b.discountPct - a.discountPct || b.savings - a.savings);
      case "savings":
        return copy.sort((a, b) => b.savings - a.savings || b.discountPct - a.discountPct);
      case "price-asc":
        return copy.sort((a, b) => a.salePrice - b.salePrice);
      case "price-desc":
        return copy.sort((a, b) => b.salePrice - a.salePrice);
      case "brand":
        return copy.sort((a, b) => a.brand.localeCompare(b.brand) || a.title.localeCompare(b.title));
      case "retailer":
        return copy.sort((a, b) => a.retailer.localeCompare(b.retailer) || b.discountPct - a.discountPct);
      case "value":
      default:
        return copy.sort((a, b) => valueScore(b, compareMeta) - valueScore(a, compareMeta));
    }
  }

  function renderCategories() {
    const base = getFilteredDeals("category");
    const counts = countBy(base, (d) => d.category);
    $("category-strip").innerHTML = CATEGORIES.map((cat) => {
      const cnt = cat === "All" ? base.length : counts.get(cat) || 0;
      const active = state.category === cat ? " active" : "";
      return `<button type="button" class="cat-pill${active}" data-cat="${esc(cat)}">${esc(cat)} <span class="cnt">${cnt}</span></button>`;
    }).join("");
  }

  function renderDynamicFacets() {
    const retBase = getFilteredDeals("retailer");
    const retCounts = countBy(retBase, (d) => d.retailer);
    const allRetailers = [...new Set(state.deals.map((d) => d.retailer))].sort();
    const selectedRetailers = state.retailersSelected.size;
    $("retailer-count-label").textContent = selectedRetailers ? `${selectedRetailers} selected` : "";
    $("retailer-list").innerHTML = allRetailers
      .map((r) => {
        const info = state.retailers[r] || {};
        const parts = [];
        if (info.hq) parts.push(info.hq);
        if (info.freeShippingOver) parts.push(`Free ship $${info.freeShippingOver}+`);
        const sub = parts.join(" · ");
        const checked = state.retailersSelected.has(r) ? "checked" : "";
        return `<label class="check-row"><input type="checkbox" data-retailer="${esc(r)}" ${checked} /><span>${esc(r)}${sub ? `<span class="sub-tag">${esc(sub)}</span>` : ""}</span><span class="meta">${retCounts.get(r) || 0}</span></label>`;
      })
      .join("");

    const brandBase = getFilteredDeals("brand");
    const brandCounts = countBy(brandBase, (d) => d.brand);
    const bq = state.brandSearch.trim().toLowerCase();
    const allBrands = [...new Set(state.deals.map((d) => d.brand))]
      .filter((b) => !bq || b.toLowerCase().includes(bq))
      .sort((a, b) => (brandCounts.get(b) || 0) - (brandCounts.get(a) || 0) || a.localeCompare(b));
    $("brand-list").innerHTML = allBrands
      .map((b) => {
        const checked = state.brandsSelected.has(b) ? "checked" : "";
        return `<label class="check-row"><input type="checkbox" data-brand="${esc(b)}" ${checked} /><span>${esc(b)}</span><span class="meta">${brandCounts.get(b) || 0}</span></label>`;
      })
      .join("");

    const dtBase = getFilteredDeals("dealType");
    const dtCounts = countBy(dtBase, (d) => d.dealType);
    const allDt = [...new Set(state.deals.map((d) => d.dealType))].sort();
    $("dealtype-list").innerHTML = allDt
      .map((t) => {
        const checked = state.dealTypesSelected.has(t) ? "checked" : "";
        return `<label class="check-row"><input type="checkbox" data-dealtype="${esc(t)}" ${checked} /><span>${esc(t)}</span><span class="meta">${dtCounts.get(t) || 0}</span></label>`;
      })
      .join("");

    document.querySelectorAll("[data-power]").forEach((b) => b.classList.toggle("active", state.powersSelected.has(b.dataset.power)));
    document.querySelectorAll("[data-platform]").forEach((b) => b.classList.toggle("active", state.platformsSelected.has(b.dataset.platform)));
    document.querySelectorAll("[data-color]").forEach((b) => b.classList.toggle("active", state.colorsSelected.has(b.dataset.color)));
    document.querySelectorAll("[data-max-price]").forEach((b) => b.classList.toggle("active", state.priceMax === Number(b.dataset.maxPrice) && !state.priceMin));
    document.querySelectorAll("[data-min-disc]").forEach((b) => b.classList.toggle("active", state.minDiscount === Number(b.dataset.minDisc)));
  }

  function renderActiveChips() {
    const chips = [];
    const add = (label, onRemove) => chips.push({ label, onRemove });

    if (state.category !== "All") add(state.category, () => (state.category = "All"));
    if (state.search.trim()) add(`“${state.search.trim()}”`, () => { state.search = ""; $("search-input").value = ""; });
    if (!state.inStockOnly) add("Incl. sold out", () => { state.inStockOnly = true; $("toggle-instock").checked = true; });
    if (state.replicasOnly) add("Complete guns", () => { state.replicasOnly = false; $("toggle-replicas").checked = false; });
    if (state.mosfetOnly) add("MOSFET / ETU / HPA", () => { state.mosfetOnly = false; $("toggle-mosfet").checked = false; });
    if (state.fullMetalOnly) add("Full metal / CNC", () => { state.fullMetalOnly = false; $("toggle-fullmetal").checked = false; });
    if (state.canadianOnly) add("Canadian brand", () => { state.canadianOnly = false; $("toggle-canadian").checked = false; });
    if (state.noFinalSale) add("No final sale", () => { state.noFinalSale = false; $("toggle-nofinalsale").checked = false; });
    if (state.freeShipOnly) add("Free shipping", () => { state.freeShipOnly = false; $("toggle-freeship").checked = false; });
    if (state.compareOnly) add("Cross-store match", () => { state.compareOnly = false; $("toggle-compareonly").checked = false; });
    if (state.savedOnly) add("Saved loadout", () => { state.savedOnly = false; $("toggle-savedonly").checked = false; });
    if (state.priceMin !== null && state.priceMin > 0) add(`Min $${state.priceMin}`, () => { state.priceMin = null; $("price-min").value = ""; });
    if (state.priceMax < state.absMaxPrice) add(`Max $${state.priceMax}`, () => { state.priceMax = state.absMaxPrice; $("price-max").value = ""; $("price-slider").value = String(state.absMaxPrice); });
    if (state.minDiscount > 0) add(`${state.minDiscount}%+ off`, () => { state.minDiscount = 0; $("discount-slider").value = "0"; $("discount-label").textContent = "Any"; });
    if (state.playstyleFilter !== "all") add(state.playstyleFilter, () => { state.playstyleFilter = "all"; $("playstyle-filter").value = "all"; });
    state.retailersSelected.forEach((v) => add(v, () => state.retailersSelected.delete(v)));
    state.brandsSelected.forEach((v) => add(v, () => state.brandsSelected.delete(v)));
    state.dealTypesSelected.forEach((v) => add(v, () => state.dealTypesSelected.delete(v)));
    state.powersSelected.forEach((v) => add(v, () => state.powersSelected.delete(v)));
    state.platformsSelected.forEach((v) => add(v, () => state.platformsSelected.delete(v)));
    state.colorsSelected.forEach((v) => add(v, () => state.colorsSelected.delete(v)));

    const badge = $("mobile-filter-count");
    badge.textContent = String(chips.length);
    badge.classList.toggle("hidden", chips.length === 0);

    const wrap = $("active-chips");
    if (!chips.length) {
      wrap.classList.add("hidden");
      wrap.innerHTML = "";
      return;
    }
    wrap.classList.remove("hidden");
    wrap.innerHTML = chips
      .map((c, i) => `<span class="active-chip">${esc(c.label)} <button type="button" data-chip-idx="${i}" aria-label="Remove ${esc(c.label)}">×</button></span>`)
      .join("");
    wrap._handlers = chips.map((c) => c.onRemove);
  }

  function renderSpecs(d) {
    const tags = [];
    if (d.powerSource) tags.push(`<span class="spec-tag accent">${esc(d.powerSource)}</span>`);
    if (d.platform) tags.push(`<span class="spec-tag">${esc(d.platform)}</span>`);
    if (d.fps) tags.push(`<span class="spec-tag amber">${esc(fmtVelocity(d.fps))}</span>`);
    if (d.mosfet) tags.push('<span class="spec-tag accent">MOSFET / ETU</span>');
    if (d.fullMetal) tags.push('<span class="spec-tag">Full Metal</span>');
    if (d.color) tags.push(`<span class="spec-tag">${esc(d.color)}</span>`);
    if (qualifiesFreeShip(d)) tags.push('<span class="spec-tag">Free ship</span>');
    if (d.finalSale) tags.push('<span class="spec-tag warn">Final sale</span>');
    return tags.slice(0, 5).join("");
  }

  function cardMediaHtml(d, eager = false) {
    const src = d.imageUrl ? safeUrl(d.imageUrl) : "#";
    if (src === "#") return gearSvg(d.category);
    const loadAttrs = eager ? 'loading="eager" fetchpriority="high"' : 'loading="lazy"';
    return `<img class="gear-photo" src="${esc(src)}" alt="${esc(d.brand + " " + d.title)}" ${loadAttrs} decoding="async" referrerpolicy="no-referrer" data-fallback-cat="${esc(d.category)}" />`;
  }

  function thumbHtml(d, cls) {
    const src = d.imageUrl ? safeUrl(d.imageUrl) : "#";
    if (src === "#") return "";
    return `<img class="${cls}" src="${esc(src)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-hide-on-error="1" />`;
  }

  function wireImageFallbacks(root) {
    root.querySelectorAll("img[data-fallback-cat]").forEach((img) => {
      img.addEventListener("error", () => {
        const box = img.closest(".card-visual");
        if (box) box.classList.add("is-fallback");
        img.outerHTML = gearSvg(img.dataset.fallbackCat || "");
      }, { once: true });
    });
    root.querySelectorAll("img[data-hide-on-error]").forEach((img) => {
      img.addEventListener("error", () => img.remove(), { once: true });
    });
  }

  function renderCards(list, compareMeta) {
    const grid = $("deals-grid");
    const step = Math.max(4, Number(AD_CONFIG.inFeedInterval) || 12);
    const maxInFeed = Math.max(0, Number(AD_CONFIG.maxInFeedAds ?? 5));
    let inFeedCount = 0;
    grid.innerHTML = list
      .map((d, idx) => {
        const cm = compareMeta.get(d.id);
        const saved = state.saved.has(d.id);
        const compared = state.compare.has(d.id);
        const badgeCls = d.discountPct >= 40 ? "disc-badge deep" : d.discountPct < 20 ? "disc-badge mild" : "disc-badge";
        const hasImg = d.imageUrl && safeUrl(d.imageUrl) !== "#";
        let hint = "";
        if (cm) {
          hint = cm.isLowest
            ? `<div class="compare-hint">Lowest in CA · ${fmtCAD(cm.diffVsRunnerUp)} less than ${esc(cm.runnerUp.retailer)}</div>`
            : `<div class="compare-hint">Also at ${esc(cm.lowest.retailer)} for ${fmtCAD(cm.lowest.salePrice)}</div>`;
        }
        const card = `
          <article class="deal-card${d.inStock ? "" : " sold-out"}">
            <div class="card-visual${hasImg ? "" : " is-fallback"}">
              ${cardMediaHtml(d, idx < 4)}
              <span class="${badgeCls}">-${d.discountPct}%</span>
              <div class="card-top-right">
                <button type="button" class="save-icon-btn${saved ? " saved" : ""}" data-save="${esc(d.id)}" aria-label="${saved ? "Remove from loadout" : "Save to loadout"}" aria-pressed="${saved}">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
                </button>
              </div>
              ${cm && cm.isLowest ? '<span class="lowest-pill">Best CA Price</span>' : ""}
              ${!d.inStock ? '<span class="stock-pill">Sold out</span>' : `<span class="stock-pill">${esc(d.dealType)}</span>`}
            </div>
            <div class="card-body">
              <div class="card-kicker">
                <span>${esc(d.brand)}${d.canadianBrand ? ' <span class="ca-flag" title="Canadian brand">· CA</span>' : ""}</span>
                <span>${esc(d.retailer)}</span>
              </div>
              <h3 class="card-title">${esc(d.title)}</h3>
              <div class="spec-row">${renderSpecs(d)}</div>
              ${hint}
              <div class="price-block">
                <span class="price-now">${fmtCAD(d.salePrice)}</span>
                <span class="price-was">${fmtCAD(d.regularPrice)}</span>
                <span class="price-save">Save ${fmtCAD(d.savings)}</span>
              </div>
            </div>
            <div class="card-footer">
              <label class="compare-label">
                <input type="checkbox" data-compare="${esc(d.id)}" ${compared ? "checked" : ""} />
                <span>Compare</span>
              </label>
              <a class="deal-cta" href="${safeUrl(d.url)}" target="_blank" rel="noopener noreferrer sponsored">View at ${esc(d.retailer)} ↗</a>
            </div>
          </article>
        `;
        if (inFeedCount < maxInFeed && (idx + 1) % step === 0 && idx + 1 < list.length) {
          const adInner = adSlotHtml("inFeed", "In-Feed Banner", "Responsive full-width", "horizontal");
          if (adInner) {
            inFeedCount += 1;
            return `${card}<div class="ad-slot-wrap ad-infeed" aria-label="Advertisement">${adInner}</div>`;
          }
        }
        return card;
      })
      .join("");
    wireImageFallbacks(grid);
    pushAdSlots(grid);
  }

  function renderTable(list, compareMeta) {
    const tbody = $("deals-tbody");
    tbody.innerHTML = list
      .map((d) => {
        const cm = compareMeta.get(d.id);
        const compared = state.compare.has(d.id);
        const saved = state.saved.has(d.id);
        const specs = [
          d.powerSource || "",
          d.platform || "",
          d.fps ? fmtVelocity(d.fps) : "",
          d.color || "",
          d.finalSale ? "Final sale" : "",
          cm && cm.isLowest ? "Best CA" : "",
        ].filter(Boolean).join(" · ");
        return `
          <tr class="${!d.inStock ? "sold-out" : ""}">
            <td class="col-check">
              <label class="tbl-check-wrap">
                <input type="checkbox" data-compare="${esc(d.id)}" ${compared ? "checked" : ""} aria-label="Compare ${esc(d.title)}" />
                <span class="tbl-check-label">Compare</span>
              </label>
            </td>
            <td class="col-item">
              <div class="tbl-item-cell">
                ${thumbHtml(d, "tbl-thumb")}
                <div class="tbl-item-text">
                  <div class="tbl-title"><a class="tbl-title-link" href="${safeUrl(d.url)}" target="_blank" rel="noopener noreferrer sponsored">${esc(d.title)}</a></div>
                  <div class="tbl-brand">${esc(d.brand)}${d.canadianBrand ? " · CA" : ""}${!d.inStock ? " · Sold out" : ""}</div>
                  <div class="tbl-mobile-meta">${esc(d.retailer)}${specs ? ` · ${esc(specs)}` : ""}</div>
                </div>
              </div>
            </td>
            <td class="col-cat">${esc(d.category)}</td>
            <td class="col-retailer">${esc(d.retailer)}</td>
            <td class="col-sale num"><strong>${fmtCAD(d.salePrice)}</strong></td>
            <td class="col-reg num">${fmtCAD(d.regularPrice)}</td>
            <td class="col-off num accent-amber"><strong>-${d.discountPct}%</strong></td>
            <td class="col-save num">${fmtCAD(d.savings)}</td>
            <td class="col-specs">${esc(specs || "—")}</td>
            <td class="col-actions">
              <div class="tbl-actions-wrap">
                <button type="button" class="text-link tbl-save-btn${saved ? " is-saved" : ""}" data-save="${esc(d.id)}">${saved ? "Saved" : "Save"}</button>
                <a class="text-link tbl-open-link" href="${safeUrl(d.url)}" target="_blank" rel="noopener noreferrer sponsored">Open ↗</a>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");
    wireImageFallbacks(tbody);
  }

  function renderSummary(list, compareGroups) {
    $("stat-count").textContent = String(list.length);
    if (!list.length) {
      $("stat-avg").textContent = "—";
      $("stat-max").textContent = "—";
    } else {
      const avg = Math.round(list.reduce((s, d) => s + d.discountPct, 0) / list.length);
      const maxPct = Math.max(...list.map((d) => d.discountPct));
      $("stat-avg").textContent = `${avg}%`;
      $("stat-max").textContent = `-${maxPct}%`;
    }
    $("stat-matches").textContent = String(compareGroups.size);
    $("result-label").textContent = `Showing ${list.length} of ${state.deals.length} deals`;
    $("saved-count").textContent = String(state.saved.size);
  }

  function renderCompareDock() {
    const dock = $("compare-dock");
    if (!state.compare.size) {
      dock.classList.add("hidden");
      return;
    }
    dock.classList.remove("hidden");
    $("compare-count").textContent = String(state.compare.size);
    const items = [...state.compare].map((id) => state.deals.find((d) => d.id === id)).filter(Boolean);
    $("compare-dock-items").innerHTML = items
      .map((d) => `<span class="dock-pill">${esc(d.brand)} ${esc(d.title.slice(0, 26))}${d.title.length > 26 ? "…" : ""} <button type="button" data-uncompare="${esc(d.id)}" aria-label="Remove">×</button></span>`)
      .join("");
  }

  function openCompareModal() {
    const items = [...state.compare].map((id) => state.deals.find((d) => d.id === id)).filter(Boolean);
    if (!items.length) return;
    const minPrice = Math.min(...items.map((d) => d.salePrice));
    const maxDisc = Math.max(...items.map((d) => d.discountPct));
    const rows = [
      ["Brand", (d) => esc(d.brand) + (d.canadianBrand ? " (CA)" : "")],
      ["Retailer", (d) => esc(d.retailer) + (state.retailers[d.retailer]?.hq ? ` (${esc(state.retailers[d.retailer].hq)})` : "")],
      ["Sale Price", (d) => `<span class="${d.salePrice === minPrice ? "best-cell" : ""}">${fmtCAD(d.salePrice)}</span>`],
      ["Regular Price", (d) => fmtCAD(d.regularPrice)],
      ["Discount", (d) => `<span class="${d.discountPct === maxDisc ? "best-cell" : ""}">-${d.discountPct}% (${fmtCAD(d.savings)} off)</span>`],
      ["Deal Type", (d) => esc(d.dealType)],
      ["Availability", (d) => (d.inStock ? "In stock" : "Sold out")],
      ["Returns", (d) => (d.finalSale ? "Final sale" : esc(state.retailers[d.retailer]?.returnNote || "Standard"))],
      ["Free Shipping", (d) => (qualifiesFreeShip(d) ? '<span class="best-cell">Qualifies</span>' : `Over $${state.retailers[d.retailer]?.freeShippingOver || "—"}`)],
      ["Power Source", (d) => esc(d.powerSource || "—")],
      ["Platform", (d) => esc(d.platform || "—")],
      ["Velocity", (d) => esc(d.fps ? fmtVelocity(d.fps) : "—")],
      ["MOSFET / ETU", (d) => (d.mosfet ? "Yes" : "—")],
      ["Full Metal / CNC", (d) => (d.fullMetal ? "Yes" : "—")],
      ["Finish / Camo", (d) => esc(d.color || "—")],
      ["Link", (d) => `<a class="text-link" href="${safeUrl(d.url)}" target="_blank" rel="noopener noreferrer sponsored">View at ${esc(d.retailer)} ↗</a>`],
    ];
    const body = $("compare-body");
    body.innerHTML = `
      <table class="compare-table">
        <thead>
          <tr><th>Field</th>${items.map((d) => `<th>${thumbHtml(d, "cmp-thumb")}${esc(d.title)}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${rows.map(([label, fn]) => `<tr><th>${esc(label)}</th>${items.map((d) => `<td>${fn(d)}</td>`).join("")}</tr>`).join("")}
        </tbody>
      </table>
    `;
    wireImageFallbacks(body);
    $("compare-modal").showModal();
  }

  function openSavedModal() {
    const items = [...state.saved].map((id) => state.deals.find((d) => d.id === id)).filter(Boolean);
    const body = $("saved-body");
    if (!items.length) {
      body.innerHTML = `<p style="color:var(--ink-muted)">No saved gear yet. Bookmark any deal card to build a loadout watchlist and calculate total CAD savings.</p>`;
    } else {
      const totalSale = items.reduce((s, d) => s + d.salePrice, 0);
      const totalReg = items.reduce((s, d) => s + d.regularPrice, 0);
      const totalSave = totalReg - totalSale;
      body.innerHTML = `
        <div class="saved-summary">
          <div><span>Loadout Total</span><strong>${fmtCAD(totalSale)}</strong></div>
          <div><span>Retail Value</span><strong>${fmtCAD(totalReg)}</strong></div>
          <div><span>Total Saved</span><strong class="accent-amber">${fmtCAD(totalSave)}</strong></div>
        </div>
        <div class="saved-list">
          ${items.map((d) => `
            <div class="saved-row">
              <div style="display:flex;align-items:center;gap:10px;min-width:0">
                ${thumbHtml(d, "saved-thumb")}
                <div class="saved-row-info">
                  <strong>${esc(d.brand)} — ${esc(d.title)}</strong>
                  <span>${esc(d.retailer)} · ${fmtCAD(d.salePrice)} (-${d.discountPct}%)</span>
                </div>
              </div>
              <div style="display:flex;gap:8px;align-items:center;flex-shrink:0">
                <a class="text-link" href="${safeUrl(d.url)}" target="_blank" rel="noopener noreferrer sponsored">Open ↗</a>
                <button type="button" class="text-link" data-unsaved-modal="${esc(d.id)}">Remove</button>
              </div>
            </div>
          `).join("")}
        </div>
      `;
      wireImageFallbacks(body);
    }
    $("saved-modal").showModal();
  }

  function resetAll() {
    state.category = "All";
    state.search = "";
    state.brandSearch = "";
    state.retailersSelected.clear();
    state.brandsSelected.clear();
    state.dealTypesSelected.clear();
    state.powersSelected.clear();
    state.platformsSelected.clear();
    state.colorsSelected.clear();
    state.priceMin = null;
    state.priceMax = state.absMaxPrice;
    state.minDiscount = 0;
    state.playstyleFilter = "all";
    state.inStockOnly = true;
    state.replicasOnly = false;
    state.mosfetOnly = false;
    state.fullMetalOnly = false;
    state.canadianOnly = false;
    state.noFinalSale = false;
    state.freeShipOnly = false;
    state.compareOnly = false;
    state.savedOnly = false;

    $("search-input").value = "";
    $("brand-search").value = "";
    $("price-min").value = "";
    $("price-max").value = "";
    $("price-slider").value = String(state.absMaxPrice);
    $("discount-slider").value = "0";
    $("discount-label").textContent = "Any";
    $("playstyle-filter").value = "all";
    $("toggle-instock").checked = true;
    $("toggle-replicas").checked = false;
    $("toggle-mosfet").checked = false;
    $("toggle-fullmetal").checked = false;
    $("toggle-canadian").checked = false;
    $("toggle-nofinalsale").checked = false;
    $("toggle-freeship").checked = false;
    $("toggle-compareonly").checked = false;
    $("toggle-savedonly").checked = false;
    render();
  }

  function render() {
    const { groups, meta } = computeCompareIndex(state.deals);
    const filtered = sortDeals(getFilteredDeals(), meta);

    renderCategories();
    renderDynamicFacets();
    renderActiveChips();
    renderSummary(filtered, groups);
    renderCompareDock();
    syncUrlAndTitle();

    const empty = filtered.length === 0;
    $("empty-state").classList.toggle("hidden", !empty);
    $("deals-grid").classList.toggle("hidden", empty || state.view !== "grid");
    $("deals-table-wrap").classList.toggle("hidden", empty || state.view !== "table");

    if (!empty) {
      if (state.view === "grid") renderCards(filtered, meta);
      else renderTable(filtered, meta);
    }
  }

  function setDrawer(open) {
    $("filter-sidebar").classList.toggle("open", open);
    $("drawer-backdrop").classList.toggle("hidden", !open);
    $("open-filters-btn").setAttribute("aria-expanded", String(open));
  }

  function wireDialogLightDismissFallback() {
    // Fallback for browsers without native <dialog closedby="any"> support (e.g. Safari)
    if ("closedBy" in HTMLDialogElement.prototype) return;
    document.querySelectorAll('dialog[closedby="any"]').forEach((dialog) => {
      dialog.addEventListener("click", (event) => {
        if (event.target !== dialog) return;
        const rect = dialog.getBoundingClientRect();
        const isInside =
          rect.top <= event.clientY &&
          event.clientY <= rect.top + rect.height &&
          rect.left <= event.clientX &&
          event.clientX <= rect.left + rect.width;
        if (!isInside) dialog.close();
      });
    });
  }

  function bindEvents() {
    wireDialogLightDismissFallback();

    $("open-filters-btn").addEventListener("click", () => setDrawer(true));
    $("close-filters-btn").addEventListener("click", () => setDrawer(false));
    $("drawer-backdrop").addEventListener("click", () => setDrawer(false));

    $("brand-reset").addEventListener("click", (e) => { e.preventDefault(); resetAll(); });
    $("reset-filters-btn").addEventListener("click", resetAll);
    $("empty-reset-btn").addEventListener("click", resetAll);

    let searchTimer;
    $("search-input").addEventListener("input", (e) => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => { state.search = e.target.value; render(); }, 100);
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        $("search-input").focus();
      } else if (e.key === "Escape") {
        setDrawer(false);
      }
    });

    $("brand-search").addEventListener("input", (e) => { state.brandSearch = e.target.value; renderDynamicFacets(); });

    $("category-strip").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-cat]");
      if (!btn) return;
      state.category = btn.dataset.cat;
      render();
    });

    $("filter-sidebar").addEventListener("change", (e) => {
      const t = e.target;
      if (t.dataset.retailer) {
        t.checked ? state.retailersSelected.add(t.dataset.retailer) : state.retailersSelected.delete(t.dataset.retailer);
      } else if (t.dataset.brand) {
        t.checked ? state.brandsSelected.add(t.dataset.brand) : state.brandsSelected.delete(t.dataset.brand);
      } else if (t.dataset.dealtype) {
        t.checked ? state.dealTypesSelected.add(t.dataset.dealtype) : state.dealTypesSelected.delete(t.dataset.dealtype);
      } else if (t.id === "toggle-instock") state.inStockOnly = t.checked;
      else if (t.id === "toggle-replicas") state.replicasOnly = t.checked;
      else if (t.id === "toggle-mosfet") state.mosfetOnly = t.checked;
      else if (t.id === "toggle-fullmetal") state.fullMetalOnly = t.checked;
      else if (t.id === "toggle-canadian") state.canadianOnly = t.checked;
      else if (t.id === "toggle-nofinalsale") state.noFinalSale = t.checked;
      else if (t.id === "toggle-freeship") state.freeShipOnly = t.checked;
      else if (t.id === "toggle-compareonly") state.compareOnly = t.checked;
      else if (t.id === "toggle-savedonly") state.savedOnly = t.checked;
      else if (t.id === "playstyle-filter") state.playstyleFilter = t.value;
      else return;
      render();
    });

    $("filter-sidebar").addEventListener("click", (e) => {
      const b = e.target.closest(".mini-chip");
      if (!b) return;
      const toggleSet = (set, val) => (set.has(val) ? set.delete(val) : set.add(val));
      if (b.dataset.power) toggleSet(state.powersSelected, b.dataset.power);
      else if (b.dataset.platform) toggleSet(state.platformsSelected, b.dataset.platform);
      else if (b.dataset.color) toggleSet(state.colorsSelected, b.dataset.color);
      else if (b.dataset.maxPrice) {
        const v = Number(b.dataset.maxPrice);
        state.priceMin = null;
        state.priceMax = state.priceMax === v ? state.absMaxPrice : v;
        $("price-min").value = "";
        $("price-max").value = state.priceMax === state.absMaxPrice ? "" : String(state.priceMax);
        $("price-slider").value = String(state.priceMax);
      } else if (b.dataset.minDisc) {
        const v = Number(b.dataset.minDisc);
        state.minDiscount = state.minDiscount === v ? 0 : v;
        $("discount-slider").value = String(state.minDiscount);
        $("discount-label").textContent = state.minDiscount ? `${state.minDiscount}%+` : "Any";
      } else return;
      render();
    });

    $("price-min").addEventListener("input", (e) => {
      state.priceMin = e.target.value === "" ? null : Math.max(0, Number(e.target.value));
      render();
    });
    $("price-max").addEventListener("input", (e) => {
      const val = e.target.value === "" ? state.absMaxPrice : Math.max(0, Number(e.target.value));
      state.priceMax = val;
      $("price-slider").value = String(Math.min(val, state.absMaxPrice));
      render();
    });
    $("price-slider").addEventListener("input", (e) => {
      state.priceMax = Number(e.target.value);
      $("price-max").value = state.priceMax === state.absMaxPrice ? "" : String(state.priceMax);
      render();
    });
    $("discount-slider").addEventListener("input", (e) => {
      state.minDiscount = Number(e.target.value);
      $("discount-label").textContent = state.minDiscount ? `${state.minDiscount}%+` : "Any";
      render();
    });

    $("active-chips").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-chip-idx]");
      if (!btn) return;
      const fn = $("active-chips")._handlers?.[Number(btn.dataset.chipIdx)];
      if (fn) { fn(); render(); }
    });

    $("sort-select").addEventListener("change", (e) => { state.sort = e.target.value; render(); });
    $("view-grid-btn").addEventListener("click", () => {
      state.view = "grid";
      $("view-grid-btn").classList.add("active");
      $("view-table-btn").classList.remove("active");
      $("view-grid-btn").setAttribute("aria-pressed", "true");
      $("view-table-btn").setAttribute("aria-pressed", "false");
      render();
    });
    $("view-table-btn").addEventListener("click", () => {
      state.view = "table";
      $("view-table-btn").classList.add("active");
      $("view-grid-btn").classList.remove("active");
      $("view-table-btn").setAttribute("aria-pressed", "true");
      $("view-grid-btn").setAttribute("aria-pressed", "false");
      render();
    });

    $("unit-toggle-btn").addEventListener("click", () => {
      state.energyUnit = state.energyUnit === "FPS" ? "J" : "FPS";
      $("unit-toggle-btn").textContent = state.energyUnit === "J" ? "J (0.20g)" : "FPS";
      render();
    });

    $("main-content").addEventListener("click", (e) => {
      const saveBtn = e.target.closest("[data-save]");
      if (saveBtn) {
        const id = saveBtn.dataset.save;
        state.saved.has(id) ? state.saved.delete(id) : state.saved.add(id);
        saveJson(STORAGE_SAVED, [...state.saved]);
        render();
      }
    });

    $("main-content").addEventListener("change", (e) => {
      const cb = e.target.closest("[data-compare]");
      if (!cb) return;
      const id = cb.dataset.compare;
      if (cb.checked) {
        if (state.compare.size >= 4) {
          cb.checked = false;
          alert("You can compare up to 4 items side by side.");
          return;
        }
        state.compare.add(id);
      } else {
        state.compare.delete(id);
      }
      renderCompareDock();
    });

    $("compare-dock").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-uncompare]");
      if (!btn) return;
      state.compare.delete(btn.dataset.uncompare);
      render();
    });
    $("clear-compare-btn").addEventListener("click", () => { state.compare.clear(); render(); });
    $("open-compare-btn").addEventListener("click", openCompareModal);
    $("open-saved-btn").addEventListener("click", openSavedModal);

    $("saved-body").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-unsaved-modal]");
      if (!btn) return;
      state.saved.delete(btn.dataset.unsavedModal);
      saveJson(STORAGE_SAVED, [...state.saved]);
      openSavedModal();
      render();
    });

    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", () => $(btn.dataset.close).close());
    });
  }

  async function loadDefault() {
    const res = await fetch("data/deals.json");
    if (!res.ok) throw new Error("Failed to load deals.json");
    hydrateData(await res.json());
  }

  function mountStaticAds() {
    const topEl = $("ad-top");
    const botEl = $("ad-bottom");
    const topHtml = adSlotHtml("top", "Top Leaderboard", "Responsive (728×90 desktop / 320×100 mobile)");
    const botHtml = adSlotHtml("bottom", "Bottom Leaderboard", "Responsive (728×90 desktop / 320×100 mobile)");
    topEl.innerHTML = topHtml;
    topEl.classList.toggle("hidden", !topHtml);
    botEl.innerHTML = botHtml;
    botEl.classList.toggle("hidden", !botHtml);
    pushAdSlots(topEl);
    pushAdSlots(botEl);
  }

  async function init() {
    bindEvents();
    mountStaticAds();
    try {
      await loadDefault();
    } catch {
      $("result-label").textContent = "Unable to load deals right now. Please refresh the page.";
    }
  }

  init();
})();
