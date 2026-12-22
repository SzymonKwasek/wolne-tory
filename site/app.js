// Wolne tory – main screen.
// Reads pools.json and every pool's data file (data/*.json, written by the
// scrapers), then shows which pools have free lanes at the chosen day and
// time. No framework, no build step.

"use strict";

const BASE = "./";                        // pools.json and data/ live next to this file
const TZ = "Europe/Warsaw";
const GLIWICE = { lat: 50.2945, lon: 18.6714 };  // Rynek, used for distances
const DAY_CHIPS = 7;                      // Teraz, Dziś, Jutro + 4 more days
const WEEKDAYS = ["nd", "pn", "wt", "śr", "cz", "pt", "sb"];

const state = {
  pools: [],          // [{...pool info from pools.json, data: file contents or null}]
  date: null,         // "2026-12-22"
  minutes: null,      // 0..1439
  now: true,          // "Teraz" selected: follow the clock
  sort: "free",       // "free" | "distance"
  hidden: new Set(),  // ids of pools the user chose not to see
  // Where distances are measured from. Your position never leaves the
  // browser: it is only used in distanceKm() below.
  origin: { ...GLIWICE, mine: false },
};

const LOCATION_KEY = "wolne-tory:use-location";  // remembers "yes", never the position
// Remembers the HIDDEN pools (not the shown ones), so pools added to the site
// later show up without anyone having to tick them.
const HIDDEN_KEY = "wolne-tory:hidden-pools";

// ---------- time helpers -----------------------------------------------------

// Current date and time *in Poland*, whatever the phone's time zone is.
function polandNow() {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    }).formatToParts(new Date()).map(p => [p.type, p.value])
  );
  return {
    date: `${parts.year}-${parts.month}-${parts.day}`,
    minutes: Number(parts.hour) * 60 + Number(parts.minute),
  };
}

const toMin = hhmm => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3, 5));
const fmt = m => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;

function addDays(isoDate, n) {
  const d = new Date(isoDate + "T12:00:00Z");   // noon UTC: safe from DST jumps
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

function dayLabel(isoDate, today) {
  if (isoDate === today) return "Dziś";
  if (isoDate === addDays(today, 1)) return "Jutro";
  const d = new Date(isoDate + "T12:00:00Z");
  return `${WEEKDAYS[d.getUTCDay()]} ${d.getUTCDate()}`;
}

// Great-circle distance in km (haversine formula).
function distanceKm(a, b) {
  const rad = x => x * Math.PI / 180;
  const dLat = rad(b.lat - a.lat), dLon = rad(b.lon - a.lon);
  const h = Math.sin(dLat / 2) ** 2 +
            Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.asin(Math.sqrt(h));
}

// ---------- reading the data -------------------------------------------------

// Set when any file came from the service worker's saved copy (offline).
let servedFromCache = false;

async function getJson(path) {
  const r = await fetch(BASE + path, { cache: "no-cache" });  // ask the server if it changed
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
  if (r.headers.get("X-From-Cache") === "1") servedFromCache = true;
  return r.json();
}

async function loadAll() {
  const info = await getJson("pools.json");
  // Load every pool file in parallel; one missing file must not break the page.
  const results = await Promise.allSettled(info.pools.map(p => getJson(p.data_file)));
  return info.pools.map((p, i) => ({
    ...p,
    km: distanceKm(state.origin, p),
    data: results[i].status === "fulfilled" ? results[i].value : null,
  }));
}

// ---------- location ---------------------------------------------------------

function setOrigin(origin) {
  state.origin = origin;
  for (const p of state.pools) p.km = distanceKm(origin, p);
  document.getElementById("origin").textContent = origin.mine
    ? "Odległości od Ciebie (lokalizacja zostaje w telefonie)."
    : "Odległości od centrum Gliwic.";
  document.getElementById("locate").textContent = origin.mine
    ? "Odległość od centrum Gliwic" : "Użyj mojej lokalizacji";
}

// Ask the browser for the position. The browser shows its own permission
// prompt; we never see anything unless the user agrees.
function locate() {
  const out = document.getElementById("origin");
  if (!("geolocation" in navigator)) {
    out.textContent = "Ta przeglądarka nie udostępnia lokalizacji.";
    return;
  }
  out.textContent = "Ustalanie lokalizacji…";
  navigator.geolocation.getCurrentPosition(
    pos => {
      localStorage.setItem(LOCATION_KEY, "1");
      setOrigin({ lat: pos.coords.latitude, lon: pos.coords.longitude, mine: true });
      if (state.sort === "free") state.sort = "distance";  // that's why they asked
      update();
    },
    err => {
      localStorage.removeItem(LOCATION_KEY);
      setOrigin({ ...GLIWICE, mine: false });
      out.textContent = err.code === err.PERMISSION_DENIED
        ? "Brak zgody na lokalizację – odległości od centrum Gliwic."
        : "Nie udało się ustalić lokalizacji – odległości od centrum Gliwic.";
      update();
    },
    // Low accuracy is plenty for "which pool is nearer" and is faster.
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 5 * 60 * 1000 },
  );
}

// On a later visit, use the location again only if the user said yes before
// AND the browser still has the permission (so no surprise prompt on load).
async function restoreLocation() {
  if (localStorage.getItem(LOCATION_KEY) !== "1" || !navigator.permissions) return;
  try {
    const perm = await navigator.permissions.query({ name: "geolocation" });
    if (perm.state === "granted") locate();
  } catch { /* some browsers can't query this permission: just skip */ }
}

// ---------- lane counts ------------------------------------------------------
// Most pools give free lanes (free_min..free_max). Delfin gives only lanes
// TAKEN ("busy") and never its total, so those intervals have no free counts.

const hasFree = iv => iv.status === "open" && (iv.busy != null || iv.free_max > 0);
const sameCount = (a, b) => a.free_min === b.free_min && a.free_max === b.free_max && a.busy === b.busy;

function busyText(n) {
  if (n === 0) return "wszystkie wolne";
  if (n === 1) return "1 tor zajęty";
  return n <= 4 ? `${n} tory zajęte` : `${n} torów zajętych`;
}

// What does this pool look like at (date, minutes)?
// Returns {kind: "free"|"closed"|"unknown"|"nodata", ...details}.
function poolAt(pool, date, minutes) {
  if (!pool.data) return { kind: "nodata", text: "nie udało się wczytać danych" };
  const day = pool.data.days.find(d => d.date === date);
  if (!day) return { kind: "nodata", text: "brak danych na ten dzień" };
  if (day.status === "unknown") {
    return { kind: "unknown", text: day.holiday ? `${day.holiday} – sprawdź stronę basenu`
                                                : "basen nie podał grafiku – sprawdź stronę" };
  }
  const ivs = day.intervals;
  const i = ivs.findIndex(iv => toMin(iv.from) <= minutes && minutes < toMin(iv.to));
  const iv = i >= 0 ? ivs[i] : null;

  if (!iv || iv.status === "closed") {
    // When does it open (with free lanes) later that day?
    const next = ivs.find(x => toMin(x.from) > minutes && hasFree(x));
    if (next) return { kind: "closed", text: `wolne tory od ${next.from}` };
    const opensAtAll = ivs.some(hasFree);
    const isToday = date === polandNow().date;
    return { kind: "closed", text: !opensAtAll ? (isToday ? "dziś zamknięte" : "tego dnia zamknięte")
                                               : (isToday ? "dziś już zamknięte" : "o tej porze już zamknięte") };
  }

  // Next change: the first later interval with a different number of free lanes.
  let next = null;
  for (const x of ivs.slice(i + 1)) {
    if (x.status === "closed") { next = `od ${x.from} zamknięte`; break; }
    if (!sameCount(x, iv)) {
      next = `do ${x.from}, potem ${hasFree(x) ? countText(pool, x) : "brak wolnych"}`;
      break;
    }
  }
  if (!next) next = `bez zmian do ${ivs[ivs.length - 1].to}`;
  return { kind: "free", iv, next };
}

// "3 z 6", "3–5 z 6" or "13 × 25 m" (when lanes are not the pool's usual length).
function countText(pool, iv) {
  if (iv.busy != null) return busyText(iv.busy);
  const n = iv.free_min === iv.free_max ? `${iv.free_min}` : `${iv.free_min}–${iv.free_max}`;
  if (iv.mix) return iv.mix;
  if (iv.length_m && iv.length_m !== pool.lane_length_m) return `${n} × ${iv.length_m} m`;
  if (iv.length_m === 50 || pool.lane_length_m === 50) return `${n} × ${iv.length_m || 50} m`;
  return `${n} z ${pool.total_lanes}`;
}

// How many lanes the pool has in the layout of this interval
// (Olimpijczyk: 10 lanes of 50 m, or 20 lanes of 25 m when split).
function capacity(pool, iv) {
  if (iv.length_m && pool.lane_length_m && iv.length_m < pool.lane_length_m) {
    return pool.total_lanes * Math.round(pool.lane_length_m / iv.length_m);
  }
  return pool.total_lanes;
}

// Colour level for an open interval: share of lanes that are surely free.
function level(pool, iv) {
  // Taken lanes, total unknown: only "all free" is surely plenty.
  if (iv.busy != null) return iv.busy === 0 ? "good" : "some";
  const share = iv.free_min / capacity(pool, iv);
  if (iv.free_max === 0) return "none";
  return share <= 1 / 3 ? "some" : "good";
}

// ---------- drawing ----------------------------------------------------------

const BAR_FROM = 6 * 60, BAR_TO = 22 * 60;   // every bar covers 06:00-22:00

// A day's timeline: coloured segments from the intervals, a marker at `marker`.
// Purely visual (aria-hidden): the card's text says the same thing in words.
function timeline(pool, day, marker) {
  const bar = el("div", "bar");
  bar.setAttribute("aria-hidden", "true");
  if (!day || day.status === "unknown") {
    bar.classList.add("bar-unknown");
  } else {
    for (const iv of day.intervals) {
      const from = Math.max(BAR_FROM, toMin(iv.from));
      const to = Math.min(BAR_TO, toMin(iv.to));
      if (to <= from) continue;
      const seg = el("div", "seg " + (iv.status === "open" ? level(pool, iv) : "closed"));
      seg.style.left = `${(from - BAR_FROM) / (BAR_TO - BAR_FROM) * 100}%`;
      seg.style.width = `${(to - from) / (BAR_TO - BAR_FROM) * 100}%`;
      bar.append(seg);
    }
  }
  if (marker != null && marker >= BAR_FROM && marker <= BAR_TO) {
    const m = el("div", "marker");
    m.style.left = `${(marker - BAR_FROM) / (BAR_TO - BAR_FROM) * 100}%`;
    bar.append(m);
  }
  return bar;
}

function hourScale() {
  const scale = el("div", "scale");
  scale.setAttribute("aria-hidden", "true");
  for (const h of [6, 10, 14, 18, 22]) scale.append(el("span", null, String(h).padStart(2, "0")));
  return scale;
}

// Small helper: create an element with text (never innerHTML for data).
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function renderDays() {
  const today = polandNow().date;
  const box = document.getElementById("days");
  box.replaceChildren();
  const chips = [{ label: "Teraz", now: true, date: today }];
  for (let i = 0; i < DAY_CHIPS - 1; i++) {
    const date = addDays(today, i);
    chips.push({ label: dayLabel(date, today), now: false, date });
  }
  for (const c of chips) {
    const b = el("button", "chip", c.label);
    b.type = "button";
    b.setAttribute("aria-pressed", String(c.now ? state.now : !state.now && state.date === c.date));
    b.addEventListener("click", () => {
      state.now = c.now;
      state.date = c.date;
      if (c.now) state.minutes = polandNow().minutes;
      update();
    });
    box.append(b);
  }
}

function renderPools() {
  const list = document.getElementById("pools");
  list.replaceChildren();

  const shown = state.pools.filter(p => !state.hidden.has(p.id));
  const rows = shown.map(p => ({ pool: p, at: poolAt(p, state.date, state.minutes) }));
  if (!shown.length) {
    list.append(el("li", "muted small", "Wszystkie baseny są ukryte – wybierz je w „Baseny” powyżej."));
  }
  // Share of lanes surely free (0..1), so a 6-lane pool that is completely
  // free ranks with a 20-lane pool that is completely free.
  // Pools that only report taken lanes: all free = 1, 1 taken = 1/2, 2 taken = 1/3.
  // (No free lanes = 0 explicitly: 0 / unknown total would be NaN and break sorting.)
  const score = r => r.at.kind !== "free" ? -1
    : !hasFree(r.at.iv) ? 0
    : r.at.iv.busy != null ? 1 / (1 + r.at.iv.busy)
    : r.at.iv.free_min / capacity(r.pool, r.at.iv);
  const open = r => (r.at.kind === "free" && hasFree(r.at.iv) ? 1 : 0);
  if (state.sort === "distance") {
    // Pools with free lanes first, nearest first within each group.
    rows.sort((a, b) => open(b) - open(a) || a.pool.km - b.pool.km);
  } else {
    // Highest share of free lanes first, then nearest.
    rows.sort((a, b) => score(b) - score(a) || a.pool.km - b.pool.km);
  }
  for (const b of document.querySelectorAll("[data-sort]")) {
    b.setAttribute("aria-pressed", String(b.dataset.sort === state.sort));
  }

  for (const { pool, at } of rows) {
    const li = el("li", "pool" + (at.kind === "free" ? "" : " inactive"));
    // The whole card opens the pool's details.
    const card = el("a", "card-link");
    card.href = `#pool=${encodeURIComponent(pool.id)}`;
    const head = el("div", "pool-head");
    const name = el("h2", "pool-name", pool.name);

    let badge;
    if (at.kind === "free") {
      badge = el("span", "badge " + level(pool, at.iv),
                 at.iv.free_max === 0 ? "brak wolnych" : countText(pool, at.iv));
    } else {
      badge = el("span", "badge grey",
        { closed: "zamknięte", unknown: "nie wiadomo", nodata: "brak danych" }[at.kind]);
    }
    head.append(name, badge);
    card.append(head);

    const sub = [`${pool.city}`, `${Math.round(pool.km)} km`];
    if (at.kind === "free" && at.iv.lanes && at.iv.lanes.length) sub.push(`tory ${at.iv.lanes.join(", ")}`);
    card.append(el("p", "pool-sub", sub.join(" · ")));
    card.append(el("p", "pool-next", at.kind === "free" ? at.next : at.text));
    const day = pool.data && pool.data.days.find(d => d.date === state.date);
    card.append(timeline(pool, day, state.minutes));
    if (pool.data && pool.data.source.type === "template" && at.kind !== "unknown") {
      card.append(el("span", "tag", "↻ grafik tygodniowy – może się różnić w danym dniu"));
    }
    li.append(card);
    list.append(li);
  }
}

// ---------- choosing pools ---------------------------------------------------

function loadHidden() {
  try {
    const ids = JSON.parse(localStorage.getItem(HIDDEN_KEY) || "[]");
    state.hidden = new Set(Array.isArray(ids) ? ids : []);
  } catch { state.hidden = new Set(); }
}

function saveHidden() {
  if (state.hidden.size) localStorage.setItem(HIDDEN_KEY, JSON.stringify([...state.hidden]));
  else localStorage.removeItem(HIDDEN_KEY);
}

// The "Baseny (6 z 8)" fold-out: one checkbox per pool, by city then name.
function renderFilter() {
  const box = document.getElementById("pool-list");
  box.replaceChildren();
  const pools = [...state.pools].sort((a, b) =>
    a.city.localeCompare(b.city, "pl") || a.name.localeCompare(b.name, "pl"));
  for (const p of pools) {
    const label = el("label", "pool-check");
    const box2 = document.createElement("input");
    box2.type = "checkbox";
    box2.checked = !state.hidden.has(p.id);
    box2.addEventListener("change", () => {
      if (box2.checked) state.hidden.delete(p.id); else state.hidden.add(p.id);
      saveHidden();
      renderFilterCount();
      update();
    });
    label.append(box2, el("span", null, p.name), el("span", "muted", ` · ${p.city}`));
    box.append(label);
  }
  renderFilterCount();
}

function renderFilterCount() {
  const known = state.pools.filter(p => !state.hidden.has(p.id)).length;
  document.getElementById("filter-count").textContent = `${known} z ${state.pools.length}`;
}

function setAll(visible) {
  state.hidden = visible ? new Set() : new Set(state.pools.map(p => p.id));
  saveHidden();
  renderFilter();
  update();
}

// ---------- pool details -----------------------------------------------------

// Short text for one interval: "06:00–12:00 · 6 z 6" or "20:00–22:00 · zamknięte".
function intervalText(pool, iv) {
  const range = `${iv.from}–${iv.to}`;
  if (iv.status !== "open") return `${range} · zamknięte`;
  if (iv.free_max === 0) return `${range} · brak wolnych`;
  const lanes = iv.lanes && iv.lanes.length ? ` (tory ${iv.lanes.join(", ")})` : "";
  return `${range} · ${countText(pool, iv)}${lanes}`;
}

function renderDetail(pool) {
  const box = document.getElementById("detail");
  box.replaceChildren();

  const back = el("a", "back", "← Wszystkie baseny");
  back.href = "#";
  box.append(back);

  box.append(el("h2", "detail-name", pool.name));
  const from = state.origin.mine ? "od Ciebie" : "od centrum Gliwic";
  box.append(el("p", "pool-sub", `${pool.address}, ${pool.city} · ${Math.round(pool.km)} km ${from}`));
  const lanesInfo = pool.total_lanes ? `${pool.total_lanes} torów × ${pool.lane_length_m} m`
                                     : `Tory ${pool.lane_length_m} m`;
  box.append(el("p", "pool-sub", pool.notes ? `${lanesInfo}. ${pool.notes}` : lanesInfo));

  const links = el("p", "links");
  const map = el("a", null, "Mapa ↗");
  // Opens the phone's maps app (or Google Maps in a browser) at the pool.
  map.href = `https://www.google.com/maps/search/?api=1&query=${pool.lat},${pool.lon}`;
  const site = el("a", null, "Grafik na stronie basenu ↗");
  site.href = pool.website;
  for (const a of [map, site]) { a.target = "_blank"; a.rel = "noopener"; }
  links.append(map, site);
  box.append(links);

  if (!pool.data) {
    box.append(el("p", "pool-next", "Nie udało się wczytać danych tego basenu."));
    return;
  }
  const kind = pool.data.source.type === "template"
    ? "Basen publikuje stały grafik tygodniowy – w konkretnym dniu może być inaczej."
    : "Basen publikuje grafik na konkretne dni.";
  box.append(el("p", "tag", kind));

  const today = polandNow().date;
  const list = el("div", "days");
  for (const day of pool.data.days) {
    // <details> = native, accessible "tap to expand" without any JS.
    const item = el("details", "day");
    if (day.date === state.date) item.open = true;
    const summary = el("summary");
    const label = el("span", "day-label", dayLabel(day.date, today));
    const note = day.status === "unknown" ? (day.holiday ? `${day.holiday} – nie wiadomo`
                                                         : "nie wiadomo")
               : day.status === "closed" ? "zamknięte" : "";
    summary.append(label, timeline(pool, day, day.date === today ? polandNow().minutes : null));
    if (note) summary.append(el("span", "day-note", note));
    item.append(summary);

    const ul = el("ul", "intervals");
    for (const iv of day.intervals) ul.append(el("li", null, intervalText(pool, iv)));
    if (!day.intervals.length) ul.append(el("li", null, "Brak informacji – sprawdź stronę basenu."));
    item.append(ul);
    list.append(item);
  }
  box.append(hourScale(), list);
}

// Show the list or one pool, depending on the address (#pool=<id>).
// Using the address means the phone's back button works as expected.
function route() {
  const match = location.hash.match(/^#pool=(.+)$/);
  const pool = match && state.pools.find(p => p.id === decodeURIComponent(match[1]));
  document.getElementById("list-view").hidden = Boolean(pool);
  document.getElementById("detail").hidden = !pool;
  if (pool) {
    renderDetail(pool);
    document.title = `${pool.name} – Wolne tory`;
  } else {
    document.title = "Wolne tory – baseny wokół Gliwic";
    update();
  }
  window.scrollTo(0, 0);
}

function renderFreshness() {
  const times = state.pools.filter(p => p.data).map(p => new Date(p.data.generated_at));
  if (!times.length) return;
  const oldest = new Date(Math.min(...times));
  const text = new Intl.DateTimeFormat("pl-PL", {
    timeZone: TZ, day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
  }).format(oldest);
  document.getElementById("freshness").textContent = `dane z: ${text}`;

  // Warn when the page shows saved data, or data that is simply old
  // (e.g. the daily update stopped working).
  const hoursOld = (Date.now() - oldest) / 36e5;
  const notice = document.getElementById("offline");
  if (servedFromCache) {
    notice.textContent = `Brak połączenia – pokazuję zapisane dane z ${text}.`;
  } else if (hoursOld > 36) {
    notice.textContent = `Dane są z ${text} – mogą być nieaktualne.`;
  }
  notice.hidden = !servedFromCache && hoursOld <= 36;
}

function update() {
  const slider = document.getElementById("time");
  // Keep the slider inside its range (e.g. "Teraz" at 23:30 -> 21:45).
  const m = Math.min(Number(slider.max), Math.max(Number(slider.min), state.minutes));
  slider.value = String(m - (m % 15));
  document.getElementById("time-out").textContent = fmt(state.minutes);
  renderDays();
  renderPools();
}

// ---------- start ------------------------------------------------------------

async function main() {
  const now = polandNow();
  state.date = now.date;
  state.minutes = now.minutes;

  document.getElementById("time").addEventListener("input", e => {
    state.minutes = Number(e.target.value);
    if (state.now) state.now = false;   // moving the slider leaves "Teraz"
    update();
  });

  const status = document.getElementById("status");
  try {
    state.pools = await loadAll();
    status.textContent = "";
    loadHidden();
    // Forget hidden ids of pools that no longer exist.
    state.hidden = new Set([...state.hidden].filter(id => state.pools.some(p => p.id === id)));
    renderFilter();
    document.getElementById("show-all").addEventListener("click", () => setAll(true));
    document.getElementById("hide-all").addEventListener("click", () => setAll(false));
    renderFreshness();
    window.addEventListener("hashchange", route);
    for (const b of document.querySelectorAll("[data-sort]")) {
      b.addEventListener("click", () => { state.sort = b.dataset.sort; update(); });
    }
    document.getElementById("locate").addEventListener("click", () => {
      if (state.origin.mine) {             // second tap: back to Gliwice centre
        localStorage.removeItem(LOCATION_KEY);
        setOrigin({ ...GLIWICE, mine: false });
        update();
      } else {
        locate();
      }
    });
    route();
    restoreLocation();
  } catch (err) {
    status.textContent = "Nie udało się wczytać danych. Spróbuj odświeżyć stronę.";
    console.error(err);
  }
}

main();

// Register the service worker (offline copy). Browsers allow this only on
// https:// or localhost; elsewhere the site simply works without it.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(err => console.warn("SW:", err));
}
