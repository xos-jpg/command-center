/* Obsidian Mission Control — Frontend Application */
(() => {
  const IS_SNAPSHOT = Boolean(window.__STATIC_SNAPSHOT__);
  const LOCAL_STORAGE_KEY = "vince_cc_snapshot_overrides_v1";
  const FOCUS_PREFS_KEY = "vince_cc_focus_prefs_v1";
  const SOUND_PREFS_KEY = "vince_cc_sound_prefs_v1";
  const AMBIENT_PREFS_KEY = "vince_cc_ambient_prefs_v1";
  const VIEW_STORAGE_KEY = "vince_cc_last_view_v1";
  const DEFAULT_DOC_TITLE = document.title;
  const WHEEL_HOURS = [0, 1, 2, 3, 4];
  const WHEEL_MINS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55];
  const WHEEL_ITEM_H = 38;
  const SOUND_LEVELS = { off: 0, quiet: 0.42, normal: 1.0, crisp: 1.55 };
  const SOUND_PROFILES = {
    obsidian: {
      label: "Matte Glass",
      wave: "triangle",
      accentWave: "sine",
      baseHz: 587.33,
      noiseFreq: 2600,
      noiseQ: 3.2,
      noiseDecay: 0.014,
      toneDecay: 0.022,
      chimeNotes: [587.33, 739.99, 880, 1174.66],
      breakNotes: [659.25, 880],
    },
    clinical: {
      label: "Soft Telemetry",
      wave: "sine",
      accentWave: "sine",
      baseHz: 659.25,
      noiseFreq: 3200,
      noiseQ: 4.5,
      noiseDecay: 0.009,
      toneDecay: 0.018,
      chimeNotes: [659.25, 880, 1046.5],
      breakNotes: [783.99, 1046.5],
    },
    nord: {
      label: "Frosted Ceramic",
      wave: "sine",
      accentWave: "triangle",
      baseHz: 659.25,
      noiseFreq: 3500,
      noiseQ: 3.8,
      noiseDecay: 0.012,
      toneDecay: 0.024,
      chimeNotes: [659.25, 987.77, 1318.51, 1479.98],
      breakNotes: [739.99, 987.77],
    },
    mocha: {
      label: "Warm Wood",
      wave: "triangle",
      accentWave: "sine",
      baseHz: 392.0,
      noiseFreq: 1350,
      noiseQ: 2.2,
      noiseDecay: 0.016,
      toneDecay: 0.026,
      chimeNotes: [392.0, 493.88, 587.33, 739.99],
      breakNotes: [440.0, 587.33],
    },
    paper: {
      label: "Watch & Desk Bell",
      wave: "triangle",
      accentWave: "sine",
      baseHz: 523.25,
      noiseFreq: 1950,
      noiseQ: 3.6,
      noiseDecay: 0.015,
      toneDecay: 0.024,
      chimeNotes: [523.25, 659.25, 783.99, 1046.5],
      breakNotes: [587.33, 783.99],
    },
    light: {
      label: "Precision Detent",
      wave: "sine",
      accentWave: "triangle",
      baseHz: 554.37,
      noiseFreq: 2300,
      noiseQ: 3.0,
      noiseDecay: 0.011,
      toneDecay: 0.018,
      chimeNotes: [554.37, 659.25, 830.61],
      breakNotes: [659.25, 830.61],
    },
  };

  const state = {
    data: null,
    view: "overview",
    accountFilter: "all",
    inboxFilter: "active",
    inboxQuery: "",
    scheduleFilter: "all",
    driveFilter: "all",
    driveQuery: "",
    libraryTab: "drive",
    studioFilter: "all",
    studioQuery: "",
    selectedSubject: null,
    selected: new Map(),
    lastSelectedKey: null,
    paletteOpen: false,
    paletteIndex: 0,
    paletteItems: [],
    noteTarget: null,
    soundLevel: "normal",
    ambient: { mode: "off", volume: 0.35, clock: false, clockStyle: "mantel", chimeMin: 15 },
    ritualTab: "morning",
    ritualTargetMin: 120,
    slotTargetTaskId: null,
    pomo: {
      mode: "focus",
      focusMinutes: 25,
      breakMinutes: 5,
      minutes: 25,
      subject: "General",
      taskKey: "",
      taskLabel: "",
      phase: "idle",
      sessionTotalSeconds: 25 * 60,
      secondsLeft: 25 * 60,
      endTimestamp: null,
      timerId: null,
      suppressWheelSync: false,
      lastHourIdx: 0,
      lastMinIdx: 5,
      autoCycle: false,
      flowMode: false,
      longBreakMinutes: 15,
      sprintsCompleted: 0,
      overtimeSeconds: 0,
      overtimeChimed: false,
      pipWindow: null,
      pipVideo: null,
      pipCanvas: null,
      desktopPipOpen: false,
      lastPipPayloadJson: "",
    },
  };

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(url) {
    const s = String(url ?? "").trim();
    if (s.startsWith("https://") || s.startsWith("http://") || s.startsWith("/")) return s;
    return "#";
  }

  function toast(msg, opts = {}) {
    const stack = document.getElementById("toast-stack");
    if (!stack) return;
    const el = document.createElement("div");
    el.className = "toast";

    const span = document.createElement("span");
    span.className = "toast-msg";
    span.textContent = msg;
    el.appendChild(span);

    if (opts.actionLabel && typeof opts.onAction === "function") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "toast-action";
      btn.textContent = opts.actionLabel;
      let acted = false;
      btn.addEventListener("click", () => {
        if (acted) return;
        acted = true;
        el.remove();
        opts.onAction();
      });
      el.appendChild(btn);
    }

    stack.appendChild(el);
    const duration = Number.isFinite(opts.durationMs) ? opts.durationMs : opts.actionLabel ? 5500 : 3200;
    let timerId = setTimeout(() => el.remove(), duration);
    el.addEventListener("mouseenter", () => {
      if (timerId) {
        clearTimeout(timerId);
        timerId = null;
      }
    });
    el.addEventListener("mouseleave", () => {
      if (!timerId) timerId = setTimeout(() => el.remove(), 2200);
    });
  }

  function updatePillCount(pillEl, count) {
    if (!pillEl) return;
    if (!pillEl.dataset.baseLabel) {
      pillEl.dataset.baseLabel = pillEl.textContent.trim();
    }
    pillEl.innerHTML = `${escapeHtml(pillEl.dataset.baseLabel)} <span class="pill-count mono${count === 0 ? " is-zero" : ""}">${count}</span>`;
  }

  function recomputeLocalCounts() {
    if (!state.data) return;
    state.data.meta = state.data.meta || {};
    const c = (state.data.meta.counts = state.data.meta.counts || {});
    const emails = (state.data.emails || []).filter((e) => !e.triage?.hidden && !e.triage?.irrelevant);
    c.urgent_count = emails.filter((e) => e.category === "Urgent" && !e.triage?.done && !isSnoozed(e)).length;
    c.unread_count = emails.filter((e) => e.is_unread && !e.triage?.done).length;
    c.new_drive_count = (state.data.drive_files || []).filter(
      (f) => f.is_new && !f.triage?.done && !f.triage?.hidden && !f.triage?.irrelevant
    ).length;
    c.open_tasks_count = (state.data.tasks || []).filter((t) => !t.completed).length;
  }

  async function refreshDashboardData() {
    if (IS_SNAPSHOT) {
      toast("Snapshot mode is offline");
      return;
    }
    const btn = document.getElementById("btn-sync-refresh");
    btn?.classList.add("is-spinning");
    try {
      await loadData();
      playSound("confirm");
      const ls = state.data?.meta?.last_sync;
      const syncTs = ls ? Date.parse(ls.completed_at || ls.started_at || "") : NaN;
      const staleHours = Number.isFinite(syncTs) ? (Date.now() - syncTs) / 3600000 : Infinity;
      if (staleHours >= 18) {
        toast(`Reloaded local DB · Last Google sync ${relativeTime(ls?.completed_at || ls?.started_at)} (run Antigravity sync for new emails)`);
      } else {
        toast("Dashboard refreshed");
      }
    } catch (err) {
      toast(`Refresh failed: ${err.message}`);
    } finally {
      btn?.classList.remove("is-spinning");
    }
  }

  function loadSnapshotOverrides() {
    try {
      return JSON.parse(localStorage.getItem(LOCAL_STORAGE_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function saveSnapshotOverrides(mutator) {
    const curr = loadSnapshotOverrides();
    mutator(curr);
    localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify(curr));
  }

  async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(txt || `HTTP ${res.status}`);
    }
    return res.json();
  }

  async function loadData() {
    if (IS_SNAPSHOT) {
      const cloned = structuredClone(window.__STATIC_SNAPSHOT__);
      const ov = loadSnapshotOverrides();
      if (ov.triage) {
        for (const listName of ["emails", "drive_files", "events", "studio_artifacts"]) {
          const type = listName === "emails" ? "email" : listName === "drive_files" ? "drive" : listName === "events" ? "event" : "studio";
          cloned[listName] = (cloned[listName] || [])
            .map((item) => {
              const k = `${type}:${item.id}`;
              if (ov.triage[k]) item.triage = { ...item.triage, ...ov.triage[k] };
              return item;
            })
            .filter((item) => !item.triage?.hidden);
        }
      }
      if (Array.isArray(ov.tasks)) cloned.tasks = ov.tasks;
      state.data = cloned;
      document.getElementById("snapshot-mode-pill").classList.remove("hidden");
    } else {
      state.data = await apiFetch("/api/bootstrap");
    }
    if (!state.selectedSubject && state.data.subjects?.length) {
      state.selectedSubject = state.data.subjects[0].name;
    }
    renderAll();
  }

  const THEMES = [
    { id: "obsidian", label: "Obsidian", mode: "dark", fontHint: "Inter · IBM Plex Mono", swatches: ["#090b10", "#11141c", "#2563eb"] },
    { id: "clinical", label: "Midnight Clinical", mode: "dark", fontHint: "Chakra Petch · IBM Plex", swatches: ["#061014", "#0b181f", "#14b8a6"] },
    { id: "nord", label: "Nordic Frost", mode: "dark", fontHint: "Syne · DM Sans · Fira", swatches: ["#191e28", "#212734", "#7dd3fc"] },
    { id: "mocha", label: "Catppuccin Mocha", mode: "dark", fontHint: "Bricolage · Nunito · Space", swatches: ["#13121c", "#1b1927", "#c084fc"] },
    { id: "paper", label: "Warm Paper", mode: "light", fontHint: "Source Serif 4 · Courier Prime", swatches: ["#f3f0ea", "#faf8f4", "#8a522c"] },
    { id: "light", label: "Crisp Light", mode: "light", fontHint: "Roboto Slab · Jakarta", swatches: ["#f4f6fa", "#ffffff", "#2563eb"] },
  ];

  const THEME_FONT_URLS = {
    clinical: "https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap",
    nord: "https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Syne:wght@600;700&display=swap",
    mocha: "https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;700&family=Nunito:wght@400;500;600;700&display=swap",
    paper: "https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600;700&display=swap",
    light: "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Roboto+Slab:wght@600;700&display=swap",
  };

  function ensureThemeFonts(themeId) {
    const href = THEME_FONT_URLS[themeId];
    let link = document.getElementById("theme-font-link");
    if (!href) {
      if (link) link.remove();
      return;
    }
    if (!link) {
      link = document.createElement("link");
      link.id = "theme-font-link";
      link.rel = "stylesheet";
      document.head.appendChild(link);
    }
    if (link.getAttribute("href") !== href) {
      link.setAttribute("href", href);
    }
  }

  function isLightTheme() {
    const id = document.documentElement.getAttribute("data-theme") || "obsidian";
    const found = THEMES.find((t) => t.id === id);
    return found ? found.mode === "light" : id === "light";
  }

  function renderThemeMenu(activeId) {
    const menu = document.getElementById("theme-menu");
    if (!menu) return;
    menu.innerHTML = THEMES.map(
      (t) => `
      <button class="theme-option ${t.id === activeId ? "active" : ""}" data-set-theme="${escapeHtml(t.id)}" role="menuitem">
        <span class="theme-option-left">
          <span class="theme-swatches">${t.swatches.map((c) => `<span class="theme-swatch" style="background:${c}"></span>`).join("")}</span>
          <span>
            <span class="theme-option-name">${escapeHtml(t.label)}</span>
            <span class="theme-font-sub">${escapeHtml(t.fontHint)}</span>
          </span>
        </span>
        <span class="theme-mode-tag">${escapeHtml(t.mode)}</span>
      </button>`
    ).join("");
  }

  function buildThemeFaviconUrl(accentHex) {
    const svg = `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='${accentHex}'/><g fill='none' stroke='#ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round' transform='translate(4 4)'><path d='M12 2L2 7l10 5 10-5-10-5z'/><path d='M2 17l10 5 10-5'/><path d='M2 12l10 5 10-5'/></g></svg>`;
    return `data:image/svg+xml,${encodeURIComponent(svg)}`;
  }

  function applyTheme(themeId, shouldRerender = true) {
    const normalized = themeId === "dark" ? "obsidian" : themeId;
    const found = THEMES.find((t) => t.id === normalized) || THEMES[0];
    document.documentElement.setAttribute("data-theme", found.id);
    ensureThemeFonts(found.id);
    localStorage.setItem("vince_cc_theme", found.id);
    const metaTheme = document.getElementById("meta-theme-color");
    if (metaTheme) metaTheme.setAttribute("content", found.swatches[0]);
    const favicon = document.getElementById("app-favicon");
    if (favicon) favicon.setAttribute("href", buildThemeFaviconUrl(found.swatches[2]));
    const lbl = document.getElementById("theme-active-label");
    const dot = document.getElementById("theme-active-dot");
    if (lbl) lbl.textContent = found.label;
    if (dot) dot.style.background = found.swatches[2];
    renderThemeMenu(found.id);
    if (shouldRerender && state.data) renderAll();
    updatePomoPip();
    updateSoundUI();
  }

  function subjectTheme(name) {
    const s = (state.data?.subjects || []).find((x) => x.name === name);
    return s?.theme || { h1_bg: "#1E293B", h2_text: "#94A3B8", tint_bg: "#F8FAFC", tint_border: "#475569" };
  }

  function subjectChipHtml(name) {
    if (!name || name === "General" || name === "Personal") {
      return `<span class="chip acct">${escapeHtml(name || "General")}</span>`;
    }
    const th = subjectTheme(name);
    const isLight = isLightTheme();
    const bg = isLight ? escapeHtml(th.tint_bg) : `${escapeHtml(th.h1_bg)}55`;
    const fg = isLight ? escapeHtml(th.h1_bg) : "#E2E8F0";
    const bd = isLight ? escapeHtml(th.tint_border) : `${escapeHtml(th.tint_border)}88`;
    return `<span class="chip" style="background:${bg};color:${fg};border-color:${bd}">${escapeHtml(name)}</span>`;
  }

  function relativeTime(isoStr) {
    if (!isoStr) return "";
    const dt = new Date(isoStr);
    if (Number.isNaN(dt.getTime())) return isoStr;
    const diffSec = Math.floor((Date.now() - dt.getTime()) / 1000);
    if (diffSec < 60 && diffSec >= 0) return "just now";
    const absMin = Math.round(Math.abs(diffSec) / 60);
    if (absMin < 60) return diffSec >= 0 ? `${absMin}m ago` : `in ${absMin}m`;
    const absHr = Math.round(absMin / 60);
    if (absHr < 48) return diffSec >= 0 ? `${absHr}h ago` : `in ${absHr}h`;
    const absDay = Math.round(absHr / 24);
    return diffSec >= 0 ? `${absDay}d ago` : `in ${absDay}d`;
  }

  function parseTargetMs(targetIso) {
    if (!targetIso) return NaN;
    const raw = String(targetIso).trim();
    if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) {
      return new Date(`${raw}T00:00:00+08:00`).getTime();
    }
    return new Date(raw).getTime();
  }

  function pad2(n) {
    return String(Math.floor(n)).padStart(2, "0");
  }

  function formatCountdown(targetIso, nowMs = Date.now()) {
    const targetMs = parseTargetMs(targetIso);
    if (Number.isNaN(targetMs)) return { text: "TBD", soon: false, expired: false };
    const diffMs = targetMs - nowMs;
    if (diffMs <= 0) return { text: "Now / Past", soon: true, expired: true };
    const totalSecs = Math.max(1, Math.ceil(diffMs / 1000));
    const days = Math.floor(totalSecs / 86400);
    const hrs = Math.floor((totalSecs % 86400) / 3600);
    const mins = Math.floor((totalSecs % 3600) / 60);
    const secs = totalSecs % 60;
    let text;
    if (days > 0) {
      text = `${days}d ${hrs}h ${pad2(mins)}m`;
    } else if (hrs > 0) {
      text = `${hrs}h ${pad2(mins)}m ${pad2(secs)}s`;
    } else if (mins > 0) {
      text = `${mins}m ${pad2(secs)}s`;
    } else {
      text = `${secs}s`;
    }
    return { text, soon: days <= 3, expired: false };
  }

  function formatMilestoneSub(next) {
    if (!next) return "Add a custom deadline";
    const title = String(next.title || "").trim();
    const subj = String(next.subject_tag || "").trim();
    const hasPrefix = Boolean(subj && subj !== "General" && !title.toLowerCase().startsWith(subj.toLowerCase()));
    const base = hasPrefix ? `${subj}: ${title}` : title;
    return next.location ? `${base} · ${next.location}` : base;
  }

  function getNextMilestone(nowMs = Date.now()) {
    const cds = state.data?.countdowns || [];
    const upcoming = cds.find((c) => {
      const ms = parseTargetMs(c.target_iso);
      return !Number.isNaN(ms) && ms > nowMs;
    });
    return upcoming || state.data?.meta?.counts?.next_exam || cds[0] || null;
  }

  function updateCountdowns() {
    if (!state.data) return;
    const nowMs = Date.now();
    const valEl = document.getElementById("kpi-next-milestone-value");
    const subEl = document.getElementById("kpi-next-milestone-sub");
    if (valEl && subEl) {
      const next = getNextMilestone(nowMs);
      const nextVal = next ? formatCountdown(next.target_iso, nowMs).text : "None";
      const nextSub = formatMilestoneSub(next);
      if (valEl.textContent !== nextVal) valEl.textContent = nextVal;
      if (subEl.textContent !== nextSub) subEl.textContent = nextSub;
    }
    document.querySelectorAll("[data-countdown-target]").forEach((el) => {
      const cd = formatCountdown(el.dataset.countdownTarget, nowMs);
      if (el.textContent !== cd.text) el.textContent = cd.text;
      el.classList.toggle("soon", cd.soon);
    });
  }

  function formatEventWhen(ev) {
    const dt = new Date(ev.start_iso);
    if (Number.isNaN(dt.getTime())) return ev.start_iso;
    const dStr = dt.toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "Asia/Manila" });
    if (ev.is_all_day) return `${dStr} · All day`;
    const tStr = dt.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "Asia/Manila" });
    return `${dStr} · ${tStr}`;
  }

  function isSnoozed(item) {
    const s = item?.triage?.snoozed_until;
    return Boolean(s && new Date(s).getTime() > Date.now());
  }

  function isHiddenOrIrrelevant(item) {
    return Boolean(item?.triage?.hidden || item?.triage?.irrelevant);
  }

  function isSelected(itemType, itemId) {
    return state.selected.has(`${itemType}:${String(itemId)}`);
  }

  function renderBulkBar() {
    const bar = document.getElementById("bulk-bar");
    if (!bar) return;
    const count = state.selected.size;
    bar.classList.toggle("hidden", count === 0);
    document.getElementById("bulk-count").textContent = `${count} selected`;
  }

  function clearSelection() {
    state.selected.clear();
    state.lastSelectedKey = null;
    document.querySelectorAll(".select-check").forEach((cb) => {
      cb.checked = false;
    });
    document.querySelectorAll(".item-card.selected, .task-row.selected").forEach((el) => el.classList.remove("selected"));
    renderBulkBar();
  }

  function toggleSelection(itemType, itemId, checked, rowEl = null) {
    const k = `${itemType}:${String(itemId)}`;
    if (checked) state.selected.set(k, { item_type: itemType, item_id: String(itemId) });
    else state.selected.delete(k);
    state.lastSelectedKey = k;
    if (rowEl) rowEl.classList.toggle("selected", checked);
    renderBulkBar();
  }

  function selectAllInContainer(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;
    const boxes = Array.from(container.querySelectorAll(".select-check"));
    if (!boxes.length) return toast("No visible items to select");
    const allChecked = boxes.every((b) => b.checked);
    for (const cb of boxes) {
      const next = !allChecked;
      cb.checked = next;
      const card = cb.closest("[data-item-id]");
      if (card) toggleSelection(card.dataset.itemType, card.dataset.itemId, next, card);
    }
  }

  function matchesAccount(item) {
    if (state.accountFilter === "all") return true;
    return item.account_label === state.accountFilter;
  }

  function filteredEmails() {
    return (state.data?.emails || []).filter((e) => !e.triage?.hidden && matchesAccount(e));
  }

  function filteredDrive() {
    return (state.data?.drive_files || []).filter((d) => !d.triage?.hidden && matchesAccount(d));
  }

  function updateClock() {
    const now = new Date();
    const hour = Number(now.toLocaleString("en-US", { hour: "numeric", hour12: false, timeZone: "Asia/Manila" }));
    let greet = "Good evening";
    if (hour < 12) greet = "Good morning";
    else if (hour < 18) greet = "Good afternoon";
    document.getElementById("greeting-text").textContent = `${greet}, Vince`;
    document.getElementById("manila-clock").textContent = now.toLocaleTimeString("en-US", {
      hour12: true,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      timeZone: "Asia/Manila",
    });
    document.getElementById("manila-date").textContent = now.toLocaleDateString("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
      year: "numeric",
      timeZone: "Asia/Manila",
    });
    updateCountdowns();
  }

  function setNavBadge(id, count) {
    const el = document.getElementById(id);
    if (!el) return;
    const n = Number(count) || 0;
    el.textContent = String(n);
    el.classList.toggle("hidden", n === 0);
  }

  function renderSidebar() {
    const d = state.data;
    const activeEmails = filteredEmails().filter((e) => !e.triage?.done && !isHiddenOrIrrelevant(e) && !isSnoozed(e));
    const urgentCount = activeEmails.filter((e) => e.category === "Urgent" || e.category === "Classroom" || e.priority === "high").length;
    const newDrive = filteredDrive().filter((f) => f.is_new && !f.triage?.done && !isHiddenOrIrrelevant(f)).length;

    setNavBadge("badge-urgent", urgentCount);
    setNavBadge("badge-today", d.meta?.counts?.today_events_count ?? 0);
    setNavBadge("badge-drive-new", newDrive);

    const subjEl = document.getElementById("sidebar-subjects");
    subjEl.innerHTML = (d.subjects || [])
      .map(
        (s) => `<button class="subj-chip-mini" data-subj-jump="${escapeHtml(s.name)}"><span class="subj-dot" style="background:${escapeHtml(s.theme?.tint_border || "#475569")}"></span>${escapeHtml(s.name)}</button>`
      )
      .join("");

    const ls = d.meta?.last_sync;
    const dot = document.getElementById("sync-dot");
    const stText = document.getElementById("sync-status-text");
    const stMeta = document.getElementById("sync-meta-text");
    if (ls) {
      const syncTs = Date.parse(ls.completed_at || ls.started_at || "");
      const isStale = Number.isFinite(syncTs) && (Date.now() - syncTs) >= 18 * 3600 * 1000;
      dot.classList.toggle("warn", ls.status !== "success" || isStale);
      if (ls.status !== "success") {
        stText.textContent = `Sync: ${ls.status}`;
      } else if (isStale) {
        stText.textContent = `Stale · ${relativeTime(ls.completed_at || ls.started_at)}`;
      } else {
        stText.textContent = `Synced ${relativeTime(ls.completed_at || ls.started_at)}`;
      }
      stMeta.textContent = `${d.emails.length} emails · ${d.events.length} events · ${d.drive_files.length} files`;
    } else {
      dot.classList.add("warn");
      stText.textContent = "No data loaded";
      stMeta.textContent = "Run sync.py --full";
    }
    const snapLink = document.getElementById("snapshot-drive-link");
    if (d.meta?.snapshot_drive_url) {
      snapLink.href = safeUrl(d.meta.snapshot_drive_url);
      snapLink.classList.remove("hidden");
    } else {
      snapLink.classList.add("hidden");
    }
  }

  function getAvailableSubjectNames() {
    return ["General", ...(state.data?.subjects || []).map((s) => s.name), "Personal"];
  }

  function resolvePomoTaskInfo(taskKey) {
    if (!taskKey || !state.data) return null;
    if (taskKey.startsWith("goal:")) {
      const gid = taskKey.slice(5);
      const g = (state.data.goals || []).find((x) => String(x.id) === gid);
      if (!g) return null;
      return {
        key: taskKey,
        kind: "goal",
        goalId: g.id,
        label: g.title,
        subject: g.subject_tag || "General",
        completable: false,
      };
    }
    if (taskKey.startsWith("goaltask:")) {
      const parts = taskKey.split(":");
      const gid = parts[1];
      const tid = parts[2];
      const g = (state.data.goals || []).find((x) => String(x.id) === gid);
      const t = g?.tasks?.find((x) => String(x.id) === tid);
      if (!g || !t || t.completed) return null;
      return {
        key: taskKey,
        kind: "goaltask",
        goalId: g.id,
        taskId: t.id,
        label: t.title,
        goalTitle: g.title,
        subject: g.subject_tag || "General",
        completable: true,
      };
    }
    if (taskKey.startsWith("task:")) {
      const tid = taskKey.slice(5);
      const t = (state.data.tasks || []).find((x) => String(x.id) === tid && !x.completed);
      if (!t) return null;
      return {
        key: taskKey,
        kind: "task",
        taskId: t.id,
        label: t.title,
        subject: t.subject_tag || "General",
        completable: true,
      };
    }
    return null;
  }

  function populatePomoTaskSelects() {
    const goals = (state.data?.goals || []).filter((g) => g.status !== "archived");
    const openTasks = (state.data?.tasks || []).filter((t) => !t.completed);
    const parts = [`<option value="">Free Focus (no task)</option>`];

    if (goals.length) {
      const goalOpts = [];
      for (const g of goals) {
        if (g.status === "completed") continue;
        goalOpts.push(
          `<option value="goal:${g.id}">◎ ${escapeHtml(g.title)} (${escapeHtml(g.subject_tag || "General")})</option>`
        );
        for (const t of g.tasks || []) {
          if (t.completed) continue;
          goalOpts.push(
            `<option value="goaltask:${g.id}:${t.id}">↳ ${escapeHtml(t.title)} — ${escapeHtml(g.title)}</option>`
          );
        }
      }
      if (goalOpts.length) {
        parts.push(`<optgroup label="Goals &amp; Itemized Tasks">${goalOpts.join("")}</optgroup>`);
      }
    }

    if (openTasks.length) {
      const taskOpts = openTasks.map(
        (t) => `<option value="task:${t.id}">☐ ${escapeHtml(t.title)} (${escapeHtml(t.subject_tag || "General")})</option>`
      );
      parts.push(`<optgroup label="Today Tasks">${taskOpts.join("")}</optgroup>`);
    }

    const html = parts.join("");
    const resolved = resolvePomoTaskInfo(state.pomo.taskKey);
    if (!resolved) {
      state.pomo.taskKey = "";
      state.pomo.taskLabel = "";
    } else {
      state.pomo.taskLabel = resolved.label;
    }

    for (const id of ["pomo-task-select", "goals-pomo-task-select"]) {
      const el = document.getElementById(id);
      if (el) {
        el.innerHTML = html;
        el.value = state.pomo.taskKey || "";
      }
    }
  }

  function syncPomoSubjectSelects() {
    const names = getAvailableSubjectNames();
    const targetSubj = names.includes(state.pomo.subject) ? state.pomo.subject : "General";
    state.pomo.subject = targetSubj;
    for (const id of ["pomo-subject-select", "goals-pomo-subject-select"]) {
      const el = document.getElementById(id);
      if (el) el.value = targetSubj;
    }
  }

  function selectPomoTask(taskKey, { autoStart = false } = {}) {
    const info = resolvePomoTaskInfo(taskKey);
    if (!info) {
      state.pomo.taskKey = "";
      state.pomo.taskLabel = "";
    } else {
      state.pomo.taskKey = info.key;
      state.pomo.taskLabel = info.label;
      const names = getAvailableSubjectNames();
      if (info.subject && names.includes(info.subject)) {
        state.pomo.subject = info.subject;
        syncPomoSubjectSelects();
      }
    }
    for (const id of ["pomo-task-select", "goals-pomo-task-select"]) {
      const el = document.getElementById(id);
      if (el) el.value = state.pomo.taskKey || "";
    }
    savePomoPrefs();
    if (autoStart) {
      if (state.pomo.mode !== "focus") switchPomoMode("focus");
      if (state.pomo.phase !== "running") startPomo();
      else renderPomoUI();
      if (info) toast(`Focusing on: ${info.label}`);
      return;
    }
    renderPomoUI();
  }

  async function completeSelectedPomoTask() {
    const info = resolvePomoTaskInfo(state.pomo.taskKey);
    if (!info || !info.completable) return;
    if (info.kind === "goaltask") {
      if (IS_SNAPSHOT) return toast("Updating goal tasks requires the local server");
      const res = await fetch(`/api/goals/${info.goalId}/tasks/${info.taskId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ completed: true }),
      });
      if (!res.ok) return toast("Could not update goal task");
      const g = (state.data?.goals || []).find((x) => String(x.id) === String(info.goalId));
      const t = g?.tasks?.find((x) => String(x.id) === String(info.taskId));
      if (t) t.completed = true;
      if (g) g.completed_tasks = (g.tasks || []).filter((x) => x.completed).length;
      state.pomo.taskKey = "";
      state.pomo.taskLabel = "";
      savePomoPrefs();
      playSound("complete");
      toast(`Completed: ${info.label}`);
      renderGoals();
      populatePomoTaskSelects();
      renderPomoUI();
      return;
    }
    if (info.kind === "task") {
      playSound("complete");
      if (IS_SNAPSHOT) {
        saveSnapshotOverrides((o) => {
          o.tasks = (o.tasks || []).map((t) => (String(t.id) === String(info.taskId) ? { ...t, completed: 1 } : t));
          o.taskDone = o.taskDone || {};
          o.taskDone[info.taskId] = true;
        });
        state.pomo.taskKey = "";
        state.pomo.taskLabel = "";
        savePomoPrefs();
        await loadData();
      } else {
        await apiFetch(`/api/tasks/${info.taskId}`, { method: "PATCH", body: JSON.stringify({ completed: true }) });
        state.pomo.taskKey = "";
        state.pomo.taskLabel = "";
        savePomoPrefs();
        await loadData();
      }
      toast(`Completed: ${info.label}`);
    }
  }

  function populateSelects() {
    const names = getAvailableSubjectNames();
    const opts = names.map((n) => `<option value="${escapeHtml(n)}">${escapeHtml(n)}</option>`).join("");
    for (const id of ["pomo-subject-select", "goals-pomo-subject-select", "goal-subject-input", "m-task-subject", "m-dl-subject"]) {
      const el = document.getElementById(id);
      if (!el) continue;
      const prev = el.value;
      el.innerHTML = opts;
      if (prev && names.includes(prev)) el.value = prev;
    }
    syncPomoSubjectSelects();
    populatePomoTaskSelects();
  }

  function renderKPIs() {
    const c = state.data.meta.counts;
    const next = getNextMilestone();
    const nextCd = next ? formatCountdown(next.target_iso) : null;
    const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Manila" });
    const todayEvs = (state.data.events || []).filter((ev) => ev.start_iso.slice(0, 10) === todayStr);
    const nextEvTitle = todayEvs[0]?.title || "Clear schedule today";

    const cards = [
      {
        label: "Next Exam / Milestone",
        val: nextCd ? nextCd.text : "None",
        sub: formatMilestoneSub(next),
        jump: "schedule",
        valId: "kpi-next-milestone-value",
        subId: "kpi-next-milestone-sub",
        valClass: "kpi-countdown",
      },
      {
        label: "Today's Schedule",
        val: `${todayEvs.length}`,
        sub: nextEvTitle,
        jump: "schedule",
      },
      {
        label: "Urgent & Classroom",
        val: `${c.urgent_count}`,
        sub: `${c.unread_count} unread across inboxes`,
        jump: "inbox",
      },
      {
        label: "New Drive Drops",
        val: `${c.new_drive_count}`,
        sub: `${state.data.drive_files.length} tracked files`,
        jump: "drive",
      },
      {
        label: "Focus Today",
        val: `${c.focus_minutes_today}m`,
        sub: `${c.focus_streak_days}d streak · ${c.open_tasks_count} open`,
        jump: "focus",
      },
    ];

    document.getElementById("kpi-grid").innerHTML = cards
      .map(
        (k) => `
        <button type="button" class="kpi-card" data-jump="${k.jump}">
          <div class="kpi-label">${escapeHtml(k.label)}</div>
          <div class="kpi-value mono${k.valClass ? ` ${k.valClass}` : ""}"${k.valId ? ` id="${k.valId}"` : ""}>${escapeHtml(k.val)}</div>
          <div class="kpi-sub"${k.subId ? ` id="${k.subId}"` : ""}>${escapeHtml(k.sub)}</div>
        </button>`
      )
      .join("");
  }

  function emailCardHtml(em) {
    const tr = em.triage || {};
    const sel = isSelected("email", em.id);
    const catClass =
      em.category === "Urgent" ? "urgent" : em.category === "Classroom" ? "classroom" : em.category === "Med School" ? "med" : "personal";
    const cls = ["item-card", tr.pinned ? "pinned" : "", em.is_unread ? "unread" : "", sel ? "selected" : ""].filter(Boolean).join(" ");
    return `
      <article class="${cls}" data-item-type="email" data-item-id="${escapeHtml(em.id)}">
        <div class="item-top">
          <input type="checkbox" class="select-check" aria-label="Select email" ${sel ? "checked" : ""} />
          <span class="chip ${catClass}">${escapeHtml(em.category)}</span>
          ${subjectChipHtml(em.subject_tag)}
          <span class="chip acct">${escapeHtml(em.account_label)}</span>
          ${em.due_hint ? `<span class="chip due">${escapeHtml(em.due_hint)}</span>` : ""}
          ${tr.irrelevant ? `<span class="chip acct">Irrelevant</span>` : ""}
          <span class="item-time">${escapeHtml(relativeTime(em.received_at))}</span>
        </div>
        <div class="item-title">${escapeHtml(em.subject)}</div>
        <div class="item-sender">${escapeHtml(em.sender_name)} &lt;${escapeHtml(em.sender_email)}&gt;</div>
        <div class="item-snippet">${escapeHtml(em.snippet)}</div>
        ${tr.note ? `<div class="item-note">Note: ${escapeHtml(tr.note)}</div>` : ""}
        <div class="item-actions">
          <button class="act-btn ${tr.pinned ? "active" : ""}" data-act="pin">${tr.pinned ? "Pinned" : "Pin"}</button>
          <button class="act-btn" data-act="done">${tr.done ? "Reopen" : "Done"}</button>
          <button class="act-btn" data-act="snooze-4h">Snooze 4h</button>
          <button class="act-btn" data-act="snooze-tmrw">Tomorrow</button>
          <button class="act-btn" data-act="note">Note</button>
          <button class="act-btn" data-act="promote">→ Task</button>
          <button class="act-btn" data-act="irrelevant">${tr.irrelevant ? "Restore" : "Irrelevant"}</button>
          <button class="act-btn danger" data-act="delete" title="Remove from Command Center">Delete</button>
          <a class="act-btn" href="${safeUrl(em.gmail_url)}" target="_blank" rel="noopener">Gmail ↗</a>
        </div>
      </article>`;
  }

  function driveCardHtml(df) {
    const tr = df.triage || {};
    const sel = isSelected("drive", df.id);
    const cls = ["item-card", tr.pinned ? "pinned" : "", sel ? "selected" : ""].filter(Boolean).join(" ");
    const showAcctChip = df.account_label && String(df.account_label).toLowerCase() !== String(df.subject_tag || "").toLowerCase();
    return `
      <article class="${cls}" data-item-type="drive" data-item-id="${escapeHtml(df.id)}">
        <div class="item-top">
          <input type="checkbox" class="select-check" aria-label="Select file" ${sel ? "checked" : ""} />
          ${df.is_new ? `<span class="chip new-badge">NEW</span>` : ""}
          <span class="chip acct">${escapeHtml(df.file_kind)}</span>
          ${subjectChipHtml(df.subject_tag)}
          ${showAcctChip ? `<span class="chip acct">${escapeHtml(df.account_label)}</span>` : ""}
          ${tr.irrelevant ? `<span class="chip acct">Irrelevant</span>` : ""}
          <span class="item-time">${escapeHtml(relativeTime(df.modified_time))}</span>
        </div>
        <div class="item-title">${escapeHtml(df.name)}</div>
        <div class="item-sender">Source: ${escapeHtml(df.source_label)}</div>
        ${tr.note ? `<div class="item-note">Note: ${escapeHtml(tr.note)}</div>` : ""}
        <div class="item-actions">
          <button class="act-btn ${tr.pinned ? "active" : ""}" data-act="pin">${tr.pinned ? "Pinned" : "Pin"}</button>
          <button class="act-btn" data-act="note">Note</button>
          <button class="act-btn" data-act="promote">→ Task</button>
          <button class="act-btn" data-act="irrelevant">${tr.irrelevant ? "Restore" : "Irrelevant"}</button>
          <button class="act-btn danger" data-act="delete" title="Remove from Command Center">Delete</button>
          <a class="act-btn" href="${safeUrl(df.web_url)}" target="_blank" rel="noopener">Open in Drive ↗</a>
        </div>
      </article>`;
  }

  function renderOverview() {
    // Priority Action Queue
    const emails = filteredEmails()
      .filter((e) => !e.triage?.done && !isHiddenOrIrrelevant(e) && !isSnoozed(e))
      .sort((a, b) => {
        const pinDiff = (b.triage?.pinned ? 1 : 0) - (a.triage?.pinned ? 1 : 0);
        if (pinDiff !== 0) return pinDiff;
        return (b.priority_score || 0) - (a.priority_score || 0) || (b.received_ts || 0) - (a.received_ts || 0);
      });
    const queue = emails.filter((e) => e.triage?.pinned || e.priority === "high" || e.category === "Classroom" || e.category === "Urgent" || e.is_unread).slice(0, 7);
    document.getElementById("overview-action-queue").innerHTML = queue.length
      ? queue.map(emailCardHtml).join("")
      : `<div class="empty-state">Inbox Zero for priority items right now.</div>`;

    // Recent Drive Drops
    const drives = filteredDrive().filter((d) => !d.triage?.done && !isHiddenOrIrrelevant(d)).slice(0, 5);
    document.getElementById("overview-drive-drops").innerHTML = drives.length
      ? drives.map(driveCardHtml).join("")
      : `<div class="empty-state">No Drive items synced yet.</div>`;

    // Countdowns
    const cds = (state.data.countdowns || []).slice(0, 5);
    document.getElementById("overview-countdowns").innerHTML = cds.length
      ? cds
          .map((c) => {
            const cd = formatCountdown(c.target_iso);
            return `
              <div class="countdown-row">
                <div class="min-w-0">
                  <div class="item-title truncate">${escapeHtml(c.title)}</div>
                  <div class="item-sender">${subjectChipHtml(c.subject_tag)} ${c.location ? "· " + escapeHtml(c.location) : ""}</div>
                </div>
                <span class="countdown-badge ${cd.soon ? "soon" : ""}" data-countdown-target="${escapeHtml(c.target_iso)}">${escapeHtml(cd.text)}</span>
              </div>`;
          })
          .join("")
      : `<div class="empty-state">No upcoming exams or custom deadlines.</div>`;

    // 7-Day Timeline (Calendar events + timeblocked Today tasks)
    const nowSec = Math.floor(Date.now() / 1000) - 3600;
    const sevenDaysSec = nowSec + 7 * 86400;
    const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Manila" });
    const upcomingEvents = (state.data.events || []).filter((ev) => ev.start_ts >= nowSec && ev.start_ts <= sevenDaysSec);
    const todayTimedEvents = (state.data.events || []).filter((ev) => !ev.is_all_day && ev.start_iso.slice(0, 10) === todayStr);
    const scheduledTasks = (state.data.tasks || []).filter((t) => !t.completed && t.scheduled_start);

    // Workload Meter
    const wmEl = document.getElementById("workload-meter");
    if (wmEl) {
      let calMin = 0;
      for (const ev of todayTimedEvents) {
        const sMs = Date.parse(ev.start_iso);
        const eMs = Date.parse(ev.end_iso);
        if (Number.isFinite(sMs) && Number.isFinite(eMs) && eMs > sMs) {
          calMin += Math.round((eMs - sMs) / 60000);
        } else {
          calMin += 60;
        }
      }
      const openTasks = (state.data.tasks || []).filter((t) => !t.completed);
      const taskMin = openTasks.reduce((acc, t) => acc + (Number(t.est_minutes) || (t.scheduled_start ? 30 : 0)), 0);
      const totalMin = calMin + taskMin;
      const pct = Math.min(100, Math.round((totalMin / (14 * 60)) * 100));
      const fmtHm = (m) => (m >= 60 ? `${Math.floor(m / 60)}h ${m % 60 ? `${m % 60}m` : ""}`.trim() : `${m}m`);
      wmEl.innerHTML = `
        <div class="workload-row">
          <span>Today's Load: <strong class="mono">${fmtHm(totalMin)}</strong></span>
          <span class="workload-sub mono">Cal ${fmtHm(calMin)} · Tasks ${fmtHm(taskMin)}</span>
        </div>
        <div class="workload-track"><div class="workload-fill ${totalMin > 540 ? "is-heavy" : ""}" style="width:${pct}%"></div></div>
      `;
    }

    const timelineItems = [
      ...upcomingEvents.map((ev) => ({
        sortKey: ev.start_iso,
        html: `
          <div class="timeline-row ${ev.event_type === "exam" ? "exam" : ""} ${ev.start_iso.slice(0, 10) === todayStr ? "today" : ""}">
            <div class="timeline-when">${escapeHtml(formatEventWhen(ev))}</div>
            <div class="min-w-0">
              <div class="item-title title-sm truncate">${escapeHtml(ev.title)}</div>
              <div class="item-sender">${subjectChipHtml(ev.subject_tag)} ${ev.location ? "· " + escapeHtml(ev.location) : ""}</div>
            </div>
          </div>`,
      })),
      ...scheduledTasks.map((t) => ({
        sortKey: `${todayStr}T${t.scheduled_start}:00+08:00`,
        html: `
          <div class="timeline-row today is-task" tabindex="0" role="button" data-pomo-focus-task="task:${t.id}" title="Click to focus on this task">
            <div class="timeline-when mono">Today ${escapeHtml(t.scheduled_start)}</div>
            <div class="min-w-0">
              <div class="item-title title-sm truncate">${escapeHtml(t.title)}</div>
              <div class="item-sender">${subjectChipHtml(t.subject_tag)} · Task · ${Number(t.est_minutes) || 30}m</div>
            </div>
          </div>`,
      })),
    ]
      .sort((a, b) => a.sortKey.localeCompare(b.sortKey))
      .slice(0, 14);

    document.getElementById("overview-timeline").innerHTML = timelineItems.length
      ? timelineItems.map((x) => x.html).join("")
      : `<div class="empty-state">No events in the next 7 days.</div>`;

    // Focus + Today Tasks
    renderFocusTargetProgress();
    const tasks = state.data.tasks || [];
    document.getElementById("overview-tasks").innerHTML = tasks.length
      ? tasks
          .map(
            (t) => `
            <div class="task-row ${t.completed ? "done" : ""} ${isSelected("task", t.id) ? "selected" : ""}" data-task-id="${t.id}" data-item-type="task" data-item-id="${t.id}">
              <input type="checkbox" class="select-check" title="Select task for bulk action" ${isSelected("task", t.id) ? "checked" : ""} />
              <input type="checkbox" class="task-toggle" title="Mark task complete" ${t.completed ? "checked" : ""} />
              <span class="task-title" title="${escapeHtml(t.title)}">${escapeHtml(t.title)}</span>
              ${subjectChipHtml(t.subject_tag)}
              <button type="button" class="act-btn task-est-btn mono" data-task-est="${t.id}" title="Cycle estimated minutes">${t.est_minutes ? `${t.est_minutes}m` : "+m"}</button>
              <button type="button" class="act-btn task-slot-btn mono" data-task-slot="${t.id}" title="Timeblock on Today's timeline">${t.scheduled_start ? escapeHtml(t.scheduled_start) : `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/></svg>`}</button>
              ${t.source_url ? `<a class="act-btn" href="${safeUrl(t.source_url)}" target="_blank" rel="noopener" title="Open source" aria-label="Open source"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg></a>` : ""}
              <button class="act-btn task-del" title="Delete task" aria-label="Delete task"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
            </div>`
          )
          .join("")
      : `<div class="empty-state">No tasks yet. <button type="button" class="link-btn" id="empty-add-task-btn">Add a task</button></div>`;

    renderHabits();
    renderRitualUI();
  }

  function renderHabits() {
    const strip = document.getElementById("habit-strip");
    if (!strip) return;
    const habits = state.data?.habits || [];
    const checkSvg = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>`;
    const xSvg = `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`;
    strip.innerHTML = habits.length
      ? habits
          .map(
            (h) => `
            <div class="habit-pill ${h.completed_today ? "done" : ""}" data-habit-id="${h.id}">
              <button type="button" class="habit-toggle-btn" data-habit-toggle="${h.id}" aria-pressed="${h.completed_today ? "true" : "false"}" title="Toggle ${escapeHtml(h.name)}">
                <span class="habit-icon" aria-hidden="true">${h.completed_today ? checkSvg : escapeHtml(h.icon || "✓")}</span>
                <span class="habit-name">${escapeHtml(h.name)}</span>
                ${h.streak_days > 0 ? `<span class="habit-streak mono">${h.streak_days}d</span>` : ""}
              </button>
              <button type="button" class="habit-del-btn" data-habit-del="${h.id}" title="Remove habit" aria-label="Remove habit">${xSvg}</button>
            </div>`
          )
          .join("")
      : `<span class="habit-empty">No habits yet</span>`;
  }

  function getStudyTargetMin() {
    const m = state.data?.rituals?.morning;
    return m && Number(m.study_target_min) > 0 ? Number(m.study_target_min) : 0;
  }

  function formatFocusProgressText(todayMin, streakDays, targetMin) {
    const mins = Number(todayMin) || 0;
    const streak = Number(streakDays) || 0;
    if (targetMin > 0) {
      const pct = Math.min(100, Math.round((mins / targetMin) * 100));
      return `${mins}m / ${targetMin}m (${pct}%) · ${streak}d streak`;
    }
    return `${mins}m focused today · ${streak}d streak`;
  }

  function renderFocusTargetProgress() {
    const f = state.data?.focus || { today_minutes: 0, streak_days: 0 };
    const targetMin = getStudyTargetMin();
    const text = formatFocusProgressText(f.today_minutes, f.streak_days, targetMin);
    const dockSub = document.getElementById("dock-focus-sub");
    if (dockSub) dockSub.textContent = text;
    const gSub = document.getElementById("goals-pomo-sub");
    if (gSub) gSub.textContent = text;
    const sSub = document.getElementById("studio-focus-summary");
    if (sSub) {
      sSub.textContent = targetMin > 0
        ? `${f.today_minutes || 0}m / ${targetMin}m today · ${f.streak_days || 0}-day streak`
        : `${f.today_minutes || 0}m today · ${f.streak_days || 0}-day streak`;
    }
    const track = document.getElementById("dock-study-target-track");
    const fill = document.getElementById("dock-study-target-fill");
    if (track && fill) {
      if (targetMin > 0) {
        const pct = Math.min(100, Math.round(((f.today_minutes || 0) / targetMin) * 100));
        track.classList.remove("hidden");
        track.title = `Study target: ${f.today_minutes || 0}m / ${targetMin}m (${pct}%)`;
        fill.style.width = `${pct}%`;
        fill.classList.toggle("is-complete", pct >= 100);
      } else {
        track.classList.add("hidden");
      }
    }
  }

  function renderRitualUI() {
    const rituals = state.data?.rituals || {};
    const morning = rituals.morning || null;
    const evening = rituals.evening || null;
    const pill = document.getElementById("ritual-intention-pill");
    if (pill) {
      if (morning?.intention) {
        const targetSuffix = morning.study_target_min ? ` · ${Math.round(Number(morning.study_target_min) / 60 * 10) / 10}h target` : "";
        pill.textContent = `Focus: ${morning.intention}${targetSuffix}`;
        pill.title = "Click to edit Daily Ritual";
        pill.classList.remove("hidden");
      } else if (morning?.study_target_min) {
        pill.textContent = `Study Target: ${morning.study_target_min}m`;
        pill.title = "Click to edit Daily Ritual";
        pill.classList.remove("hidden");
      } else {
        pill.classList.add("hidden");
      }
    }
    renderFocusTargetProgress();
    const btn = document.getElementById("btn-daily-ritual");
    if (btn) {
      const hr = Number(new Date().toLocaleString("en-US", { timeZone: "Asia/Manila", hour: "numeric", hour12: false }));
      const isEve = hr >= 17;
      const done = isEve ? Boolean(evening) : Boolean(morning);
      const iconSvg = isEve
        ? `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`
        : `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>`;
      btn.innerHTML = `${iconSvg}<span>${isEve ? "Shutdown" : "Plan Day"}</span>`;
      btn.classList.toggle("is-done", done);
    }
  }

  function renderRitualHistory() {
    const listEl = document.getElementById("ritual-history-list");
    if (!listEl) return;
    const history = state.data?.rituals?.history || [];
    if (!history.length) {
      listEl.innerHTML = `<div class="empty-state">No saved rituals yet. Save a Morning Plan or Evening Shutdown to build your log.</div>`;
      return;
    }
    listEl.innerHTML = history
      .map((entry) => {
        const m = entry.morning;
        const e = entry.evening;
        const targetBadge = m?.study_target_min
          ? `<span class="ritual-history-target">${m.study_target_min}m target</span>`
          : "";
        const mRow = m
          ? `<div class="ritual-history-row"><small>Plan</small>${escapeHtml(m.intention || "Study target set")}</div>`
          : "";
        const eRow = e?.win_note
          ? `<div class="ritual-history-row"><small>Shutdown</small>${escapeHtml(e.win_note)}</div>`
          : "";
        return `
          <div class="ritual-history-card">
            <div class="ritual-history-head">
              <span class="ritual-history-date">${escapeHtml(entry.date)}</span>
              ${targetBadge}
            </div>
            ${mRow}
            ${eRow}
          </div>`;
      })
      .join("");
  }

  function openRitualModal(tab = null) {
    const hr = Number(new Date().toLocaleString("en-US", { timeZone: "Asia/Manila", hour: "numeric", hour12: false }));
    const nextTab = tab || (hr >= 17 ? "evening" : "morning");
    state.ritualTab = nextTab;
    const rituals = state.data?.rituals || {};
    const morning = rituals.morning || {};
    const evening = rituals.evening || {};
    state.ritualTargetMin = Number(morning.study_target_min) || 120;

    document.querySelectorAll(".ritual-tab[data-ritual-tab]").forEach((b) => {
      const active = b.dataset.ritualTab === nextTab;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", String(active));
    });
    document.getElementById("ritual-morning-fields")?.classList.toggle("hidden", nextTab !== "morning");
    document.getElementById("ritual-evening-fields")?.classList.toggle("hidden", nextTab !== "evening");
    document.getElementById("ritual-history-fields")?.classList.toggle("hidden", nextTab !== "history");
    document.getElementById("ritual-save-btn")?.classList.toggle("hidden", nextTab === "history");

    const carryBox = document.getElementById("ritual-carryover-box");
    const carry = rituals.yesterday_carryover;
    if (carryBox) {
      if (carry?.win_note) {
        carryBox.innerHTML = `<strong>Last shutdown (${escapeHtml(carry.date)}):</strong> ${escapeHtml(carry.win_note)}`;
        carryBox.classList.remove("hidden");
      } else {
        carryBox.classList.add("hidden");
      }
    }

    const intInp = document.getElementById("ritual-intention-input");
    if (intInp) intInp.value = morning.intention || "";
    const winInp = document.getElementById("ritual-win-input");
    if (winInp) winInp.value = evening.win_note || "";
    document.querySelectorAll(".ritual-target-btn").forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.targetMin) === state.ritualTargetMin);
    });

    const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Manila" });
    const todayEvs = (state.data?.events || []).filter((ev) => ev.start_iso.slice(0, 10) === todayStr).length;
    const openTasks = (state.data?.tasks || []).filter((t) => !t.completed).length;
    const doneTasks = (state.data?.tasks || []).filter((t) => t.completed).length;
    const focusMin = state.data?.focus?.today_minutes || 0;
    const targetMin = getStudyTargetMin();
    const habitsDone = (state.data?.habits || []).filter((h) => h.completed_today).length;
    const habitsTotal = (state.data?.habits || []).length;

    const sumEl = document.getElementById("ritual-summary");
    if (sumEl) {
      const focusVal = targetMin > 0 ? `${focusMin}/${targetMin}m` : `${focusMin}m`;
      sumEl.innerHTML = `
        <div class="ritual-stat-box"><span class="mono">${todayEvs}</span><small>Events Today</small></div>
        <div class="ritual-stat-box"><span class="mono">${openTasks} / ${doneTasks}</span><small>Open / Done Tasks</small></div>
        <div class="ritual-stat-box"><span class="mono">${focusVal}</span><small>Focused Today</small></div>
        <div class="ritual-stat-box"><span class="mono">${habitsDone}/${habitsTotal}</span><small>Habits Checked</small></div>
      `;
    }
    if (nextTab === "history") renderRitualHistory();
    const ritualModal = document.getElementById("ritual-modal");
    if (ritualModal) openModalEl(ritualModal, nextTab === "morning" ? intInp : nextTab === "evening" ? winInp : null);
  }

  function renderInbox() {
    const allEmails = filteredEmails();
    document.querySelectorAll("#inbox-filter-pills .pill[data-filter]").forEach((pill) => {
      const pf = pill.dataset.filter;
      const cnt = allEmails.filter((em) => {
        const tr = em.triage || {};
        const sn = isSnoozed(em);
        const irr = Boolean(tr.irrelevant);
        if (pf === "irrelevant") return irr;
        if (irr) return false;
        if (pf === "active") return !tr.done && !sn;
        if (pf === "Urgent") return em.category === "Urgent" && !tr.done;
        if (pf === "Classroom") return em.category === "Classroom" && !tr.done;
        if (pf === "Med School") return em.category === "Med School" && !tr.done;
        if (pf === "Personal") return em.category === "Personal" && !tr.done;
        if (pf === "unread") return Boolean(em.is_unread) && !tr.done;
        if (pf === "pinned") return Boolean(tr.pinned);
        if (pf === "snoozed") return sn;
        if (pf === "done") return Boolean(tr.done);
        return true;
      }).length;
      updatePillCount(pill, cnt);
    });

    const f = state.inboxFilter;
    const q = state.inboxQuery.trim().toLowerCase();
    const list = allEmails.filter((em) => {
      const tr = em.triage || {};
      const sn = isSnoozed(em);
      const irr = Boolean(tr.irrelevant);
      if (f === "irrelevant") {
        if (!irr) return false;
      } else {
        if (irr) return false;
        if (f === "active" && (tr.done || sn)) return false;
        else if (f === "Urgent" && (em.category !== "Urgent" || tr.done)) return false;
        else if (f === "Classroom" && (em.category !== "Classroom" || tr.done)) return false;
        else if (f === "Med School" && (em.category !== "Med School" || tr.done)) return false;
        else if (f === "Personal" && (em.category !== "Personal" || tr.done)) return false;
        else if (f === "unread" && (!em.is_unread || tr.done)) return false;
        else if (f === "pinned" && !tr.pinned) return false;
        else if (f === "snoozed" && !sn) return false;
        else if (f === "done" && !tr.done) return false;
      }

      if (q) {
        const hay = `${em.subject} ${em.sender_name} ${em.sender_email} ${em.snippet} ${em.subject_tag}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    document.getElementById("inbox-list").innerHTML = list.length
      ? list.map(emailCardHtml).join("")
      : `<div class="empty-state">No messages match this filter.</div>`;
  }

  function renderSchedule() {
    const cds = state.data.countdowns || [];
    document.getElementById("schedule-countdown-cards").innerHTML = cds.length
      ? cds
          .map((c) => {
            const cd = formatCountdown(c.target_iso);
            return `
              <div class="item-card">
                <div class="item-top">
                  ${subjectChipHtml(c.subject_tag)}
                  <span class="chip ${c.kind === "exam" ? "urgent" : "acct"}">${escapeHtml(c.kind)}</span>
                  <span class="countdown-badge ${cd.soon ? "soon" : ""}" data-countdown-target="${escapeHtml(c.target_iso)}" style="margin-left:auto">${escapeHtml(cd.text)}</span>
                </div>
                <div class="item-title">${escapeHtml(c.title)}</div>
                <div class="item-sender">${escapeHtml(c.target_iso.slice(0, 16).replace("T", " "))}${c.location ? " · " + escapeHtml(c.location) : ""}</div>
                ${c.source === "custom" ? `<div class="item-actions"><button class="act-btn" data-del-deadline="${c.raw_id}">Delete</button></div>` : ""}
              </div>`;
          })
          .join("")
      : `<div class="empty-state">No exams or deadlines scheduled.</div>`;

    const ef = state.scheduleFilter;
    const evs = (state.data.events || []).filter((ev) => ef === "all" || ev.event_type === ef);
    const groups = new Map();
    for (const ev of evs) {
      const dayKey = ev.start_iso.slice(0, 10);
      if (!groups.has(dayKey)) groups.set(dayKey, []);
      groups.get(dayKey).push(ev);
    }

    const agendaEl = document.getElementById("schedule-agenda");
    if (!groups.size) {
      agendaEl.innerHTML = `<div class="empty-state">No calendar events match this filter.</div>`;
      return;
    }
    agendaEl.innerHTML = Array.from(groups.entries())
      .map(([day, items]) => {
        const dt = new Date(`${day}T12:00:00+08:00`);
        const label = dt.toLocaleDateString("en-US", { weekday: "long", month: "short", day: "numeric", timeZone: "Asia/Manila" });
        return `
          <div>
            <div class="agenda-day-title">${escapeHtml(label)}</div>
            <div class="stack-list">
              ${items
                .map(
                  (ev) => `
                  <div class="timeline-row ${ev.event_type === "exam" ? "exam" : ""}">
                    <div class="timeline-when">${ev.is_all_day ? "All day" : escapeHtml(new Date(ev.start_iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "Asia/Manila" }))}</div>
                    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
                      <div>
                        <div class="item-title">${escapeHtml(ev.title)}</div>
                        <div class="item-sender">${subjectChipHtml(ev.subject_tag)} <span class="chip acct">${escapeHtml(ev.calendar_name)}</span> ${ev.location ? "· " + escapeHtml(ev.location) : ""}</div>
                      </div>
                      ${ev.html_link ? `<a class="act-btn" href="${safeUrl(ev.html_link)}" target="_blank" rel="noopener">Calendar ↗</a>` : ""}
                    </div>
                  </div>`
                )
                .join("")}
            </div>
          </div>`;
      })
      .join("");
  }

  function renderDrive() {
    const allDrive = filteredDrive();
    setNavBadge("lib-count-drive", allDrive.filter((df) => !df.triage?.irrelevant).length);

    document.querySelectorAll("#drive-filter-pills .pill[data-dfilter]").forEach((pill) => {
      const f = pill.dataset.dfilter;
      let cnt = 0;
      if (f === "irrelevant") cnt = allDrive.filter((df) => Boolean(df.triage?.irrelevant)).length;
      else if (f === "all") cnt = allDrive.filter((df) => !df.triage?.irrelevant).length;
      else if (f === "new") cnt = allDrive.filter((df) => !df.triage?.irrelevant && df.is_new).length;
      else cnt = allDrive.filter((df) => !df.triage?.irrelevant && df.file_kind === f).length;
      updatePillCount(pill, cnt);
    });

    const dfFilter = state.driveFilter;
    const q = state.driveQuery.trim().toLowerCase();
    const list = allDrive.filter((df) => {
      const irr = Boolean(df.triage?.irrelevant);
      if (dfFilter === "irrelevant") {
        if (!irr) return false;
      } else {
        if (irr) return false;
        if (dfFilter === "new" && !df.is_new) return false;
        else if (!["all", "new"].includes(dfFilter) && df.file_kind !== dfFilter) return false;
      }
      if (q) {
        const hay = `${df.name} ${df.source_label} ${df.subject_tag} ${df.file_kind}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    document.getElementById("drive-list").innerHTML = list.length
      ? list.map(driveCardHtml).join("")
      : `<div class="empty-state">No Drive files match this filter.</div>`;
  }

  function renderSubjects() {
    const subjects = state.data.subjects || [];
    document.getElementById("subject-hub-cards").innerHTML = subjects
      .map(
        (s) => `
        <button class="subj-card ${state.selectedSubject === s.name ? "active" : ""}" data-select-subj="${escapeHtml(s.name)}">
          <div class="subj-card-name">
            <span class="subj-swatch" style="background:${escapeHtml(s.theme?.tint_border || "#475569")}"></span>
            <span>${escapeHtml(s.name)}</span>
          </div>
          <div class="subj-card-counts">
            <span>${s.counts.emails} mail</span>
            <span>${s.counts.events} events</span>
            <span>${s.counts.drive} drive</span>
            <span>${s.counts.studio} pdf</span>
          </div>
        </button>`
      )
      .join("");

    const sel = state.selectedSubject;
    const emails = (state.data.emails || []).filter((e) => e.subject_tag === sel && !isHiddenOrIrrelevant(e));
    const events = (state.data.events || []).filter((e) => e.subject_tag === sel && !isHiddenOrIrrelevant(e));
    const drives = (state.data.drive_files || []).filter((d) => d.subject_tag === sel && !isHiddenOrIrrelevant(d));
    const studio = (state.data.studio_artifacts || []).filter((a) => a.subject_tag === sel && !isHiddenOrIrrelevant(a));

    document.getElementById("subject-dossier").innerHTML = `
      <div class="dossier-grid">
        <section class="panel">
          <div class="panel-header"><h2>${escapeHtml(sel)} — Emails (${emails.length})</h2></div>
          <div class="stack-list">${emails.length ? emails.slice(0, 8).map(emailCardHtml).join("") : `<div class="empty-state">No tagged emails.</div>`}</div>
        </section>
        <section class="panel">
          <div class="panel-header"><h2>${escapeHtml(sel)} — Classes &amp; Exams (${events.length})</h2></div>
          <div class="stack-list">${events.length ? events.slice(0, 8).map((ev) => `
            <div class="item-card">
              <div class="item-top"><span class="chip ${ev.event_type === "exam" ? "urgent" : "med"}">${escapeHtml(ev.event_type)}</span><span class="item-time">${escapeHtml(formatEventWhen(ev))}</span></div>
              <div class="item-title">${escapeHtml(ev.title)}</div>
              <div class="item-sender">${escapeHtml(ev.location || ev.calendar_name)}</div>
            </div>`).join("") : `<div class="empty-state">No scheduled sessions.</div>`}</div>
        </section>
        <section class="panel">
          <div class="panel-header"><h2>${escapeHtml(sel)} — Drive Files (${drives.length})</h2></div>
          <div class="stack-list">${drives.length ? drives.slice(0, 8).map(driveCardHtml).join("") : `<div class="empty-state">No Drive files tagged.</div>`}</div>
        </section>
        <section class="panel">
          <div class="panel-header"><h2>${escapeHtml(sel)} — Local Studio PDFs (${studio.length})</h2></div>
          <div class="stack-list">${studio.length ? studio.map(studioCardHtml).join("") : `<div class="empty-state">No local Studio deliverables yet.</div>`}</div>
        </section>
      </div>`;
  }

  function studioCardHtml(st) {
    const tr = st.triage || {};
    const sel = isSelected("studio", st.id);
    const localHref = IS_SNAPSHOT ? "#" : `/api/local-file/${encodeURIComponent(st.id)}`;
    return `
      <article class="item-card ${sel ? "selected" : ""}" data-item-type="studio" data-item-id="${escapeHtml(st.id)}">
        <div class="item-top">
          <input type="checkbox" class="select-check" aria-label="Select studio item" ${sel ? "checked" : ""} />
          <span class="chip med">${escapeHtml(st.kind)}</span>
          ${subjectChipHtml(st.subject_tag)}
          <span class="item-time">${escapeHtml(relativeTime(st.modified_time))}</span>
        </div>
        <div class="item-title">${escapeHtml(st.title)}</div>
        <div class="item-sender">${escapeHtml(st.summary_text)}</div>
        <div class="item-actions">
          <button class="act-btn" data-act="promote">→ Task</button>
          <button class="act-btn" data-act="irrelevant">${tr.irrelevant ? "Restore" : "Irrelevant"}</button>
          <button class="act-btn danger" data-act="delete">Delete</button>
          ${!IS_SNAPSHOT ? `<a class="act-btn" href="${localHref}" target="_blank" rel="noopener">Open Local File ↗</a>` : ""}
          ${st.drive_url ? `<a class="act-btn" href="${safeUrl(st.drive_url)}" target="_blank" rel="noopener">Open Drive PDF ↗</a>` : ""}
        </div>
      </article>`;
  }

  function renderFocusHeatmap(focusData) {
    const host = document.getElementById("focus-heatmap");
    const metaEl = document.getElementById("focus-heatmap-meta");
    const readoutEl = document.getElementById("focus-heatmap-readout");
    if (!host) return;

    let cells = Array.isArray(focusData?.heatmap) ? focusData.heatmap : [];
    if (!cells.length) {
      const today = new Date();
      const daysSinceSunday = today.getDay();
      const totalDays = 15 * 7 + daysSinceSunday + 1;
      const start = new Date(today.getFullYear(), today.getMonth(), today.getDate() - (totalDays - 1));
      cells = [];
      for (let i = 0; i < totalDays; i++) {
        const d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i);
        const iso = d.toLocaleDateString("en-CA", { timeZone: "Asia/Manila" });
        cells.push({ date: iso, minutes: 0, sessions: 0, level: 0 });
      }
    }

    const totalWeeks = Math.ceil(cells.length / 7);
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const monthLabels = [];
    let lastMonthWeek = -3;
    for (let w = 0; w < totalWeeks; w++) {
      const weekSlice = cells.slice(w * 7, w * 7 + 7);
      const firstOfMonth = weekSlice.find((c) => c.date.endsWith("-01"));
      let label = "";
      if (firstOfMonth && w - lastMonthWeek >= 3) {
        label = months[Number(firstOfMonth.date.slice(5, 7)) - 1] || "";
        lastMonthWeek = w;
      } else if (w === 0) {
        const nextHasMonthStart = cells.slice(7, 21).some((c) => c.date.endsWith("-01"));
        if (!nextHasMonthStart) {
          label = months[Number(weekSlice[0].date.slice(5, 7)) - 1] || "";
          lastMonthWeek = w;
        }
      }
      monthLabels.push(`<span class="heatmap-month-lbl">${escapeHtml(label)}</span>`);
    }

    const todayIso = new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Manila" });
    const dayNames = ["", "M", "", "W", "", "F", ""];
    const cellHtml = cells
      .map((c) => {
        const dt = new Date(`${c.date}T00:00:00+08:00`);
        const dPretty = Number.isNaN(dt.getTime())
          ? c.date
          : dt.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "Asia/Manila" });
        const sessTxt = c.sessions ? ` (${c.sessions} session${c.sessions === 1 ? "" : "s"})` : "";
        const label = `${dPretty} · ${c.minutes}m${sessTxt}`;
        const lv = Math.max(0, Math.min(4, Number(c.level) || 0));
        const isToday = c.date === todayIso ? " is-today" : "";
        return `<span class="heatmap-cell lv-${lv}${isToday}" tabindex="0" data-hm-label="${escapeHtml(label)}" title="${escapeHtml(label)}"></span>`;
      })
      .join("");

    host.innerHTML = `
      <div class="heatmap-months">${monthLabels.join("")}</div>
      <div class="heatmap-body">
        <div class="heatmap-days" aria-hidden="true">${dayNames.map((d) => `<span>${d}</span>`).join("")}</div>
        <div class="heatmap-grid" role="grid" aria-label="16-week focus activity heatmap">${cellHtml}</div>
      </div>`;

    const totalMin = focusData?.heatmap_total_minutes ?? cells.reduce((acc, c) => acc + (c.minutes || 0), 0);
    const activeDays = focusData?.heatmap_active_days ?? cells.filter((c) => (c.minutes || 0) > 0).length;
    if (metaEl) metaEl.textContent = `${totalMin}m · ${activeDays} active day${activeDays === 1 ? "" : "s"}`;
    if (readoutEl) readoutEl.textContent = "Hover a day";

    if (!host.dataset.hmBound) {
      host.dataset.hmBound = "1";
      const showLabel = (e) => {
        const cell = e.target.closest(".heatmap-cell[data-hm-label]");
        const ro = document.getElementById("focus-heatmap-readout");
        if (cell && ro) ro.textContent = cell.dataset.hmLabel;
      };
      host.addEventListener("mouseover", showLabel);
      host.addEventListener("focusin", showLabel);
      host.addEventListener("mouseleave", () => {
        const ro = document.getElementById("focus-heatmap-readout");
        if (ro) ro.textContent = "Hover a day";
      });
    }
  }

  function renderStudioAndFocus() {
    const allStudio = (state.data.studio_artifacts || []).filter((st) => !isHiddenOrIrrelevant(st));
    setNavBadge("lib-count-studio", allStudio.length);

    document.querySelectorAll("#studio-filter-pills .pill[data-stfilter]").forEach((pill) => {
      const f = pill.dataset.stfilter;
      const cnt = f === "all" ? allStudio.length : allStudio.filter((st) => st.kind === f).length;
      updatePillCount(pill, cnt);
    });

    const q = state.studioQuery.trim().toLowerCase();
    const list = allStudio.filter((st) => {
      if (state.studioFilter !== "all" && st.kind !== state.studioFilter) return false;
      if (!q) return true;
      return `${st.title} ${st.kind} ${st.subject_tag} ${st.summary_text}`.toLowerCase().includes(q);
    });
    document.getElementById("studio-list").innerHTML = list.length
      ? list.map(studioCardHtml).join("")
      : `<div class="empty-state">No local lcup-med-studio artifacts found.</div>`;

    const f = state.data.focus || { today_minutes: 0, streak_days: 0, daily_bars: [], heatmap: [], sessions: [] };
    renderFocusTargetProgress();
    const bars = f.daily_bars || [];
    const maxMin = Math.max(30, ...bars.map((b) => b.minutes));
    const barsEl = document.getElementById("focus-bars");
    if (barsEl) {
      const summary = bars.map((b) => `${b.date.slice(5)}: ${b.minutes}m`).join(", ");
      barsEl.setAttribute("role", "img");
      barsEl.setAttribute("aria-label", summary ? `7-day focus minutes: ${summary}` : "7-day focus minutes");
      barsEl.innerHTML = bars
        .map((b) => {
          const pct = Math.max(4, Math.round((b.minutes / maxMin) * 100));
          return `
          <div class="bar-col" title="${b.date}: ${b.minutes}m">
            <span class="bar-val mono">${b.minutes > 0 ? `${b.minutes}m` : ""}</span>
            <div class="bar-fill" style="height:${pct}%"></div>
            <div class="bar-label">${escapeHtml(b.date.slice(5))}</div>
          </div>`;
        })
        .join("");
    }
    renderFocusHeatmap(f);

    const peakEl = document.getElementById("focus-peak-hour");
    if (peakEl) {
      peakEl.textContent = f.peak_hour ? `${f.peak_hour.label} (${f.peak_hour.minutes}m)` : "Log sessions to detect";
    }
    const mixEl = document.getElementById("focus-subject-mix");
    if (mixEl) {
      const mix = f.subject_mix || [];
      mixEl.innerHTML = mix.length
        ? mix
            .map((m) => {
              const th = subjectTheme(m.subject_tag);
              const color = th?.tint_border || "var(--accent)";
              return `
                <div class="subject-mix-row">
                  <div class="subject-mix-head">
                    <span>${escapeHtml(m.subject_tag)}</span>
                    <span class="mono">${m.minutes}m · ${m.pct}%</span>
                  </div>
                  <div class="subject-mix-track">
                    <div class="subject-mix-fill" style="width:${Math.max(4, m.pct)}%;background:${escapeHtml(color)}"></div>
                  </div>
                </div>`;
            })
            .join("")
        : `<div class="empty-state" style="padding:8px 0">No 30-day subject data yet.</div>`;
    }

    document.getElementById("focus-history-list").innerHTML = (f.sessions || []).length
      ? f.sessions
          .slice(0, 8)
          .map(
            (s) => `
            <div class="countdown-row">
              <div>
                <div class="item-title" style="font-size:12.5px">${escapeHtml(s.subject_tag)} · ${escapeHtml(s.mode)}</div>
                <div class="item-sender">${escapeHtml(relativeTime(s.completed_at))}</div>
              </div>
              <span class="countdown-badge">${s.duration_min}m</span>
            </div>`
          )
          .join("")
      : `<div class="empty-state">Complete a Pomodoro sprint to start your focus log.</div>`;
  }

  function renderGoals() {
    const goals = state.data?.goals || [];
    const activeCount = goals.filter((g) => g.status === "active").length;
    setNavBadge("badge-goals", activeCount);

    const container = document.getElementById("goals-list");
    if (!container) return;
    if (!goals.length) {
      container.innerHTML = `<div class="empty-state">No goals yet. Click "Sync from Deadlines &amp; Emails" or add one above.</div>`;
      return;
    }

    container.innerHTML = goals
      .map((g) => {
        const total = g.total_tasks || 0;
        const done = g.completed_tasks || 0;
        const pct = total ? Math.round((done / total) * 100) : 0;
        const sourceLabel = g.source_type === "manual" ? "Manual" : `Auto: ${g.source_type}`;
        const tasksHtml = (g.tasks || [])
          .map(
            (t) => `
            <li class="goal-task-item ${t.completed ? "done" : ""}">
              <input type="checkbox" class="goal-task-toggle" data-goal-id="${g.id}" data-task-id="${t.id}" ${t.completed ? "checked" : ""} />
              <span>${escapeHtml(t.title)}</span>
              ${
                !t.completed
                  ? `<button type="button" class="goal-task-focus-btn" data-pomo-key="goaltask:${g.id}:${t.id}" title="Focus on this task in Pomodoro" aria-label="Focus"><svg width="10" height="10" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><polygon points="5 3 19 12 5 21 5 3"/></svg></button>`
                  : ""
              }
              <button type="button" class="goal-task-del" data-goal-id="${g.id}" data-task-id="${t.id}" title="Remove task" aria-label="Remove task"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button>
            </li>`
          )
          .join("");
        return `
          <article class="goal-card ${g.status === "completed" ? "is-completed" : ""}">
            <div class="goal-card-head">
              <div>
                <h3 class="goal-card-title">${escapeHtml(g.title)}</h3>
                <div class="goal-meta">
                  <span class="pill">${escapeHtml(g.subject_tag || "General")}</span>
                  <span class="pill subtle">${escapeHtml(sourceLabel)}</span>
                  ${g.target_iso ? `<span>Due ${escapeHtml(String(g.target_iso).slice(0, 10))}</span>` : ""}
                  <span>${done}/${total} tasks (${pct}%)</span>
                </div>
              </div>
              <div class="goal-card-actions">
                <button type="button" class="btn secondary sm goal-focus-btn" data-pomo-key="goal:${g.id}" title="Focus on this goal in Pomodoro"><svg width="10" height="10" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><polygon points="5 3 19 12 5 21 5 3"/></svg><span>Focus</span></button>
                <button type="button" class="btn secondary sm goal-del-btn" data-goal-id="${g.id}" title="Delete goal" aria-label="Delete goal"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button>
              </div>
            </div>
            <div class="goal-progress-bar"><div class="goal-progress-fill" style="width:${pct}%"></div></div>
            <ul class="goal-task-list">${tasksHtml}</ul>
            <form class="goal-add-task-form" data-goal-id="${g.id}">
              <input type="text" placeholder="Add itemized task…" required />
              <button type="submit" class="btn secondary sm">+</button>
            </form>
          </article>
        `;
      })
      .join("");
  }

  function renderAll() {
    if (!state.data) return;
    renderSidebar();
    populateSelects();
    renderKPIs();
    renderOverview();
    renderInbox();
    renderSchedule();
    renderDrive();
    renderSubjects();
    renderStudioAndFocus();
    renderGoals();
    renderBulkBar();
  }

  document.getElementById("btn-derive-goals")?.addEventListener("click", async () => {
    if (IS_SNAPSHOT) return toast("Syncing goals requires the local server");
    try {
      const res = await fetch("/api/goals/derive", { method: "POST" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const payload = await res.json();
      if (state.data) state.data.goals = payload.goals || [];
      renderGoals();
      populatePomoTaskSelects();
      renderPomoUI();
      const d = payload.derived || {};
      const totalDerived = (d.deadline || 0) + (d.exam || 0) + (d.email || 0);
      toast(
        totalDerived > 0
          ? `Synced ${totalDerived} active goal${totalDerived === 1 ? "" : "s"} from upcoming deadlines & recent emails`
          : "No new upcoming deadlines or recent actionable emails"
      );
    } catch (err) {
      toast(`Could not sync goals: ${err.message}`);
    }
  });

  const GOAL_PLAYBOOK_HINTS = {
    exam_70_30: "Auto-checklist (5 steps): 70% QBank (hide keys, commit, distractor autopsy) + 30% Rapid Review cover-recall. Red-mark misses only (≤10%).",
    night_before: "Auto-checklist (3 steps): Repetition Ledger + latest Batch QBank first → targeted Rapid Review callouts/tables → re-test misses to 100%.",
    lecture_trans: "Auto-checklist (3 steps): 15m Pre-Read skim (no highlighting) → 1 active cover-recall pass + margin questions → 20m weekend re-test.",
    sgd_case: "Auto-checklist (3 steps): Attempt guide questions & differentials spoiler-free before peeking → check rationales & CPG anchors.",
    none: "Creates a blank goal so you can add custom itemized tasks manually.",
  };

  function syncGoalPlaybookHint() {
    const sel = document.getElementById("goal-playbook-input");
    const hint = document.getElementById("goal-playbook-hint");
    if (!sel || !hint) return;
    hint.textContent = GOAL_PLAYBOOK_HINTS[sel.value] || GOAL_PLAYBOOK_HINTS.none;
  }

  document.getElementById("goal-playbook-input")?.addEventListener("change", syncGoalPlaybookHint);

  document.getElementById("goal-create-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (IS_SNAPSHOT) return toast("Saving goals requires the local server");
    const titleEl = document.getElementById("goal-title-input");
    const subjEl = document.getElementById("goal-subject-input");
    const targetEl = document.getElementById("goal-target-input");
    const playbookEl = document.getElementById("goal-playbook-input");
    const title = titleEl?.value.trim();
    if (!title) return;
    try {
      const res = await fetch("/api/goals", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          subject_tag: subjEl?.value.trim() || "General",
          target_iso: targetEl?.value || "",
          playbook: playbookEl?.value || "none",
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const created = await res.json();
      if (state.data) {
        state.data.goals = [created, ...(state.data.goals || [])];
      }
      if (titleEl) titleEl.value = "";
      playSound("confirm");
      renderGoals();
      populatePomoTaskSelects();
      renderPomoUI();
      toast(created.total_tasks ? `Goal saved with ${created.total_tasks} playbook steps` : "Goal saved");
    } catch (err) {
      toast(`Failed to save goal: ${err.message}`);
    }
  });

  document.getElementById("goals-list")?.addEventListener("change", async (e) => {
    const toggle = e.target.closest(".goal-task-toggle");
    if (!toggle) return;
    if (IS_SNAPSHOT) {
      toggle.checked = !toggle.checked;
      return toast("Updating goal tasks requires the local server");
    }
    const goalId = toggle.dataset.goalId;
    const taskId = toggle.dataset.taskId;
    const res = await fetch(`/api/goals/${goalId}/tasks/${taskId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ completed: toggle.checked }),
    });
    if (res.ok && state.data?.goals) {
      const g = state.data.goals.find((x) => String(x.id) === String(goalId));
      const t = g?.tasks?.find((x) => String(x.id) === String(taskId));
      if (t) t.completed = toggle.checked;
      if (g) g.completed_tasks = (g.tasks || []).filter((x) => x.completed).length;
      if (toggle.checked) playSound("complete");
      renderGoals();
      populatePomoTaskSelects();
      renderPomoUI();
    } else {
      toggle.checked = !toggle.checked;
      toast("Failed to update goal task");
    }
  });

  document.getElementById("goals-list")?.addEventListener("click", async (e) => {
    const focusBtn = e.target.closest(".goal-focus-btn, .goal-task-focus-btn");
    if (focusBtn) {
      const key = focusBtn.dataset.pomoKey || "";
      if (key) {
        selectPomoTask(key, { autoStart: true });
        document.getElementById("goals-pomo-panel")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
      return;
    }
    const delTask = e.target.closest(".goal-task-del");
    if (delTask) {
      if (IS_SNAPSHOT) return toast("Deleting goal tasks requires the local server");
      const { goalId, taskId } = delTask.dataset;
      const res = await fetch(`/api/goals/${goalId}/tasks/${taskId}`, { method: "DELETE" });
      if (res.ok && state.data?.goals) {
        const g = state.data.goals.find((x) => String(x.id) === String(goalId));
        if (g) {
          g.tasks = (g.tasks || []).filter((x) => String(x.id) !== String(taskId));
          g.total_tasks = g.tasks.length;
          g.completed_tasks = g.tasks.filter((x) => x.completed).length;
        }
        renderGoals();
        populatePomoTaskSelects();
        renderPomoUI();
      }
      return;
    }
    const delGoal = e.target.closest(".goal-del-btn");
    if (delGoal) {
      if (IS_SNAPSHOT) return toast("Deleting goals requires the local server");
      const { goalId } = delGoal.dataset;
      const res = await fetch(`/api/goals/${goalId}`, { method: "DELETE" });
      if (res.ok && state.data?.goals) {
        state.data.goals = state.data.goals.filter((x) => String(x.id) !== String(goalId));
        renderGoals();
        populatePomoTaskSelects();
        renderPomoUI();
        toast("Goal deleted");
      }
    }
  });

  document.getElementById("goals-list")?.addEventListener("submit", async (e) => {
    const form = e.target.closest(".goal-add-task-form");
    if (!form) return;
    e.preventDefault();
    if (IS_SNAPSHOT) return toast("Adding goal tasks requires the local server");
    const goalId = form.dataset.goalId;
    const input = form.querySelector("input");
    const title = input?.value.trim();
    if (!title) return;
    const res = await fetch(`/api/goals/${goalId}/tasks`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    });
    if (res.ok && state.data?.goals) {
      const created = await res.json();
      const g = state.data.goals.find((x) => String(x.id) === String(goalId));
      if (g) {
        g.tasks = [...(g.tasks || []), created];
        g.total_tasks = g.tasks.length;
      }
      if (input) input.value = "";
      playSound("confirm");
      renderGoals();
      populatePomoTaskSelects();
      renderPomoUI();
    } else {
      toast("Failed to add task");
    }
  });

  function switchLibraryTab(tab) {
    const next = tab === "studio" ? "studio" : "drive";
    state.libraryTab = next;
    clearSelection();
    document.querySelectorAll(".library-tab[data-lib-tab]").forEach((b) => {
      const active = b.dataset.libTab === next;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", String(active));
    });
    document.getElementById("lib-pane-drive")?.classList.toggle("active", next === "drive");
    document.getElementById("lib-pane-studio")?.classList.toggle("active", next === "studio");
    if (state.view === "library") syncLocationHash(false);
  }

  function syncSidebarSubjectHighlight() {
    document.querySelectorAll("#sidebar-subjects .subj-chip-mini").forEach((b) => {
      b.classList.toggle("active", state.view === "subjects" && b.dataset.subjJump === state.selectedSubject);
    });
  }

  function syncLocationHash(push = false) {
    let hash = `#${state.view}`;
    if (state.view === "library") hash = `#library/${state.libraryTab || "drive"}`;
    else if (state.view === "subjects" && state.selectedSubject) {
      hash = `#subjects/${encodeURIComponent(state.selectedSubject)}`;
    }
    try {
      localStorage.setItem(
        VIEW_STORAGE_KEY,
        JSON.stringify({
          view: state.view,
          libraryTab: state.libraryTab,
          selectedSubject: state.selectedSubject,
        })
      );
    } catch {}
    if (window.location.hash !== hash) {
      try {
        if (push) history.pushState(null, "", hash);
        else history.replaceState(null, "", hash);
      } catch {
        window.location.hash = hash;
      }
    }
  }

  function restoreViewFromHashOrStorage() {
    const valid = new Set(["overview", "inbox", "schedule", "library", "focus", "subjects", "drive", "studio", "goals"]);
    const rawHash = (window.location.hash || "").replace(/^#/, "").trim();
    if (rawHash) {
      const [head, tail] = rawHash.split("/");
      if (head === "library") {
        if (tail === "studio" || tail === "drive") switchLibraryTab(tail);
        switchView("library", { skipHash: true, scrollTop: false });
        return;
      }
      if (head === "subjects") {
        if (tail) state.selectedSubject = decodeURIComponent(tail);
        switchView("subjects", { skipHash: true, scrollTop: false });
        renderSubjects();
        return;
      }
      if (valid.has(head)) {
        switchView(head, { skipHash: true, scrollTop: false });
        return;
      }
    }
    try {
      const saved = JSON.parse(localStorage.getItem(VIEW_STORAGE_KEY) || "null");
      if (saved && valid.has(saved.view)) {
        if (saved.libraryTab) switchLibraryTab(saved.libraryTab);
        if (saved.selectedSubject) state.selectedSubject = saved.selectedSubject;
        switchView(saved.view, { skipHash: true, scrollTop: false });
      }
    } catch {}
  }

  function switchView(viewName, opts = {}) {
    if (viewName === "drive") {
      switchLibraryTab("drive");
      viewName = "library";
    } else if (viewName === "studio") {
      switchLibraryTab("studio");
      viewName = "library";
    } else if (viewName === "goals") {
      viewName = "focus";
    }
    state.view = viewName;
    clearSelection();
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === viewName));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${viewName}`));
    syncSidebarSubjectHighlight();
    setSidebarOpen(false);
    renderPomoUI();
    if (viewName === "overview" && state.pomo.phase === "idle") {
      requestAnimationFrame(() => syncWheelsToMinutes(state.pomo.minutes, false));
    }
    if (opts.scrollTop !== false && window.scrollY > 80) {
      const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
      window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    }
    if (!opts.skipHash) syncLocationHash(true);
  }

  async function runBulkAction(action, explicitItems = null) {
    const items = explicitItems || Array.from(state.selected.values());
    if (!items.length) return;

    if (action === "promote") {
      const promotable = items.filter((it) => ["email", "drive", "studio"].includes(it.item_type));
      if (!promotable.length) return toast("Select emails, Drive files, or Studio items to add as tasks");
      for (const it of promotable) {
        await promoteToTask(it.item_type, it.item_id, true);
      }
      clearSelection();
      if (IS_SNAPSHOT) renderAll();
      else await loadData();
      toast(`Added ${promotable.length} item${promotable.length === 1 ? "" : "s"} to Today tasks`);
      return;
    }

    if (IS_SNAPSHOT) {
      const listMap = { email: "emails", drive: "drive_files", event: "events", studio: "studio_artifacts" };
      for (const it of items) {
        if (it.item_type === "task") {
          const tid = Number(it.item_id);
          if (action === "delete") state.data.tasks = state.data.tasks.filter((t) => t.id !== tid);
          else if (action === "done") {
            const t = state.data.tasks.find((x) => x.id === tid);
            if (t) t.completed = 1;
          }
          saveSnapshotOverrides((ov) => { ov.tasks = state.data.tasks; });
          continue;
        }
        const listName = listMap[it.item_type];
        if (!listName) continue;
        const target = (state.data[listName] || []).find((x) => x.id === it.item_id);
        if (!target) continue;
        target.triage = target.triage || {};
        if (action === "irrelevant") { target.triage.irrelevant = true; target.triage.done = false; }
        else if (action === "restore") { target.triage.irrelevant = false; target.triage.done = false; target.triage.hidden = false; }
        else if (action === "done") target.triage.done = true;
        else if (action === "pin") target.triage.pinned = true;
        else if (action === "delete") target.triage.hidden = true;
        saveSnapshotOverrides((ov) => {
          ov.triage = ov.triage || {};
          ov.triage[`${it.item_type}:${it.item_id}`] = target.triage;
        });
        if (action === "delete") {
          state.data[listName] = state.data[listName].filter((x) => x.id !== it.item_id);
        }
      }
      clearSelection();
      renderAll();
    } else {
      await apiFetch("/api/bulk", { method: "POST", body: JSON.stringify({ action, items }) });
      clearSelection();
      await loadData();
    }
    const verb =
      action === "delete" ? "Deleted" :
      action === "irrelevant" ? "Marked irrelevant" :
      action === "restore" ? "Restored" :
      action === "done" ? "Marked done" : "Pinned";
    playSound(action === "delete" || action === "irrelevant" ? "delete" : "triage");
    toast(`${verb} (${items.length} item${items.length === 1 ? "" : "s"})`);
  }

  async function sendTriage(itemType, itemId, patch) {
    const listMap = { email: "emails", drive: "drive_files", event: "events", studio: "studio_artifacts" };
    const target = (state.data[listMap[itemType]] || []).find((x) => x.id === itemId);
    const prevTriage = target?.triage ? { ...target.triage } : {};
    if (target) {
      target.triage = { ...prevTriage, ...patch };
      if (patch.clear_snooze) target.triage.snoozed_until = "";
    }
    recomputeLocalCounts();
    renderAll();

    if (IS_SNAPSHOT) {
      saveSnapshotOverrides((ov) => {
        ov.triage = ov.triage || {};
        ov.triage[`${itemType}:${itemId}`] = target?.triage || patch;
      });
      return { ok: true, prevTriage };
    }
    try {
      await apiFetch(`/api/triage/${encodeURIComponent(itemType)}/${encodeURIComponent(itemId)}`, {
        method: "POST",
        body: JSON.stringify(patch),
      });
      return { ok: true, prevTriage };
    } catch (err) {
      if (target) target.triage = prevTriage;
      recomputeLocalCounts();
      renderAll();
      toast(`Could not save triage: ${err.message}`);
      return { ok: false, prevTriage };
    }
  }

  function taskPayloadFromItem(itemType, itemId) {
    const listMap = { email: "emails", drive: "drive_files", studio: "studio_artifacts" };
    const item = (state.data[listMap[itemType]] || []).find((x) => x.id === itemId);
    if (!item) return null;
    if (itemType === "email") {
      return {
        title: item.subject,
        subject_tag: item.subject_tag || "General",
        source_type: itemType,
        source_id: itemId,
        source_url: item.gmail_url,
        priority: item.priority === "high" ? "high" : "medium",
      };
    }
    if (itemType === "drive") {
      return {
        title: `Review: ${item.name}`,
        subject_tag: item.subject_tag || "General",
        source_type: itemType,
        source_id: itemId,
        source_url: item.web_url,
        priority: "medium",
      };
    }
    if (itemType === "studio") {
      return {
        title: `Study: ${item.title}`,
        subject_tag: item.subject_tag || "General",
        source_type: itemType,
        source_id: itemId,
        source_url: item.drive_url || (IS_SNAPSHOT ? "" : `/api/local-file/${encodeURIComponent(itemId)}`),
        priority: "medium",
      };
    }
    return null;
  }

  async function promoteToTask(itemType, itemId, skipReload = false) {
    const payload = taskPayloadFromItem(itemType, itemId);
    if (!payload) return;
    await createTask(payload, skipReload);
    if (!skipReload) {
      playSound("confirm");
      toast("Added to Today checklist");
    }
  }

  async function createTask(payload, skipReload = false) {
    if (IS_SNAPSHOT) {
      const nextId = Date.now() + Math.floor(Math.random() * 1000);
      const row = { id: nextId, completed: 0, ...payload };
      state.data.tasks.unshift(row);
      saveSnapshotOverrides((ov) => {
        ov.tasks = state.data.tasks;
      });
      if (!skipReload) renderAll();
      return;
    }
    await apiFetch("/api/tasks", { method: "POST", body: JSON.stringify(payload) });
    if (!skipReload) await loadData();
  }

  // Pomodoro & Focus Wheel Controller
  const FOCUS_PRESETS = [15, 25, 50, 90];
  const BREAK_PRESETS = [5, 10, 15, 20];

  function sanitizeWheelMinutes(val, fallback = 25) {
    const n = Number(val);
    if (!Number.isFinite(n)) return fallback;
    const clamped = Math.max(5, Math.min(240, n));
    return Math.max(5, Math.min(240, Math.round(clamped / 5) * 5));
  }

  function sanitizeDurationMinutes(val, isBreak = false, fallback = 25) {
    const n = Math.round(Number(val));
    if (!Number.isFinite(n)) return fallback;
    const max = isBreak ? 60 : 240;
    return Math.max(1, Math.min(max, n));
  }

  function setActivePomoMinutes(mins, opts = {}) {
    if (state.pomo.phase !== "idle") return;
    const isBreak = state.pomo.mode === "break";
    const clamped = sanitizeDurationMinutes(mins, isBreak, isBreak ? 5 : 25);
    if (isBreak) state.pomo.breakMinutes = clamped;
    else state.pomo.focusMinutes = clamped;
    state.pomo.minutes = clamped;
    state.pomo.sessionTotalSeconds = clamped * 60;
    state.pomo.secondsLeft = clamped * 60;
    savePomoPrefs();
    if (opts.sound !== false) playSound("wheel-min");
    renderPomoUI();
    requestAnimationFrame(() => syncWheelsToMinutes(clamped, false));
  }

  function loadPomoPrefs() {
    try {
      const raw = JSON.parse(localStorage.getItem(FOCUS_PREFS_KEY) || "{}");
      state.pomo.focusMinutes = sanitizeDurationMinutes(raw.focusMin, false, 25);
      state.pomo.breakMinutes = sanitizeDurationMinutes(raw.breakMin, true, 5);
      state.pomo.mode = raw.mode === "break" ? "break" : "focus";
      if (typeof raw.subject === "string" && raw.subject.trim()) {
        state.pomo.subject = raw.subject.trim();
      }
      if (typeof raw.taskKey === "string") {
        state.pomo.taskKey = raw.taskKey.trim();
      }
      if (typeof raw.taskLabel === "string") {
        state.pomo.taskLabel = raw.taskLabel.trim();
      }
      state.pomo.autoCycle = Boolean(raw.autoCycle);
      state.pomo.flowMode = Boolean(raw.flowMode);
      state.pomo.longBreakMinutes = sanitizeDurationMinutes(raw.longBreakMin, true, 15);
      state.pomo.sprintsCompleted = Math.max(0, Number(raw.sprintsCompleted) || 0);
    } catch {
      // Keep defaults
    }
    state.pomo.minutes = state.pomo.mode === "break" ? state.pomo.breakMinutes : state.pomo.focusMinutes;
    state.pomo.sessionTotalSeconds = state.pomo.minutes * 60;
    state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
  }

  function savePomoPrefs() {
    try {
      localStorage.setItem(
        FOCUS_PREFS_KEY,
        JSON.stringify({
          focusMin: state.pomo.focusMinutes,
          breakMin: state.pomo.breakMinutes,
          mode: state.pomo.mode,
          subject: state.pomo.subject,
          taskKey: state.pomo.taskKey,
          taskLabel: state.pomo.taskLabel,
          autoCycle: state.pomo.autoCycle,
          flowMode: state.pomo.flowMode,
          longBreakMin: state.pomo.longBreakMinutes,
          sprintsCompleted: state.pomo.sprintsCompleted,
        })
      );
    } catch {
      // Ignore storage errors
    }
  }

  function formatPomoTime(totalSec) {
    const s = Math.max(0, Math.floor(totalSec));
    if (s >= 3600) {
      const h = Math.floor(s / 3600);
      const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
      const sec = String(s % 60).padStart(2, "0");
      return `${h}:${m}:${sec}`;
    }
    const m = String(Math.floor(s / 60)).padStart(2, "0");
    const sec = String(s % 60).padStart(2, "0");
    return `${m}:${sec}`;
  }

  function formatDurationLabel(mins) {
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    if (h === 0) return `${m} min`;
    if (m === 0) return `${h}h 00m`;
    return `${h}h ${String(m).padStart(2, "0")}m`;
  }

  function inferFocusModeTag(mins) {
    if (mins <= 15) return "sprint";
    if (mins <= 35) return "pomodoro";
    if (mins <= 90) return "deep";
    return "marathon";
  }

  function focusTierLabel(mins) {
    if (state.pomo.mode === "break") {
      return mins <= 10 ? "Short Break" : "Long Break";
    }
    if (mins <= 15) return "Quick Sprint";
    if (mins <= 35) return "Pomodoro";
    if (mins <= 60) return "Deep Block";
    if (mins <= 105) return "Extended Focus";
    return "Exam Marathon";
  }

  function updateWheelVisualState(hIdx, mIdx) {
    const hCol = document.getElementById("pomo-wheel-hours");
    const mCol = document.getElementById("pomo-wheel-mins");
    if (!hCol || !mCol) return;
    const h = WHEEL_HOURS[hIdx] ?? 0;
    hCol.querySelectorAll(".pomo-wheel-item").forEach((el, i) => {
      el.classList.toggle("active", i === hIdx);
    });
    mCol.querySelectorAll(".pomo-wheel-item").forEach((el, i) => {
      const mVal = WHEEL_MINS[i];
      const invalid = (h === 0 && mVal === 0) || (h === 4 && mVal > 0);
      el.classList.toggle("active", i === mIdx);
      el.classList.toggle("disabled", invalid);
    });
  }

  function syncWheelsToMinutes(totalMin, smooth = false) {
    const hCol = document.getElementById("pomo-wheel-hours");
    const mCol = document.getElementById("pomo-wheel-mins");
    if (!hCol || !mCol) return;
    const clamped = sanitizeWheelMinutes(totalMin, 25);
    const h = Math.floor(clamped / 60);
    const m = clamped % 60;
    const hIdx = Math.max(0, WHEEL_HOURS.indexOf(h));
    const mIdx = Math.max(0, WHEEL_MINS.indexOf(m));

    state.pomo.suppressWheelSync = true;
    hCol.scrollTo({ top: hIdx * WHEEL_ITEM_H, behavior: smooth ? "smooth" : "auto" });
    mCol.scrollTo({ top: mIdx * WHEEL_ITEM_H, behavior: smooth ? "smooth" : "auto" });
    state.pomo.lastHourIdx = hIdx;
    state.pomo.lastMinIdx = mIdx;
    updateWheelVisualState(hIdx, mIdx);
    setTimeout(() => {
      state.pomo.suppressWheelSync = false;
    }, smooth ? 260 : 60);
  }

  function initPomoWheels() {
    const hCol = document.getElementById("pomo-wheel-hours");
    const mCol = document.getElementById("pomo-wheel-mins");
    if (!hCol || !mCol) return;

    function buildDrum(col, vals, fmt) {
      col.innerHTML = "";
      const topPad = document.createElement("div");
      topPad.className = "pomo-wheel-pad";
      const botPad = document.createElement("div");
      botPad.className = "pomo-wheel-pad";
      col.appendChild(topPad);
      vals.forEach((v, idx) => {
        const item = document.createElement("div");
        item.className = "pomo-wheel-item";
        item.textContent = fmt(v);
        item.dataset.idx = String(idx);
        item.addEventListener("click", () => {
          if (col._dragMoved) return;
          col.scrollTo({ top: idx * WHEEL_ITEM_H, behavior: "smooth" });
        });
        col.appendChild(item);
      });
      col.appendChild(botPad);
    }

    buildDrum(hCol, WHEEL_HOURS, (v) => `${v}h`);
    buildDrum(mCol, WHEEL_MINS, (v) => `${String(v).padStart(2, "0")}m`);

    let settleTimer = null;

    function readDrumIdx(col, maxLen) {
      return Math.max(0, Math.min(maxLen - 1, Math.round(col.scrollTop / WHEEL_ITEM_H)));
    }

    function onDrumScroll() {
      const hIdx = readDrumIdx(hCol, WHEEL_HOURS.length);
      const mIdx = readDrumIdx(mCol, WHEEL_MINS.length);
      updateWheelVisualState(hIdx, mIdx);
      if (state.pomo.suppressWheelSync || state.pomo.phase !== "idle") {
        state.pomo.lastHourIdx = hIdx;
        state.pomo.lastMinIdx = mIdx;
        return;
      }

      const rawH = WHEEL_HOURS[hIdx];
      const rawM = WHEEL_MINS[mIdx];
      let effectiveMin = rawH * 60 + rawM;
      if (rawH === 0 && rawM === 0) effectiveMin = 5;
      else if (rawH === 4 && rawM > 0) effectiveMin = 240;

      const hourChanged = hIdx !== state.pomo.lastHourIdx;
      const minChanged = mIdx !== state.pomo.lastMinIdx;
      state.pomo.lastHourIdx = hIdx;
      state.pomo.lastMinIdx = mIdx;
      const progress = Math.max(0, Math.min(1, (effectiveMin - 5) / 235));
      if (hourChanged) playSound("wheel-hour", { progress });
      else if (minChanged) playSound("wheel-min", { progress });

      state.pomo.minutes = effectiveMin;
      if (state.pomo.mode === "break") state.pomo.breakMinutes = effectiveMin;
      else state.pomo.focusMinutes = effectiveMin;
      state.pomo.sessionTotalSeconds = effectiveMin * 60;
      state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
      savePomoPrefs();
      renderPomoUI();

      if (settleTimer) clearTimeout(settleTimer);
      settleTimer = setTimeout(() => {
        const hNow = WHEEL_HOURS[readDrumIdx(hCol, WHEEL_HOURS.length)];
        const mNow = WHEEL_MINS[readDrumIdx(mCol, WHEEL_MINS.length)];
        if (hNow === 0 && mNow === 0) {
          playSound("bump");
          mCol.scrollTo({ top: 1 * WHEEL_ITEM_H, behavior: "smooth" });
        } else if (hNow === 4 && mNow > 0) {
          playSound("bump");
          mCol.scrollTo({ top: 0, behavior: "smooth" });
        }
      }, 150);
    }

    function attachDrumInput(col, vals) {
      col.addEventListener("scroll", onDrumScroll, { passive: true });

      let wheelAccum = 0;
      let wheelReset = null;
      col.addEventListener(
        "wheel",
        (e) => {
          e.preventDefault();
          const curIdx = readDrumIdx(col, vals.length);
          let step = 0;
          if (Math.abs(e.deltaY) >= 40) {
            step = e.deltaY > 0 ? 1 : -1;
            wheelAccum = 0;
          } else {
            wheelAccum += e.deltaY;
            if (Math.abs(wheelAccum) >= 24) {
              step = wheelAccum > 0 ? 1 : -1;
              wheelAccum = 0;
            }
          }
          if (wheelReset) clearTimeout(wheelReset);
          wheelReset = setTimeout(() => {
            wheelAccum = 0;
          }, 160);
          if (step !== 0) {
            const nextIdx = Math.max(0, Math.min(vals.length - 1, curIdx + step));
            col.scrollTo({ top: nextIdx * WHEEL_ITEM_H, behavior: "smooth" });
          }
        },
        { passive: false }
      );

      let dragging = false;
      let captured = false;
      let startY = 0;
      let startTop = 0;
      col._dragMoved = false;
      col.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        dragging = true;
        captured = false;
        col._dragMoved = false;
        startY = e.clientY;
        startTop = col.scrollTop;
      });
      col.addEventListener("pointermove", (e) => {
        if (!dragging) return;
        const dy = e.clientY - startY;
        if (!col._dragMoved && Math.abs(dy) > 4) {
          col._dragMoved = true;
          if (!captured) {
            try {
              col.setPointerCapture(e.pointerId);
              captured = true;
            } catch {
              // Ignore if capture unsupported
            }
          }
        }
        if (col._dragMoved) col.scrollTop = startTop - dy;
      });
      const stopDrag = (e) => {
        if (!dragging) return;
        dragging = false;
        if (captured) {
          try {
            col.releasePointerCapture(e.pointerId);
          } catch {
            // Ignore
          }
          captured = false;
        }
        setTimeout(() => {
          col._dragMoved = false;
        }, 0);
      };
      col.addEventListener("pointerup", stopDrag);
      col.addEventListener("pointercancel", stopDrag);

      col.addEventListener("keydown", (e) => {
        const curIdx = readDrumIdx(col, vals.length);
        let nextIdx = null;
        if (e.key === "ArrowDown") nextIdx = Math.min(vals.length - 1, curIdx + 1);
        else if (e.key === "ArrowUp") nextIdx = Math.max(0, curIdx - 1);
        else if (e.key === "Home") nextIdx = 0;
        else if (e.key === "End") nextIdx = vals.length - 1;
        if (nextIdx !== null) {
          e.preventDefault();
          col.scrollTo({ top: nextIdx * WHEEL_ITEM_H, behavior: "smooth" });
        }
      });
    }

    attachDrumInput(hCol, WHEEL_HOURS);
    attachDrumInput(mCol, WHEEL_MINS);
  }

  // Web Audio Ambient Soundscapes (Brown Noise, Rain, Binaural Hum + concurrent Mechanical Clock)
  const VALID_CLOCK_STYLES = ["mantel", "grandfather", "quartz"];
  const CLOCK_CHIME_STEPS = [15, 30, 5, 0];

  const ambientEngine = {
    nodes: [],
    masterGain: null,
    clockNodes: [],
    clockGain: null,
    chimeTimer: null,
    lastChimeBucket: -1,
  };

  function loadAmbientPrefs() {
    try {
      const raw = JSON.parse(localStorage.getItem(AMBIENT_PREFS_KEY) || "{}");
      if (Number.isFinite(Number(raw.volume))) state.ambient.volume = Math.max(0, Math.min(1, Number(raw.volume)));
      if (VALID_CLOCK_STYLES.includes(raw.clockStyle)) state.ambient.clockStyle = raw.clockStyle;
      if (CLOCK_CHIME_STEPS.includes(Number(raw.chimeMin))) state.ambient.chimeMin = Number(raw.chimeMin);
    } catch {}
    state.ambient.mode = "off";
    state.ambient.clock = false;
    updateAmbientUI();
  }

  function ambientTargetGain() {
    return Math.max(0.001, state.ambient.volume * 0.55);
  }

  function clockTargetGain() {
    const styleScale = state.ambient.clockStyle === "grandfather" ? 1.15 : state.ambient.clockStyle === "quartz" ? 0.85 : 0.95;
    return Math.max(0.001, state.ambient.volume * styleScale);
  }

  function saveAmbientPrefs() {
    try {
      localStorage.setItem(AMBIENT_PREFS_KEY, JSON.stringify(state.ambient));
    } catch {}
  }

  function updateAmbientUI() {
    document.querySelectorAll(".pomo-ambient-btn[data-ambient]").forEach((b) => {
      b.classList.toggle("active", b.dataset.ambient === state.ambient.mode);
    });
    const clockOn = !!state.ambient.clock;
    const clockBtn = document.getElementById("pomo-clock-btn");
    if (clockBtn) {
      clockBtn.classList.toggle("active", clockOn);
      clockBtn.setAttribute("aria-pressed", clockOn ? "true" : "false");
    }
    const styleSel = document.getElementById("clock-style-select");
    if (styleSel) {
      styleSel.value = state.ambient.clockStyle || "mantel";
      styleSel.classList.toggle("hidden", !clockOn);
    }
    const chimeBtn = document.getElementById("pomo-chime-btn");
    if (chimeBtn) {
      const m = Number(state.ambient.chimeMin) || 0;
      chimeBtn.textContent = m > 0 ? `Chime: ${m}m` : "Chime: Off";
      chimeBtn.classList.toggle("active", clockOn && m > 0);
      chimeBtn.classList.toggle("hidden", !clockOn);
    }
    const slider = document.getElementById("ambient-volume");
    if (slider) {
      slider.value = String(Math.round(state.ambient.volume * 100));
      slider.classList.toggle("hidden", state.ambient.mode === "off" && !clockOn);
    }
  }

  function stopAmbient(fadeSec = 0.2) {
    const nodes = ambientEngine.nodes;
    const mg = ambientEngine.masterGain;
    ambientEngine.nodes = [];
    ambientEngine.masterGain = null;
    if (!nodes.length) return;
    try {
      const ctx = soundEngine.ctx;
      if (ctx && mg) {
        mg.gain.setTargetAtTime(0.0001, ctx.currentTime, Math.max(0.02, fadeSec / 3));
      }
      setTimeout(() => {
        for (const n of nodes) {
          try { n.stop?.(); } catch {}
          try { n.disconnect?.(); } catch {}
        }
      }, Math.round(fadeSec * 1000) + 40);
    } catch {}
  }

  function stopClockChimeLoop() {
    if (ambientEngine.chimeTimer) {
      clearInterval(ambientEngine.chimeTimer);
      ambientEngine.chimeTimer = null;
    }
  }

  function playClockIntervalChime(style = state.ambient.clockStyle || "mantel") {
    try {
      const ctx = ensureAudioCtx();
      if (!ctx) return;
      const run = () => {
        const now = ctx.currentTime + 0.01;
        const baseVol = Math.max(0.025, state.ambient.volume * 0.42);
        const dest = soundEngine.limiter || ctx.destination;

        const playBellNote = (freq, start, dur, vol, partialRatio, partialAmt, lpFreq) => {
          const lp = ctx.createBiquadFilter();
          lp.type = "lowpass";
          lp.frequency.setValueAtTime(lpFreq, start);
          lp.connect(dest);

          const osc1 = ctx.createOscillator();
          const g1 = ctx.createGain();
          osc1.type = "sine";
          osc1.frequency.setValueAtTime(freq, start);
          g1.gain.setValueAtTime(0.0001, start);
          g1.gain.linearRampToValueAtTime(vol, start + 0.012);
          g1.gain.exponentialRampToValueAtTime(0.0001, start + dur);
          osc1.connect(g1);
          g1.connect(lp);
          osc1.start(start);
          osc1.stop(start + dur + 0.04);

          if (partialAmt > 0) {
            const osc2 = ctx.createOscillator();
            const g2 = ctx.createGain();
            osc2.type = "sine";
            osc2.frequency.setValueAtTime(freq * partialRatio, start);
            g2.gain.setValueAtTime(0.0001, start);
            g2.gain.linearRampToValueAtTime(vol * partialAmt, start + 0.008);
            g2.gain.exponentialRampToValueAtTime(0.0001, start + dur * 0.48);
            osc2.connect(g2);
            g2.connect(lp);
            osc2.start(start);
            osc2.stop(start + dur * 0.52);
          }
        };

        if (style === "grandfather") {
          // Deep longcase tubular gong: stately G3 -> C3
          playBellNote(196.0, now, 1.8, baseVol * 0.95, 2.756, 0.22, 1300);
          playBellNote(130.81, now + 0.56, 2.5, baseVol * 1.05, 2.0, 0.25, 1100);
        } else if (style === "quartz") {
          // Crisp, minimal studio double-pip: A5 -> D6
          playBellNote(880.0, now, 0.11, baseVol * 0.55, 2.0, 0.08, 3600);
          playBellNote(1174.66, now + 0.13, 0.16, baseVol * 0.62, 2.0, 0.08, 3800);
        } else {
          // Warm brass mantel chime: Westminster-style E5 -> C5
          playBellNote(659.25, now, 1.15, baseVol * 0.72, 2.0, 0.18, 2800);
          playBellNote(523.25, now + 0.38, 1.55, baseVol * 0.80, 2.0, 0.16, 2600);
        }
      };

      if (ctx.state !== "running") {
        ctx.resume().then(run).catch(() => {});
      } else {
        run();
      }
    } catch (err) {
      console.warn("Clock chime audio error:", err);
    }
  }

  function startClockChimeLoop() {
    stopClockChimeLoop();
    if (!state.ambient.clock || !state.ambient.chimeMin) return;
    ambientEngine.lastChimeBucket = Math.floor(Date.now() / 60000);
    ambientEngine.chimeTimer = setInterval(() => {
      if (!state.ambient.clock || !state.ambient.chimeMin) return;
      const now = new Date();
      const minuteBucket = Math.floor(now.getTime() / 60000);
      const mins = now.getMinutes();
      const secs = now.getSeconds();
      if (secs <= 3 && mins % state.ambient.chimeMin === 0 && minuteBucket !== ambientEngine.lastChimeBucket) {
        ambientEngine.lastChimeBucket = minuteBucket;
        playClockIntervalChime(state.ambient.clockStyle);
      }
    }, 1000);
  }

  function stopClockAmbient(fadeSec = 0.15) {
    stopClockChimeLoop();
    const nodes = ambientEngine.clockNodes;
    const cg = ambientEngine.clockGain;
    ambientEngine.clockNodes = [];
    ambientEngine.clockGain = null;
    if (!nodes.length) return;
    try {
      const ctx = soundEngine.ctx;
      if (ctx && cg) {
        cg.gain.setTargetAtTime(0.0001, ctx.currentTime, Math.max(0.02, fadeSec / 3));
      }
      setTimeout(() => {
        for (const n of nodes) {
          try { n.stop?.(); } catch {}
          try { n.disconnect?.(); } catch {}
        }
      }, Math.round(fadeSec * 1000) + 40);
    } catch {}
  }

  function _buildClockBuffer(ctx, style = "mantel") {
    const sr = ctx.sampleRate;
    const len = Math.round(sr * 8); // 8.000s loop (4 organic tick-tock pairs at sample-accurate 60 BPM)
    const buf = ctx.createBuffer(1, len, sr);
    const data = buf.getChannelData(0);

    // 2-pole constant-skirt bandpass resonator for realistic dry wood/brass/plastic clock transients
    const makeBandpass = (fc, q) => {
      const w0 = (2 * Math.PI * fc) / sr;
      const alpha = Math.sin(w0) / (2 * q);
      const b0 = alpha;
      const b2 = -alpha;
      const a0 = 1 + alpha;
      const a1 = -2 * Math.cos(w0);
      const a2 = 1 - alpha;
      let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
      return (x) => {
        const y = (b0 * x + b2 * x2 - a1 * y1 - a2 * y2) / a0;
        x2 = x1; x1 = x;
        y2 = y1; y1 = y;
        return y;
      };
    };

    const writeBeat = (startSec, isTick) => {
      const startIdx = Math.floor(startSec * sr);
      const durSamples = Math.min(Math.floor(0.075 * sr), len - startIdx);
      const jitter = 1 + (Math.random() * 0.05 - 0.025);
      const dir = isTick ? 1 : -1;

      if (style === "grandfather") {
        // Deep hollow mahogany cabinet pendulum knock + heavy brass anchor
        const ampVar = (isTick ? 1.0 : 0.88) * (1 + (Math.random() * 0.05 - 0.025));
        const bpSnap = makeBandpass((isTick ? 1720 : 1360) * jitter, 2.0);
        const bpWood = makeBandpass((isTick ? 620 : 490) * jitter, 2.1);
        const bpBody = makeBandpass((isTick ? 235 : 195) * jitter, 1.5);
        const bpLock = makeBandpass((isTick ? 2150 : 1750) * jitter, 2.2);
        const lockOffset = Math.floor((isTick ? 0.023 : 0.026) * sr);

        for (let i = 0; i < durSamples; i++) {
          const t = i / sr;
          const exciteSnap = ((i < 4 ? dir * 0.7 : 0) + (Math.random() * 2 - 1) * 0.85) * Math.exp(-t / 0.0014);
          const exciteWood = ((i < 10 ? dir * 0.85 : 0) + (Math.random() * 2 - 1) * 0.65) * Math.exp(-t / 0.0052);
          const exciteBody = (i < 14 ? dir * 0.75 : 0) * Math.exp(-t / 0.0085);
          let sample = bpSnap(exciteSnap) * 0.75 + bpWood(exciteWood) * 1.25 + bpBody(exciteBody) * 0.95;
          if (i >= lockOffset) {
            const tl = (i - lockOffset) / sr;
            const exciteLock = ((i - lockOffset < 3 ? -dir * 0.45 : 0) + (Math.random() * 2 - 1) * 0.7) * Math.exp(-tl / 0.0013);
            sample += bpLock(exciteLock) * 0.22;
          }
          data[startIdx + i] = Math.max(-1, Math.min(1, data[startIdx + i] + sample * ampVar));
        }
        return;
      }

      if (style === "quartz") {
        // Uniform crisp plastic/stepper wall-clock click (minimal asymmetry, no recoil)
        const ampVar = (isTick ? 1.0 : 0.96) * (1 + (Math.random() * 0.03 - 0.015));
        const bpClick = makeBandpass(2950 * jitter, 2.8);
        const bpCase = makeBandpass(1450 * jitter, 1.8);
        for (let i = 0; i < durSamples; i++) {
          const t = i / sr;
          const exciteClick = ((i < 2 ? 0.95 : 0) + (Math.random() * 2 - 1)) * Math.exp(-t / 0.00075);
          const exciteCase = ((i < 4 ? 0.5 : 0) + (Math.random() * 2 - 1) * 0.5) * Math.exp(-t / 0.0015);
          const sample = bpClick(exciteClick) * 1.35 + bpCase(exciteCase) * 0.65;
          data[startIdx + i] = Math.max(-1, Math.min(1, data[startIdx + i] + sample * ampVar));
        }
        return;
      }

      // Default: "mantel" — warm wooden mantel anchor escapement
      const ampVar = (isTick ? 1.0 : 0.86) * (1 + (Math.random() * 0.06 - 0.03));
      const bpSnap = makeBandpass((isTick ? 3450 : 2600) * jitter, 2.3);
      const bpWood = makeBandpass((isTick ? 1120 : 860) * jitter, 1.7);
      const bpBody = makeBandpass((isTick ? 350 : 290) * jitter, 1.2);
      const bpLock = makeBandpass((isTick ? 4250 : 3350) * jitter, 2.6);
      const lockOffset = Math.floor((isTick ? 0.0135 : 0.015) * sr);

      for (let i = 0; i < durSamples; i++) {
        const t = i / sr;
        const exciteSnap = ((i < 3 ? dir * 0.9 : 0) + (Math.random() * 2 - 1)) * Math.exp(-t / 0.00095);
        const exciteWood = ((i < 6 ? dir * 0.65 : 0) + (Math.random() * 2 - 1) * 0.7) * Math.exp(-t / 0.0024);
        const exciteBody = (i < 10 ? dir * 0.5 : 0) * Math.exp(-t / 0.0032);
        let sample =
          bpSnap(exciteSnap) * 1.45 +
          bpWood(exciteWood) * 0.95 +
          bpBody(exciteBody) * 0.55;

        if (i >= lockOffset) {
          const tl = (i - lockOffset) / sr;
          const exciteLock = ((i - lockOffset < 2 ? -dir * 0.6 : 0) + (Math.random() * 2 - 1)) * Math.exp(-tl / 0.0008);
          sample += bpLock(exciteLock) * 0.24;
        }
        data[startIdx + i] = Math.max(-1, Math.min(1, data[startIdx + i] + sample * ampVar));
      }
    };

    for (let sec = 0; sec < 8; sec++) {
      writeBeat(sec, sec % 2 === 0);
    }
    return buf;
  }

  function _startClockGraph(ctx) {
    if (!ctx || !state.ambient.clock) return;
    stopClockAmbient(0.06);
    try {
      const style = state.ambient.clockStyle || "mantel";
      const cg = ctx.createGain();
      cg.gain.setValueAtTime(0.0001, ctx.currentTime);
      cg.gain.setTargetAtTime(clockTargetGain(), ctx.currentTime, 0.08);
      cg.connect(soundEngine.limiter || ctx.destination);
      ambientEngine.clockGain = cg;

      const src = ctx.createBufferSource();
      src.buffer = _buildClockBuffer(ctx, style);
      src.loop = true;

      const hp = ctx.createBiquadFilter();
      hp.type = "highpass";
      hp.frequency.setValueAtTime(style === "grandfather" ? 90 : style === "quartz" ? 320 : 200, ctx.currentTime);
      hp.Q.setValueAtTime(0.7, ctx.currentTime);

      const lp = ctx.createBiquadFilter();
      lp.type = "lowpass";
      lp.frequency.setValueAtTime(style === "grandfather" ? 2600 : style === "quartz" ? 6200 : 5200, ctx.currentTime);
      lp.Q.setValueAtTime(0.65, ctx.currentTime);

      src.connect(hp);
      hp.connect(lp);
      lp.connect(cg);
      src.start();
      ambientEngine.clockNodes = [src, hp, lp, cg];
      startClockChimeLoop();
    } catch (err) {
      console.warn("Clock ambient audio error:", err);
    }
  }

  function startClockAmbient() {
    stopClockAmbient(0.08);
    if (!state.ambient.clock) return;
    try {
      const ctx = ensureAudioCtx();
      if (!ctx) return;
      if (ctx.state !== "running") {
        ctx.resume()
          .then(() => _startClockGraph(ctx))
          .catch((err) => console.warn("Clock ambient resume error:", err));
        return;
      }
      _startClockGraph(ctx);
    } catch (err) {
      console.warn("Clock ambient audio error:", err);
    }
  }

  function setClockAmbient(enabled) {
    state.ambient.clock = !!enabled;
    saveAmbientPrefs();
    updateAmbientUI();
    if (state.ambient.clock) startClockAmbient();
    else stopClockAmbient(0.15);
  }

  function setClockStyle(style) {
    if (!VALID_CLOCK_STYLES.includes(style)) return;
    state.ambient.clockStyle = style;
    saveAmbientPrefs();
    updateAmbientUI();
    if (state.ambient.clock) startClockAmbient();
  }

  function cycleClockChime() {
    const idx = CLOCK_CHIME_STEPS.indexOf(Number(state.ambient.chimeMin));
    const next = CLOCK_CHIME_STEPS[(idx + 1) % CLOCK_CHIME_STEPS.length];
    state.ambient.chimeMin = next;
    saveAmbientPrefs();
    updateAmbientUI();
    if (state.ambient.clock) {
      if (next > 0) {
        startClockChimeLoop();
        playClockIntervalChime(state.ambient.clockStyle);
        toast(`Interval chime every ${next}m (${state.ambient.clockStyle})`);
      } else {
        stopClockChimeLoop();
        toast("Interval chime off");
      }
    }
  }

  function _startAmbientGraph(ctx, mode) {
    if (!ctx || state.ambient.mode !== mode) return;
    stopAmbient(0.08);
    try {
      const mg = ctx.createGain();
      mg.gain.setValueAtTime(0.0001, ctx.currentTime);
      mg.gain.setTargetAtTime(ambientTargetGain(), ctx.currentTime, 0.15);
      mg.connect(soundEngine.limiter || ctx.destination);
      ambientEngine.masterGain = mg;

      const sr = ctx.sampleRate;
      const len = sr * 3;
      const buf = ctx.createBuffer(1, len, sr);
      const data = buf.getChannelData(0);
      if (mode === "brown" || mode === "binaural") {
        let last = 0;
        for (let i = 0; i < len; i++) {
          const w = Math.random() * 2 - 1;
          last = (last + 0.02 * w) / 1.02;
          data[i] = Math.max(-1, Math.min(1, last * 3.4));
        }
      } else {
        for (let i = 0; i < len; i++) {
          data[i] = Math.random() * 2 - 1;
        }
      }

      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.loop = true;

      if (mode === "brown") {
        const lp = ctx.createBiquadFilter();
        lp.type = "lowpass";
        lp.frequency.setValueAtTime(420, ctx.currentTime);
        src.connect(lp);
        lp.connect(mg);
        src.start();
        ambientEngine.nodes = [src, lp, mg];
      } else if (mode === "rain") {
        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.setValueAtTime(1350, ctx.currentTime);
        bp.Q.setValueAtTime(0.55, ctx.currentTime);
        const lp = ctx.createBiquadFilter();
        lp.type = "lowpass";
        lp.frequency.setValueAtTime(3200, ctx.currentTime);
        src.connect(bp);
        bp.connect(lp);
        lp.connect(mg);
        src.start();
        ambientEngine.nodes = [src, bp, lp, mg];
      } else if (mode === "binaural") {
        const lp = ctx.createBiquadFilter();
        lp.type = "lowpass";
        lp.frequency.setValueAtTime(260, ctx.currentTime);
        const bedGain = ctx.createGain();
        bedGain.gain.setValueAtTime(0.5, ctx.currentTime);
        src.connect(lp);
        lp.connect(bedGain);
        bedGain.connect(mg);
        src.start();

        const osc1 = ctx.createOscillator();
        const osc2 = ctx.createOscillator();
        const oscGain = ctx.createGain();
        osc1.type = "sine";
        osc2.type = "sine";
        osc1.frequency.setValueAtTime(160, ctx.currentTime);
        osc2.frequency.setValueAtTime(174, ctx.currentTime);
        oscGain.gain.setValueAtTime(0.28, ctx.currentTime);
        osc1.connect(oscGain);
        osc2.connect(oscGain);
        oscGain.connect(mg);
        osc1.start();
        osc2.start();
        ambientEngine.nodes = [src, lp, bedGain, osc1, osc2, oscGain, mg];
      }
    } catch (err) {
      console.warn("Ambient audio error:", err);
    }
  }

  function startAmbient(mode) {
    stopAmbient(0.15);
    if (!mode || mode === "off") return;
    try {
      const ctx = ensureAudioCtx();
      if (!ctx) return;
      if (ctx.state !== "running") {
        ctx.resume()
          .then(() => _startAmbientGraph(ctx, mode))
          .catch((err) => console.warn("Ambient audio resume error:", err));
        return;
      }
      _startAmbientGraph(ctx, mode);
    } catch (err) {
      console.warn("Ambient audio error:", err);
    }
  }

  function setAmbientMode(mode) {
    state.ambient.mode = mode;
    saveAmbientPrefs();
    updateAmbientUI();
    if (mode === "off") stopAmbient(0.2);
    else startAmbient(mode);
  }

  function renderPomoUI() {
    const p = state.pomo;
    const mini = document.getElementById("pomo-mini");
    const wheelStage = document.getElementById("pomo-wheel-stage");
    const activeStage = document.getElementById("pomo-active-stage");
    const wheelMeta = document.getElementById("pomo-wheel-meta");
    const activeBadge = document.getElementById("pomo-active-badge");
    const display = document.getElementById("pomo-display");
    const progressFill = document.getElementById("pomo-progress-fill");
    const startBtn = document.getElementById("pomo-start-btn");
    const resetBtn = document.getElementById("pomo-reset-btn");
    const logBtn = document.getElementById("pomo-log-btn");
    const pill = document.getElementById("topbar-pomo-pill");
    const pillTime = document.getElementById("topbar-pomo-time");
    const pillTag = document.getElementById("topbar-pomo-tag");

    const isBreak = p.mode === "break";
    const isPaused = p.phase === "paused";
    const isIdle = p.phase === "idle";
    const isOvertime = p.overtimeSeconds > 0;
    const timeStr = isOvertime ? `+${formatPomoTime(p.overtimeSeconds)}` : formatPomoTime(p.secondsLeft);
    const total = Math.max(1, p.sessionTotalSeconds);
    const pct = isOvertime ? 100 : Math.max(0, Math.min(100, ((total - p.secondsLeft) / total) * 100));
    const taskInfo = resolvePomoTaskInfo(p.taskKey);
    const taskSuffix = taskInfo ? ` · ${taskInfo.label}` : "";
    const prefix = isOvertime ? "Flow" : isPaused ? "Paused" : isBreak ? "Break" : "Focus";
    const badgeText = isBreak ? prefix : `${prefix} · ${p.subject}${taskSuffix}`;
    const startLabel = isOvertime ? "Finish" : p.phase === "running" ? "Pause" : p.phase === "paused" ? "Resume" : "Start";
    const logTitle = isIdle ? "Log full focus duration" : "Log elapsed minutes & reset";

    if (mini) {
      mini.classList.toggle("is-break", isBreak);
      mini.classList.toggle("is-paused", isPaused);
      mini.classList.toggle("is-overtime", isOvertime);
    }
    document.querySelectorAll(".pomo-mode-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.pomoMode === p.mode);
    });

    if (wheelStage && activeStage) {
      wheelStage.classList.toggle("hidden", !isIdle);
      activeStage.classList.toggle("hidden", isIdle);
    }

    if (wheelMeta) {
      wheelMeta.textContent = `${formatDurationLabel(p.minutes)} · ${focusTierLabel(p.minutes)}${taskSuffix}`;
    }
    if (activeBadge) {
      activeBadge.textContent = badgeText;
      activeBadge.title = badgeText;
    }
    if (display) display.textContent = timeStr;
    if (progressFill) {
      progressFill.style.width = `${pct.toFixed(2)}%`;
    }

    if (startBtn) startBtn.textContent = startLabel;
    if (resetBtn) resetBtn.disabled = isIdle;
    if (logBtn) logBtn.title = logTitle;

    // Sync Goals Tab Pomodoro Panel
    const gBar = document.getElementById("goals-pomo-bar");
    const gBadge = document.getElementById("goals-pomo-badge");
    const gDisplay = document.getElementById("goals-pomo-display");
    const gFill = document.getElementById("goals-pomo-progress-fill");
    const gStart = document.getElementById("goals-pomo-start-btn");
    const gReset = document.getElementById("goals-pomo-reset-btn");
    const gLog = document.getElementById("goals-pomo-log-btn");
    const gSub = document.getElementById("goals-pomo-sub");
    if (gBar) {
      gBar.classList.toggle("is-break", isBreak);
      gBar.classList.toggle("is-paused", isPaused);
    }
    if (gBadge) {
      gBadge.textContent = badgeText;
      gBadge.title = badgeText;
    }
    if (gDisplay) gDisplay.textContent = timeStr;
    if (gFill) gFill.style.width = `${pct.toFixed(2)}%`;
    if (gStart) gStart.textContent = startLabel;
    if (gReset) gReset.disabled = isIdle;
    if (gLog) gLog.title = logTitle;
    if (gSub && state.data?.focus) {
      const f = state.data.focus;
      gSub.textContent = formatFocusProgressText(f.today_minutes, f.streak_days, getStudyTargetMin());
    }
    const cTime = document.getElementById("pomo-compact-time");
    const cLabel = document.getElementById("pomo-compact-label");
    const cStart = document.getElementById("pomo-compact-start-btn");
    if (cTime) cTime.textContent = timeStr;
    if (cLabel) {
      cLabel.textContent = badgeText;
      cLabel.title = badgeText;
    }
    if (cStart) cStart.textContent = startLabel;
    const presets = isBreak ? BREAK_PRESETS : FOCUS_PRESETS;
    const activeMin = isBreak ? p.breakMinutes : p.focusMinutes;
    document.querySelectorAll(".goals-pomo-preset").forEach((btn, idx) => {
      const m = presets[idx] ?? Number(btn.dataset.pomoMin);
      btn.dataset.pomoMin = String(m);
      btn.textContent = `${m}m`;
      btn.classList.toggle("active", activeMin === m);
      btn.disabled = !isIdle;
    });
    const minInput = document.getElementById("goals-pomo-min-input");
    if (minInput) {
      minInput.min = "1";
      minInput.max = isBreak ? "60" : "240";
      if (document.activeElement !== minInput) minInput.value = String(activeMin);
      minInput.disabled = !isIdle;
    }
    const decBtn = document.getElementById("goals-pomo-dec");
    const incBtn = document.getElementById("goals-pomo-inc");
    if (decBtn) decBtn.disabled = !isIdle;
    if (incBtn) incBtn.disabled = !isIdle;

    const breakPresetsEl = document.getElementById("pomo-break-presets");
    if (breakPresetsEl) {
      breakPresetsEl.classList.toggle("hidden", !isBreak || !isIdle);
      breakPresetsEl.querySelectorAll(".pomo-break-chip").forEach((btn) => {
        btn.classList.toggle("active", Number(btn.dataset.breakMin) === p.breakMinutes);
        btn.disabled = !isIdle;
      });
    }

    const dotsEl = document.getElementById("pomo-cycle-dots");
    if (dotsEl) {
      const filled = (p.sprintsCompleted || 0) % 4;
      dotsEl.innerHTML = [0, 1, 2, 3]
        .map((i) => `<span class="pomo-cycle-dot ${i < filled ? "filled" : ""}"></span>`)
        .join("");
    }
    document.getElementById("pomo-autocycle-btn")?.classList.toggle("active", Boolean(p.autoCycle));
    document.getElementById("pomo-flow-btn")?.classList.toggle("active", Boolean(p.flowMode));
    const lbBtn = document.getElementById("pomo-longbreak-btn");
    if (lbBtn) lbBtn.textContent = `LB: ${p.longBreakMinutes}m`;

    const showDoneBtn = Boolean(taskInfo && taskInfo.completable);
    for (const id of ["pomo-task-done-btn", "goals-pomo-task-done-btn"]) {
      const btn = document.getElementById(id);
      if (btn) btn.classList.toggle("hidden", !showDoneBtn);
    }

    if (pill && pillTime && pillTag) {
      const showPill = !isIdle && state.view !== "overview" && state.view !== "focus";
      pill.classList.toggle("hidden", !showPill);
      pill.classList.toggle("is-break", isBreak);
      pill.classList.toggle("is-paused", isPaused);
      pillTime.textContent = timeStr;
      pillTag.textContent = isPaused ? "Paused" : isBreak ? "Break" : taskInfo ? taskInfo.label.slice(0, 18) : "Focus";
    }

    if (p.phase === "running") {
      document.title = `${timeStr} · ${isBreak ? "Break" : p.subject} — Command Center`;
    } else {
      document.title = DEFAULT_DOC_TITLE;
    }

    updatePomoPip();
  }

  // Theme-Adaptive Procedural Web Audio Engine
  const soundEngine = {
    ctx: null,
    noiseBuf: null,
    lastTickAt: 0,
  };

  function loadSoundPrefs() {
    try {
      const raw = JSON.parse(localStorage.getItem(SOUND_PREFS_KEY) || "{}");
      if (raw.level && Object.prototype.hasOwnProperty.call(SOUND_LEVELS, raw.level)) {
        state.soundLevel = raw.level;
      }
    } catch {
      state.soundLevel = "normal";
    }
  }

  function saveSoundPrefs() {
    try {
      localStorage.setItem(SOUND_PREFS_KEY, JSON.stringify({ level: state.soundLevel }));
    } catch {
      // Ignore storage errors
    }
  }

  function activeSoundProfile() {
    const tid = document.documentElement.getAttribute("data-theme") || "obsidian";
    return SOUND_PROFILES[tid] || SOUND_PROFILES.obsidian;
  }

  function updateSoundUI() {
    const btn = document.getElementById("appearance-picker-btn");
    const tag = document.getElementById("sound-material-tag");
    const testBtn = document.getElementById("sound-test-btn");
    const timerTestBtn = document.getElementById("sound-timer-test-btn");
    const isMuted = state.soundLevel === "off";

    if (btn) {
      btn.classList.toggle("is-muted", isMuted);
      btn.querySelector(".appearance-muted-icon")?.classList.toggle("hidden", !isMuted);
    }
    if (tag) {
      tag.textContent = activeSoundProfile().label;
    }
    document.querySelectorAll(".sound-level-btn[data-set-sound]").forEach((b) => {
      b.classList.toggle("active", b.dataset.setSound === state.soundLevel);
    });
    if (testBtn) testBtn.disabled = isMuted;
    if (timerTestBtn) timerTestBtn.disabled = isMuted;
  }

  function setSoundLevel(level, playFeedback = true) {
    if (!Object.prototype.hasOwnProperty.call(SOUND_LEVELS, level)) return;
    state.soundLevel = level;
    saveSoundPrefs();
    updateSoundUI();
    if (playFeedback && level !== "off") {
      playSound("confirm");
    }
  }

  function ensureAudioCtx() {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    if (!soundEngine.ctx || soundEngine.ctx.state === "closed") {
      soundEngine.ctx = new Ctx();
      soundEngine.limiter = null;
      soundEngine.noiseBuf = null;
    }
    const ctx = soundEngine.ctx;
    if (ctx.state === "suspended") {
      void ctx.resume().catch(() => {});
    }
    if (!soundEngine.limiter && typeof ctx.createDynamicsCompressor === "function") {
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.setValueAtTime(-14, ctx.currentTime);
      comp.knee.setValueAtTime(12, ctx.currentTime);
      comp.ratio.setValueAtTime(6, ctx.currentTime);
      comp.attack.setValueAtTime(0.003, ctx.currentTime);
      comp.release.setValueAtTime(0.15, ctx.currentTime);
      comp.connect(ctx.destination);
      soundEngine.limiter = comp;
    }
    if (!soundEngine.noiseBuf) {
      const sr = soundEngine.ctx.sampleRate;
      const len = Math.max(1, Math.floor(sr * 0.05));
      const buf = soundEngine.ctx.createBuffer(1, len, sr);
      const data = buf.getChannelData(0);
      for (let i = 0; i < len; i++) {
        data[i] = Math.random() * 2 - 1;
      }
      soundEngine.noiseBuf = buf;
    }
    return soundEngine.ctx;
  }

  function scheduleNoiseBurst(ctx, t, { dur = 0.014, freq = 2400, q = 3.0, gain = 0.06 }) {
    if (!soundEngine.noiseBuf || gain <= 0) return;
    const src = ctx.createBufferSource();
    src.buffer = soundEngine.noiseBuf;
    const filter = ctx.createBiquadFilter();
    filter.type = "bandpass";
    filter.frequency.setValueAtTime(freq, t);
    filter.Q.setValueAtTime(q, t);

    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(gain, t + 0.002);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);

    src.connect(filter);
    filter.connect(g);
    g.connect(soundEngine.limiter || ctx.destination);
    src.start(t);
    src.stop(t + dur + 0.005);
  }

  function scheduleTone(ctx, t, { wave = "sine", startHz = 440, endHz = null, dur = 0.08, gain = 0.05, attack = 0.003 }) {
    if (gain <= 0) return;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = wave;
    osc.frequency.setValueAtTime(startHz, t);
    if (endHz && endHz !== startHz) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(20, endHz), t + dur);
    }

    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(gain, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);

    osc.connect(g);
    g.connect(soundEngine.limiter || ctx.destination);
    osc.start(t);
    osc.stop(t + dur + 0.01);
  }

  function _dispatchSound(ctx, kind, opts, vol) {
    const now = ctx.currentTime;
    const prof = activeSoundProfile();

    if (kind === "tick") {
      scheduleNoiseBurst(ctx, now, { dur: prof.noiseDecay, freq: prof.noiseFreq, q: prof.noiseQ, gain: 0.042 * vol });
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz * 1.1, endHz: prof.baseHz * 0.85, dur: prof.toneDecay, gain: 0.028 * vol, attack: 0.002 });
      return;
    }

    if (kind === "wheel-min" || kind === "wheel-hour") {
      const msNow = performance.now();
      if (msNow - soundEngine.lastTickAt < 24) return;
      soundEngine.lastTickAt = msNow;
      const p = Math.max(0, Math.min(1, Number(opts.progress) || 0));
      const isHour = kind === "wheel-hour";
      const freqMult = (isHour ? 0.72 : 1.0) * (1 + p * 0.24);
      scheduleNoiseBurst(ctx, now, {
        dur: prof.noiseDecay * (isHour ? 1.25 : 1),
        freq: prof.noiseFreq * freqMult,
        q: prof.noiseQ,
        gain: (isHour ? 0.07 : 0.048) * vol,
      });
      scheduleTone(ctx, now, {
        wave: prof.wave,
        startHz: (isHour ? 420 : 760) * (1 + p * 0.25),
        endHz: (isHour ? 180 : 340) * (1 + p * 0.15),
        dur: prof.toneDecay,
        gain: (isHour ? 0.048 : 0.03) * vol,
        attack: 0.002,
      });
      return;
    }

    if (kind === "bump") {
      scheduleTone(ctx, now, { wave: "sine", startHz: 145, endHz: 85, dur: 0.045, gain: 0.055 * vol });
      return;
    }

    if (kind === "timer-start") {
      scheduleNoiseBurst(ctx, now, { dur: 0.016, freq: prof.noiseFreq * 1.1, q: prof.noiseQ, gain: Math.min(0.16, 0.11 * vol) });
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz * 0.75, endHz: prof.baseHz, dur: 0.065, gain: Math.min(0.16, 0.11 * vol) });
      scheduleTone(ctx, now + 0.048, { wave: prof.accentWave, startHz: prof.baseHz, endHz: prof.baseHz * 1.25, dur: 0.11, gain: Math.min(0.18, 0.12 * vol) });
      return;
    }

    if (kind === "timer-pause") {
      scheduleNoiseBurst(ctx, now, { dur: 0.014, freq: prof.noiseFreq * 0.85, q: prof.noiseQ, gain: Math.min(0.14, 0.09 * vol) });
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz, endHz: prof.baseHz * 0.68, dur: 0.075, gain: Math.min(0.15, 0.10 * vol) });
      return;
    }

    if (kind === "timer-reset") {
      scheduleNoiseBurst(ctx, now, { dur: 0.014, freq: prof.noiseFreq * 1.05, q: prof.noiseQ, gain: Math.min(0.14, 0.095 * vol) });
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz * 1.12, endHz: prof.baseHz * 0.85, dur: 0.05, gain: Math.min(0.14, 0.09 * vol) });
      scheduleNoiseBurst(ctx, now + 0.05, { dur: 0.014, freq: prof.noiseFreq * 0.82, q: prof.noiseQ, gain: Math.min(0.13, 0.085 * vol) });
      scheduleTone(ctx, now + 0.05, { wave: prof.wave, startHz: prof.baseHz * 0.84, endHz: prof.baseHz * 0.62, dur: 0.06, gain: Math.min(0.13, 0.085 * vol) });
      return;
    }

    if (kind === "mode-switch") {
      const up = !opts.isBreak;
      scheduleNoiseBurst(ctx, now, { dur: 0.012, freq: prof.noiseFreq, q: prof.noiseQ, gain: Math.min(0.12, 0.08 * vol) });
      scheduleTone(ctx, now, {
        wave: prof.accentWave,
        startHz: up ? prof.baseHz * 0.9 : prof.baseHz * 1.08,
        endHz: up ? prof.baseHz * 1.18 : prof.baseHz * 0.82,
        dur: 0.065,
        gain: Math.min(0.14, 0.09 * vol),
      });
      return;
    }

    if (kind === "timer-complete" || kind === "break-complete") {
      const isBreak = kind === "break-complete";
      const notes = isBreak ? prof.breakNotes : prof.chimeNotes;
      const mainGain = Math.min(0.42, (isBreak ? 0.27 : 0.30) * vol);
      const overtoneGain = Math.min(0.16, (isBreak ? 0.10 : 0.11) * vol);
      const dur = isBreak ? 0.40 : 0.52;
      const phrases = isBreak ? [0, 0.48] : [0, 0.62];

      phrases.forEach((phraseOffset, pIdx) => {
        notes.forEach((hz, idx) => {
          const noteT = now + phraseOffset + idx * 0.095;
          const pitchMult = pIdx === 1 && !isBreak ? 1.06 : 1;
          scheduleTone(ctx, noteT, {
            wave: idx % 2 === 0 ? prof.accentWave : prof.wave,
            startHz: hz * pitchMult,
            dur,
            gain: mainGain,
            attack: 0.006,
          });
          scheduleTone(ctx, noteT, {
            wave: "sine",
            startHz: hz * pitchMult * 2,
            dur: dur * 0.72,
            gain: overtoneGain,
            attack: 0.005,
          });
        });
      });
      return;
    }

    if (kind === "task-done" || kind === "complete") {
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz, dur: 0.07, gain: 0.045 * vol, attack: 0.003 });
      scheduleTone(ctx, now + 0.05, { wave: prof.accentWave, startHz: prof.baseHz * 1.5, dur: 0.13, gain: 0.05 * vol, attack: 0.004 });
      return;
    }

    if (kind === "task-undo") {
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz * 0.9, endHz: prof.baseHz * 0.68, dur: 0.06, gain: 0.032 * vol });
      return;
    }

    if (kind === "confirm") {
      scheduleNoiseBurst(ctx, now, { dur: 0.01, freq: prof.noiseFreq * 1.05, q: prof.noiseQ, gain: 0.03 * vol });
      scheduleTone(ctx, now, { wave: prof.accentWave, startHz: prof.baseHz * 0.95, dur: 0.055, gain: 0.036 * vol });
      scheduleTone(ctx, now + 0.045, { wave: prof.accentWave, startHz: prof.baseHz * 1.25, dur: 0.095, gain: 0.04 * vol });
      return;
    }

    if (kind === "triage") {
      scheduleNoiseBurst(ctx, now, { dur: 0.011, freq: prof.noiseFreq, q: prof.noiseQ, gain: 0.038 * vol });
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz * 1.05, endHz: prof.baseHz * 0.95, dur: 0.04, gain: 0.032 * vol });
      return;
    }

    if (kind === "delete") {
      scheduleNoiseBurst(ctx, now, { dur: 0.015, freq: Math.min(1100, prof.noiseFreq * 0.55), q: 1.8, gain: 0.045 * vol });
      scheduleTone(ctx, now, { wave: "sine", startHz: 210, endHz: 115, dur: 0.065, gain: 0.042 * vol });
      return;
    }

    if (kind === "theme-preview") {
      scheduleNoiseBurst(ctx, now, { dur: prof.noiseDecay, freq: prof.noiseFreq, q: prof.noiseQ, gain: 0.05 * vol });
      scheduleTone(ctx, now, { wave: prof.wave, startHz: prof.baseHz, dur: 0.11, gain: 0.045 * vol, attack: 0.004 });
      scheduleTone(ctx, now + 0.07, { wave: prof.accentWave, startHz: prof.chimeNotes[1] || prof.baseHz * 1.25, dur: 0.2, gain: 0.045 * vol, attack: 0.005 });
    }
  }

  function playSound(kind, opts = {}) {
    const vol = SOUND_LEVELS[state.soundLevel] ?? 1.0;
    if (vol <= 0) return;
    try {
      const ctx = ensureAudioCtx();
      if (!ctx) return;
      if (ctx.state !== "running") {
        ctx.resume()
          .then(() => {
            if (ctx.state === "running") _dispatchSound(ctx, kind, opts, vol);
          })
          .catch((err) => console.warn("Audio resume error:", err));
        return;
      }
      _dispatchSound(ctx, kind, opts, vol);
    } catch (err) {
      console.warn("Audio unavailable:", err);
    }
  }

  async function logFocusSession(durationMin, mode) {
    const subj = state.pomo.subject || document.getElementById("pomo-subject-select")?.value || "General";
    const taskInfo = resolvePomoTaskInfo(state.pomo.taskKey);
    const taskSuffix = taskInfo ? ` (${taskInfo.label})` : "";
    if (IS_SNAPSHOT) {
      if (state.data) {
        state.data.focus = state.data.focus || { today_minutes: 0, streak_days: 1, daily_bars: [], sessions: [] };
        state.data.focus.today_minutes = (state.data.focus.today_minutes || 0) + durationMin;
        state.data.focus.streak_days = Math.max(1, state.data.focus.streak_days || 0);
        state.data.focus.sessions = [
          { subject_tag: subj, duration_min: durationMin, mode, completed_at: new Date().toISOString() },
          ...(state.data.focus.sessions || []),
        ];
        if (state.data.meta?.counts) {
          state.data.meta.counts.focus_minutes_today = state.data.focus.today_minutes;
          state.data.meta.counts.focus_streak_days = state.data.focus.streak_days;
        }
        renderAll();
      }
      toast(`Focus logged locally: ${durationMin}m on ${subj}${taskSuffix}`);
      return;
    }
    await apiFetch("/api/focus", {
      method: "POST",
      body: JSON.stringify({ duration_min: durationMin, subject_tag: subj, mode }),
    });
    toast(`Logged ${durationMin}m focus on ${subj}${taskSuffix}`);
    await loadData();
  }

  async function completePomoSession() {
    if (state.pomo.timerId) {
      clearInterval(state.pomo.timerId);
      state.pomo.timerId = null;
    }
    const wasMode = state.pomo.mode;
    const completedMin = state.pomo.minutes;
    state.pomo.phase = "idle";
    state.pomo.endTimestamp = null;
    state.pomo.overtimeSeconds = 0;
    state.pomo.overtimeChimed = false;
    playSound(wasMode === "focus" ? "timer-complete" : "break-complete");
    if (wasMode === "focus") {
      state.pomo.sprintsCompleted = (state.pomo.sprintsCompleted || 0) + 1;
      savePomoPrefs();
      await logFocusSession(completedMin, inferFocusModeTag(completedMin));
      if (state.pomo.autoCycle) {
        const isLong = state.pomo.sprintsCompleted % 4 === 0;
        const nextBreakMin = isLong ? state.pomo.longBreakMinutes : state.pomo.breakMinutes;
        state.pomo.mode = "break";
        state.pomo.minutes = nextBreakMin;
        state.pomo.sessionTotalSeconds = nextBreakMin * 60;
        state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
        if (state.ambient.mode !== "off") stopAmbient(0.3);
        if (state.ambient.clock) stopClockAmbient(0.3);
        startPomo();
        toast(isLong ? `Long break started (${nextBreakMin}m)` : `Break started (${nextBreakMin}m)`);
        return;
      }
    } else {
      toast("Break finished — ready for next sprint!");
      if (state.pomo.autoCycle) {
        state.pomo.mode = "focus";
        state.pomo.minutes = state.pomo.focusMinutes;
        state.pomo.sessionTotalSeconds = state.pomo.minutes * 60;
        state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
        if (state.ambient.mode !== "off") startAmbient(state.ambient.mode);
        if (state.ambient.clock) startClockAmbient();
        startPomo();
        toast(`Next focus sprint started (${state.pomo.minutes}m)`);
        return;
      }
    }
    state.pomo.sessionTotalSeconds = state.pomo.minutes * 60;
    state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
    renderPomoUI();
    requestAnimationFrame(() => syncWheelsToMinutes(state.pomo.minutes, false));
  }

  function tickPomo() {
    const p = state.pomo;
    if (p.phase !== "running" || !p.endTimestamp) return;
    const diffSec = Math.ceil((p.endTimestamp - Date.now()) / 1000);
    if (diffSec <= 0) {
      if (p.mode === "focus" && p.flowMode) {
        p.secondsLeft = 0;
        p.overtimeSeconds = Math.max(1, Math.floor((Date.now() - p.endTimestamp) / 1000));
        if (!p.overtimeChimed) {
          p.overtimeChimed = true;
          playSound("timer-complete");
          toast("Target reached — Overtime Flow active");
        }
        renderPomoUI();
        return;
      }
      p.secondsLeft = 0;
      renderPomoUI();
      void completePomoSession();
      return;
    }
    if (diffSec !== p.secondsLeft) {
      p.secondsLeft = diffSec;
      renderPomoUI();
    }
  }

  function startPomo() {
    const p = state.pomo;
    if (p.phase === "idle") {
      p.sessionTotalSeconds = p.minutes * 60;
      p.secondsLeft = p.sessionTotalSeconds;
    }
    p.endTimestamp = Date.now() + p.secondsLeft * 1000;
    p.phase = "running";
    if (p.timerId) clearInterval(p.timerId);
    p.timerId = setInterval(tickPomo, 250);
    playSound("timer-start");
    renderPomoUI();
  }

  function pausePomo() {
    const p = state.pomo;
    if (p.phase !== "running") return;
    if (p.endTimestamp) {
      p.secondsLeft = Math.max(1, Math.ceil((p.endTimestamp - Date.now()) / 1000));
    }
    if (p.timerId) {
      clearInterval(p.timerId);
      p.timerId = null;
    }
    p.endTimestamp = null;
    p.phase = "paused";
    playSound("timer-pause");
    renderPomoUI();
  }

  function togglePomo() {
    if (state.pomo.overtimeSeconds > 0) {
      const totalMin = Math.max(1, Math.round((state.pomo.sessionTotalSeconds + state.pomo.overtimeSeconds) / 60));
      if (state.pomo.timerId) {
        clearInterval(state.pomo.timerId);
        state.pomo.timerId = null;
      }
      state.pomo.phase = "idle";
      state.pomo.endTimestamp = null;
      state.pomo.overtimeSeconds = 0;
      state.pomo.overtimeChimed = false;
      state.pomo.sprintsCompleted = (state.pomo.sprintsCompleted || 0) + 1;
      savePomoPrefs();
      playSound("confirm");
      void logFocusSession(totalMin, "flow");
      state.pomo.sessionTotalSeconds = state.pomo.minutes * 60;
      state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
      renderPomoUI();
      return;
    }
    if (state.pomo.phase === "running") pausePomo();
    else startPomo();
  }

  function resetPomo(smoothWheel = false, playSfx = false) {
    const p = state.pomo;
    if (p.timerId) {
      clearInterval(p.timerId);
      p.timerId = null;
    }
    p.endTimestamp = null;
    p.phase = "idle";
    p.sessionTotalSeconds = p.minutes * 60;
    p.secondsLeft = p.sessionTotalSeconds;
    if (playSfx) playSound("timer-reset");
    renderPomoUI();
    requestAnimationFrame(() => syncWheelsToMinutes(p.minutes, smoothWheel));
  }

  function switchPomoMode(nextMode) {
    if (nextMode !== "focus" && nextMode !== "break") return;
    if (nextMode === state.pomo.mode && state.pomo.phase === "idle") return;
    if (state.pomo.timerId) {
      clearInterval(state.pomo.timerId);
      state.pomo.timerId = null;
    }
    state.pomo.endTimestamp = null;
    state.pomo.phase = "idle";
    state.pomo.mode = nextMode;
    state.pomo.minutes = nextMode === "break" ? state.pomo.breakMinutes : state.pomo.focusMinutes;
    state.pomo.sessionTotalSeconds = state.pomo.minutes * 60;
    state.pomo.secondsLeft = state.pomo.sessionTotalSeconds;
    savePomoPrefs();
    playSound("mode-switch", { isBreak: nextMode === "break" });
    renderPomoUI();
    requestAnimationFrame(() => syncWheelsToMinutes(state.pomo.minutes, true));
  }

  // Picture-in-Picture (Native Desktop Floating Window + Document PiP + Canvas-Video PiP fallback)
  function isPomoPipOpen() {
    return Boolean(
      state.pomo.desktopPipOpen ||
      (state.pomo.pipWindow && !state.pomo.pipWindow.closed) ||
      (document.pictureInPictureElement && document.pictureInPictureElement === state.pomo.pipVideo)
    );
  }

  function buildPomoPipPayload() {
    const p = state.pomo;
    const total = Math.max(1, p.sessionTotalSeconds);
    const pct = Math.max(0, Math.min(100, ((total - p.secondsLeft) / total) * 100));
    const taskInfo = resolvePomoTaskInfo(p.taskKey);
    return {
      mode: p.mode,
      phase: p.phase,
      subject: taskInfo ? `${p.subject} · ${taskInfo.label}` : p.subject,
      timeText: formatPomoTime(p.secondsLeft),
      pct,
      focusMinutes: p.focusMinutes,
      breakMinutes: p.breakMinutes,
      tokens: readThemeTokens(),
    };
  }

  function readThemeTokens() {
    const cs = getComputedStyle(document.documentElement);
    const g = (name, fb) => cs.getPropertyValue(name).trim() || fb;
    return {
      bg: g("--bg", "#090b10"),
      surface: g("--surface", "#11141c"),
      surface2: g("--surface-2", "#161b26"),
      border: g("--border", "#22293b"),
      text: g("--text", "#f1f5f9"),
      textMuted: g("--text-muted", "#94a3b8"),
      accent: g("--accent", "#3b82f6"),
      accentSoft: g("--accent-soft", "rgba(59, 130, 246, 0.16)"),
      green: g("--green", "#10b981"),
      greenSoft: g("--green-soft", "rgba(16, 185, 129, 0.14)"),
      amber: g("--amber", "#f59e0b"),
      amberSoft: g("--amber-soft", "rgba(245, 158, 11, 0.15)"),
      fontSans: g("--font-sans", "Inter, sans-serif"),
      fontMono: g("--font-mono", "JetBrains Mono, monospace"),
      fontDisplay: g("--font-display", "Inter, sans-serif"),
      pomoNumFont: g("--pomo-num-font", g("--font-mono", "JetBrains Mono, monospace")),
      pomoMetaFont: g("--pomo-meta-font", g("--font-sans", "Inter, sans-serif")),
      pomoDisplayWeight: g("--pomo-display-weight", "700"),
      pomoDisplayTracking: g("--pomo-display-tracking", "-0.02em"),
    };
  }

  function renderDocPipContent() {
    const win = state.pomo.pipWindow;
    if (!win || win.closed) return;
    const doc = win.document;
    const t = readThemeTokens();
    const p = state.pomo;
    const isBreak = p.mode === "break";
    const isPaused = p.phase === "paused";
    const activeColor = isPaused ? t.amber : isBreak ? t.green : t.accent;
    const activeSoft = isPaused ? t.amberSoft : isBreak ? t.greenSoft : t.accentSoft;
    const total = Math.max(1, p.sessionTotalSeconds);
    const pct = Math.max(0, Math.min(100, ((total - p.secondsLeft) / total) * 100));

    const root = doc.documentElement;
    root.style.setProperty("--bg", t.bg);
    root.style.setProperty("--surface", t.surface);
    root.style.setProperty("--surface-2", t.surface2);
    root.style.setProperty("--border", t.border);
    root.style.setProperty("--text", t.text);
    root.style.setProperty("--text-muted", t.textMuted);
    root.style.setProperty("--accent", activeColor);
    root.style.setProperty("--accent-soft", activeSoft);
    root.style.setProperty("--mode-accent", t.accent);
    root.style.setProperty("--mode-accent-soft", t.accentSoft);
    root.style.setProperty("--green", t.green);
    root.style.setProperty("--green-soft", t.greenSoft);
    root.style.setProperty("--font-sans", t.fontSans);
    root.style.setProperty("--font-mono", t.fontMono);
    root.style.setProperty("--pomo-num-font", t.pomoNumFont);
    root.style.setProperty("--pomo-meta-font", t.pomoMetaFont);
    root.style.setProperty("--pomo-display-weight", t.pomoDisplayWeight);
    root.style.setProperty("--pomo-display-tracking", t.pomoDisplayTracking);

    const focusBtn = doc.getElementById("pip-mode-focus");
    const breakBtn = doc.getElementById("pip-mode-break");
    if (focusBtn) focusBtn.classList.toggle("active", !isBreak);
    if (breakBtn) breakBtn.classList.toggle("active", isBreak);

    const badge = doc.getElementById("pip-badge");
    const timeEl = doc.getElementById("pip-time");
    const fillEl = doc.getElementById("pip-fill");
    const toggleBtn = doc.getElementById("pip-toggle-btn");
    const resetBtn = doc.getElementById("pip-reset-btn");
    if (badge) {
      const label = isPaused ? "Paused" : isBreak ? "Break" : "Focus";
      badge.textContent = isBreak ? label : `${label} · ${p.subject}`;
    }
    if (timeEl) timeEl.textContent = formatPomoTime(p.secondsLeft);
    if (fillEl) fillEl.style.width = `${pct.toFixed(2)}%`;
    if (toggleBtn) toggleBtn.textContent = p.phase === "running" ? "Pause" : p.phase === "paused" ? "Resume" : "Start";
    if (resetBtn) resetBtn.disabled = p.phase === "idle";
  }

  function renderCanvasPipFrame() {
    const canvas = state.pomo.pipCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const t = readThemeTokens();
    const p = state.pomo;
    const isBreak = p.mode === "break";
    const isPaused = p.phase === "paused";
    const barColor = isPaused ? t.amber : isBreak ? t.green : t.accent;
    const w = canvas.width;
    const h = canvas.height;

    ctx.fillStyle = t.bg;
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = t.surface;
    ctx.strokeStyle = t.border;
    ctx.lineWidth = 2;
    ctx.fillRect(16, 16, w - 32, h - 32);
    ctx.strokeRect(16, 16, w - 32, h - 32);

    ctx.fillStyle = barColor;
    ctx.font = `600 22px ${t.pomoMetaFont}`;
    ctx.textAlign = "center";
    const statusText = isPaused ? "PAUSED" : isBreak ? "BREAK" : `FOCUS · ${p.subject.toUpperCase()}`;
    ctx.fillText(statusText, w / 2, 66);

    ctx.fillStyle = t.text;
    ctx.font = `${t.pomoDisplayWeight} 86px ${t.pomoNumFont}`;
    ctx.fillText(formatPomoTime(p.secondsLeft), w / 2, 168);

    const barX = 64;
    const barY = 208;
    const barW = w - 128;
    const barH = 12;
    ctx.fillStyle = t.surface2;
    ctx.fillRect(barX, barY, barW, barH);
    const total = Math.max(1, p.sessionTotalSeconds);
    const pct = Math.max(0, Math.min(1, (total - p.secondsLeft) / total));
    ctx.fillStyle = barColor;
    ctx.fillRect(barX, barY, Math.round(barW * pct), barH);
  }

  function updatePomoPip() {
    const open = isPomoPipOpen();
    document.querySelectorAll(".pomo-pip-btn").forEach((btn) => btn.classList.toggle("active", open));
    if (state.pomo.desktopPipOpen && window.pywebview?.api?.update_pip) {
      const payload = buildPomoPipPayload();
      const serialized = JSON.stringify(payload);
      if (serialized !== state.pomo.lastPipPayloadJson) {
        state.pomo.lastPipPayloadJson = serialized;
        window.pywebview.api.update_pip(payload);
      }
    }
    if (state.pomo.pipWindow && !state.pomo.pipWindow.closed) {
      renderDocPipContent();
    }
    if (document.pictureInPictureElement && document.pictureInPictureElement === state.pomo.pipVideo) {
      renderCanvasPipFrame();
    }
  }

  function cleanupCanvasPip() {
    if (state.pomo.pipVideo) {
      const stream = state.pomo.pipVideo.srcObject;
      if (stream && typeof stream.getTracks === "function") {
        stream.getTracks().forEach((tr) => tr.stop());
      }
      state.pomo.pipVideo.remove();
      state.pomo.pipVideo = null;
    }
    state.pomo.pipCanvas = null;
    document.querySelectorAll(".pomo-pip-btn").forEach((btn) => btn.classList.remove("active"));
  }

  async function closePomoPip() {
    if (state.pomo.desktopPipOpen) {
      state.pomo.desktopPipOpen = false;
      state.pomo.lastPipPayloadJson = "";
      try {
        await window.pywebview?.api?.close_pip?.();
      } catch {
        // Ignore
      }
    }
    if (state.pomo.pipWindow && !state.pomo.pipWindow.closed) {
      state.pomo.pipWindow.close();
      state.pomo.pipWindow = null;
    }
    if (document.pictureInPictureElement && document.pictureInPictureElement === state.pomo.pipVideo) {
      try {
        await document.exitPictureInPicture();
      } catch {
        // Ignore
      }
      cleanupCanvasPip();
    }
    updatePomoPip();
  }

  async function openDocumentPip() {
    const win = await window.documentPictureInPicture.requestWindow({ width: 306, height: 198 });
    state.pomo.pipWindow = win;
    const doc = win.document;
    doc.title = "Focus Timer — Command Center";
    const fontLinks = Array.from(document.querySelectorAll('head link[href*="fonts.g"]'))
      .map((el) => el.outerHTML)
      .join("\n");
    doc.head.innerHTML = `${fontLinks}<style>
      * { box-sizing: border-box; }
      html, body {
        margin: 0;
        padding: 0;
        height: 100%;
        background: var(--bg);
        color: var(--text);
        font-family: var(--font-sans);
        -webkit-font-smoothing: antialiased;
      }
      .pip-shell {
        height: 100%;
        padding: 10px 14px 12px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: space-between;
        background: var(--surface);
      }
      .pip-mode-toggle {
        display: inline-flex;
        background: var(--surface-2);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 2px;
        gap: 2px;
      }
      .pip-mode-btn {
        border: none;
        background: transparent;
        color: var(--text-muted);
        font-size: 11px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 6px;
        cursor: pointer;
        font-family: inherit;
      }
      .pip-mode-btn:hover { color: var(--text); }
      .pip-mode-btn.active[data-pip-mode="focus"] {
        background: var(--mode-accent-soft, var(--accent-soft));
        color: var(--mode-accent, var(--accent));
      }
      .pip-mode-btn.active[data-pip-mode="break"] {
        background: var(--green-soft, rgba(16, 185, 129, 0.14));
        color: var(--green, #10b981);
      }
      .pip-badge {
        font-family: var(--pomo-meta-font);
        font-size: 11px;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        max-width: 100%;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .pip-time {
        font-family: var(--pomo-num-font);
        font-variant-numeric: lining-nums tabular-nums;
        font-size: 36px;
        font-weight: var(--pomo-display-weight);
        letter-spacing: var(--pomo-display-tracking);
        line-height: 1.05;
      }
      .pip-track {
        width: 100%;
        height: 5px;
        border-radius: 999px;
        background: var(--surface-2);
        border: 1px solid var(--border);
        overflow: hidden;
      }
      .pip-fill {
        height: 100%;
        width: 0%;
        background: var(--accent);
        transition: width 0.35s linear;
      }
      .pip-actions {
        display: flex;
        gap: 8px;
        width: 100%;
        justify-content: center;
      }
      button {
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 5px 14px;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
        font-family: inherit;
      }
      button.primary {
        background: var(--accent);
        color: #fff;
        border-color: transparent;
      }
      button.ghost {
        background: var(--surface-2);
        color: var(--text-muted);
      }
      button:disabled { opacity: 0.45; cursor: not-allowed; }
    </style>`;
    doc.body.innerHTML = `
      <div class="pip-shell">
        <div class="pip-mode-toggle" role="group" aria-label="Timer Mode">
          <button type="button" class="pip-mode-btn active" data-pip-mode="focus" id="pip-mode-focus">Focus</button>
          <button type="button" class="pip-mode-btn" data-pip-mode="break" id="pip-mode-break">Break</button>
        </div>
        <div class="pip-badge" id="pip-badge">Focus</div>
        <div class="pip-time" id="pip-time">25:00</div>
        <div class="pip-track"><div class="pip-fill" id="pip-fill"></div></div>
        <div class="pip-actions">
          <button type="button" class="primary" id="pip-toggle-btn">Start</button>
          <button type="button" class="ghost" id="pip-reset-btn">Reset</button>
        </div>
      </div>`;

    doc.getElementById("pip-mode-focus").addEventListener("click", () => switchPomoMode("focus"));
    doc.getElementById("pip-mode-break").addEventListener("click", () => switchPomoMode("break"));
    doc.getElementById("pip-toggle-btn").addEventListener("click", togglePomo);
    doc.getElementById("pip-reset-btn").addEventListener("click", () => resetPomo(false, true));
    win.addEventListener("pagehide", () => {
      state.pomo.pipWindow = null;
      updatePomoPip();
    });
    renderDocPipContent();
    updatePomoPip();
  }

  async function openCanvasPip() {
    const canvas = document.createElement("canvas");
    canvas.width = 560;
    canvas.height = 280;
    state.pomo.pipCanvas = canvas;
    renderCanvasPipFrame();

    const video = document.createElement("video");
    video.muted = true;
    video.playsInline = true;
    video.style.cssText = "position:fixed;width:1px;height:1px;opacity:0;pointer-events:none;bottom:0;right:0;";
    document.body.appendChild(video);
    state.pomo.pipVideo = video;

    video.srcObject = canvas.captureStream(2);
    video.addEventListener("leavepictureinpicture", cleanupCanvasPip, { once: true });
    await video.play();
    await video.requestPictureInPicture();

    try {
      if ("mediaSession" in navigator) {
        navigator.mediaSession.setActionHandler("play", () => {
          if (state.pomo.phase !== "running") startPomo();
        });
        navigator.mediaSession.setActionHandler("pause", () => {
          if (state.pomo.phase === "running") pausePomo();
        });
      }
    } catch {
      // MediaSession unavailable
    }
    updatePomoPip();
  }

  async function togglePomoPip() {
    if (isPomoPipOpen()) {
      await closePomoPip();
      return;
    }
    if (window.pywebview?.api?.open_pip) {
      const payload = buildPomoPipPayload();
      state.pomo.lastPipPayloadJson = JSON.stringify(payload);
      await window.pywebview.api.open_pip(payload);
      state.pomo.desktopPipOpen = true;
      updatePomoPip();
      return;
    }
    if ("documentPictureInPicture" in window) {
      try {
        await openDocumentPip();
        return;
      } catch {
        // Fall through to canvas PiP
      }
    }
    if (document.pictureInPictureEnabled && typeof HTMLCanvasElement.prototype.captureStream === "function") {
      try {
        await openCanvasPip();
        return;
      } catch (err) {
        cleanupCanvasPip();
        toast(`PiP unavailable: ${err.message}`);
        return;
      }
    }
    toast("Picture-in-Picture is not supported in this browser");
  }

  function initPomoPipSupport() {
    const btns = document.querySelectorAll(".pomo-pip-btn");
    if (!btns.length) return;
    const supported =
      Boolean(window.pywebview?.api?.open_pip) ||
      "documentPictureInPicture" in window ||
      (document.pictureInPictureEnabled && typeof HTMLCanvasElement.prototype.captureStream === "function");
    btns.forEach((btn) => btn.classList.toggle("hidden", !supported));
  }

  let lastModalOpener = null;

  function setSidebarOpen(open) {
    const sb = document.getElementById("sidebar");
    const bd = document.getElementById("sidebar-backdrop");
    const btn = document.getElementById("mobile-menu-btn");
    if (sb) sb.classList.toggle("open", open);
    if (bd) bd.classList.toggle("hidden", !open);
    if (btn) btn.setAttribute("aria-expanded", String(Boolean(open)));
  }

  function getFocusableInModal(modal) {
    return Array.from(
      modal.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    ).filter((el) => el.offsetParent !== null || el === document.activeElement);
  }

  function openModalEl(modal, focusEl = null) {
    if (!modal) return;
    if (modal.classList.contains("hidden")) {
      lastModalOpener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    }
    modal.classList.remove("hidden");
    const target = focusEl || getFocusableInModal(modal)[0];
    if (target && typeof target.focus === "function") target.focus();
  }

  function closeModalEl(modal) {
    if (!modal || modal.classList.contains("hidden")) return;
    modal.classList.add("hidden");
    if (modal.id === "palette-modal") state.paletteOpen = false;
    if (lastModalOpener && typeof lastModalOpener.focus === "function" && lastModalOpener.isConnected) {
      lastModalOpener.focus();
    }
    lastModalOpener = null;
  }

  function closeAllModals() {
    state.paletteOpen = false;
    let closedAny = false;
    document.querySelectorAll(".modal-backdrop:not(.hidden)").forEach((m) => {
      m.classList.add("hidden");
      closedAny = true;
    });
    if (closedAny && lastModalOpener && typeof lastModalOpener.focus === "function" && lastModalOpener.isConnected) {
      lastModalOpener.focus();
    }
    lastModalOpener = null;
  }

  // Command Palette
  function openPalette() {
    state.paletteOpen = true;
    const inp = document.getElementById("palette-input");
    if (inp) inp.value = "";
    openModalEl(document.getElementById("palette-modal"), inp);
    updatePaletteResults("");
  }

  function closePalette() {
    closeModalEl(document.getElementById("palette-modal"));
  }

  function updatePaletteResults(query) {
    const q = query.trim().toLowerCase();
    const d = state.data || {};
    const items = [];

    const navCmds = [
      { type: "view", title: "Go to Morning Brief", subtitle: "Overview", action: () => switchView("overview") },
      { type: "view", title: "Go to Inbox & Classroom", subtitle: "Email triage", action: () => switchView("inbox") },
      { type: "view", title: "Go to Schedule & Exams", subtitle: "Calendar & countdowns", action: () => switchView("schedule") },
      { type: "view", title: "Go to Study Library — Drive Files", subtitle: "New & watched files", action: () => switchView("drive") },
      { type: "view", title: "Go to Study Library — Med Studio", subtitle: "Local PDFs & transes", action: () => switchView("studio") },
      { type: "view", title: "Go to Focus & Goals", subtitle: "Pomodoro, goals & analytics", action: () => switchView("focus") },
      { type: "view", title: "Go to YL3 Subject Hub", subtitle: "Cross-source subject dossier", action: () => switchView("subjects") },
      {
        type: "sound",
        title: state.soundLevel === "off" ? "Sound: Unmute Effects" : "Sound: Mute Effects",
        subtitle: `Current: ${state.soundLevel} (${activeSoundProfile().label})`,
        action: () => {
          const next = state.soundLevel === "off" ? "normal" : "off";
          setSoundLevel(next, true);
          toast(next === "off" ? "Sound effects muted" : "Sound effects enabled");
        },
      },
      ...THEMES.map((t) => ({
        type: "theme",
        title: `Theme: ${t.label}`,
        subtitle: `${t.mode} · ${t.fontHint}`,
        action: () => {
          applyTheme(t.id);
          playSound("theme-preview");
          toast(`Theme: ${t.label}`);
        },
      })),
    ];
    for (const c of navCmds) {
      if (!q || c.title.toLowerCase().includes(q)) items.push(c);
    }

    for (const em of d.emails || []) {
      if (isHiddenOrIrrelevant(em)) continue;
      if (q && !`${em.subject} ${em.sender_name} ${em.subject_tag}`.toLowerCase().includes(q)) continue;
      items.push({ type: "email", title: em.subject, subtitle: `${em.sender_name} · ${em.subject_tag}`, url: em.gmail_url });
      if (items.length >= 16) break;
    }
    for (const ev of d.events || []) {
      if (isHiddenOrIrrelevant(ev)) continue;
      if (q && !`${ev.title} ${ev.subject_tag}`.toLowerCase().includes(q)) continue;
      items.push({ type: "event", title: ev.title, subtitle: `${formatEventWhen(ev)} · ${ev.subject_tag}`, url: ev.html_link });
      if (items.length >= 20) break;
    }
    for (const df of d.drive_files || []) {
      if (isHiddenOrIrrelevant(df)) continue;
      if (q && !`${df.name} ${df.subject_tag} ${df.source_label}`.toLowerCase().includes(q)) continue;
      items.push({ type: "drive", title: df.name, subtitle: `${df.file_kind} · ${df.subject_tag}`, url: df.web_url });
      if (items.length >= 24) break;
    }
    for (const st of d.studio_artifacts || []) {
      if (isHiddenOrIrrelevant(st)) continue;
      if (q && !`${st.title} ${st.subject_tag}`.toLowerCase().includes(q)) continue;
      items.push({ type: "studio", title: st.title, subtitle: `${st.kind} · ${st.subject_tag}`, url: IS_SNAPSHOT ? st.drive_url : `/api/local-file/${encodeURIComponent(st.id)}` });
      if (items.length >= 28) break;
    }

    state.paletteItems = items.slice(0, 14);
    state.paletteIndex = 0;
    renderPaletteList();
  }

  function renderPaletteList() {
    const el = document.getElementById("palette-results");
    if (!state.paletteItems.length) {
      el.innerHTML = `<div class="empty-state">No matching items.</div>`;
      return;
    }
    el.innerHTML = state.paletteItems
      .map(
        (it, idx) => `
        <div class="palette-item ${idx === state.paletteIndex ? "selected" : ""}" data-pidx="${idx}">
          <div style="min-width:0">
            <div class="item-title" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${escapeHtml(it.title)}</div>
            <div class="item-sender">${escapeHtml(it.subtitle || "")}</div>
          </div>
          <span class="chip acct">${escapeHtml(it.type)}</span>
        </div>`
      )
      .join("");
  }

  function executePaletteItem(item) {
    if (!item) return;
    closePalette();
    if (item.action) {
      item.action();
    } else if (item.url && item.url !== "#") {
      window.open(safeUrl(item.url), "_blank", "noopener");
    }
  }

  function bindEvents() {
    // Sound & Theme init + pickers
    loadSoundPrefs();
    const savedTheme = localStorage.getItem("vince_cc_theme") || "obsidian";
    applyTheme(savedTheme, false);
    updateSoundUI();

    const unlockAudio = () => {
      if (state.soundLevel === "off" && state.ambient.mode === "off" && !state.ambient.clock) return;
      if (!soundEngine.ctx || soundEngine.ctx.state !== "running") {
        ensureAudioCtx();
      }
    };
    document.addEventListener("pointerdown", unlockAudio, { passive: true, capture: true });
    document.addEventListener("keydown", unlockAudio, { passive: true, capture: true });

    const appearanceBtn = document.getElementById("appearance-picker-btn");
    const appearanceMenu = document.getElementById("appearance-menu");
    const soundMenu = document.getElementById("sound-menu");
    const themeMenu = document.getElementById("theme-menu");
    const quickAddBtn = document.getElementById("quick-add-btn");
    const quickAddMenu = document.getElementById("quick-add-menu");

    function closeQuickAddMenu() {
      if (!quickAddMenu) return;
      quickAddMenu.classList.add("hidden");
      quickAddBtn?.setAttribute("aria-expanded", "false");
    }

    function closeAppearanceMenu() {
      if (!appearanceMenu) return;
      appearanceMenu.classList.add("hidden");
      appearanceBtn?.setAttribute("aria-expanded", "false");
    }

    quickAddBtn?.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = quickAddMenu.classList.contains("hidden");
      closeAppearanceMenu();
      quickAddMenu.classList.toggle("hidden", !willOpen);
      quickAddBtn.setAttribute("aria-expanded", String(willOpen));
    });
    quickAddMenu?.addEventListener("click", (e) => {
      if (e.target.closest(".quick-add-item")) closeQuickAddMenu();
    });

    appearanceBtn?.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = appearanceMenu.classList.contains("hidden");
      closeQuickAddMenu();
      appearanceMenu.classList.toggle("hidden", !willOpen);
      appearanceBtn.setAttribute("aria-expanded", String(willOpen));
    });
    soundMenu?.addEventListener("click", (e) => {
      const lv = e.target.closest("[data-set-sound]");
      if (lv) {
        setSoundLevel(lv.dataset.setSound, true);
        return;
      }
      if (e.target.closest("#sound-test-btn")) {
        playSound("theme-preview");
      }
      if (e.target.closest("#sound-timer-test-btn")) {
        playSound("timer-complete");
      }
    });

    themeMenu?.addEventListener("click", (e) => {
      const opt = e.target.closest("[data-set-theme]");
      if (!opt) return;
      const tid = opt.dataset.setTheme;
      applyTheme(tid);
      playSound("theme-preview");
      closeAppearanceMenu();
    });
    document.addEventListener("click", (e) => {
      if (!e.target.closest("#quick-add-wrap")) closeQuickAddMenu();
      if (!e.target.closest("#appearance-picker-wrap")) closeAppearanceMenu();
    });

    document.getElementById("mobile-menu-btn")?.addEventListener("click", () => {
      const sb = document.getElementById("sidebar");
      setSidebarOpen(!sb?.classList.contains("open"));
    });
    document.getElementById("sidebar-backdrop")?.addEventListener("click", () => setSidebarOpen(false));

    // Global delegated clicks
    document.addEventListener("click", async (e) => {
      const navBtn = e.target.closest(".nav-item[data-view]");
      if (navBtn) return switchView(navBtn.dataset.view);

      const libTabBtn = e.target.closest(".library-tab[data-lib-tab]");
      if (libTabBtn) return switchLibraryTab(libTabBtn.dataset.libTab);

      const stFilterPill = e.target.closest("#studio-filter-pills .pill[data-stfilter]");
      if (stFilterPill) {
        state.studioFilter = stFilterPill.dataset.stfilter;
        document.querySelectorAll("#studio-filter-pills .pill").forEach((p) => p.classList.toggle("active", p === stFilterPill));
        renderStudioAndFocus();
        return;
      }

      const jumpEl = e.target.closest("[data-jump]");
      if (jumpEl) return switchView(jumpEl.dataset.jump);

      const subjJump = e.target.closest("[data-subj-jump]");
      if (subjJump) {
        state.selectedSubject = subjJump.dataset.subjJump;
        switchView("subjects");
        renderSubjects();
        return;
      }

      const selSubj = e.target.closest("[data-select-subj]");
      if (selSubj) {
        state.selectedSubject = selSubj.dataset.selectSubj;
        renderSubjects();
        return;
      }

      const acctBtn = e.target.closest(".seg-btn[data-account]");
      if (acctBtn) {
        state.accountFilter = acctBtn.dataset.account;
        document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b === acctBtn));
        renderAll();
        return;
      }

      const inboxPill = e.target.closest("#inbox-filter-pills .pill");
      if (inboxPill) {
        state.inboxFilter = inboxPill.dataset.filter;
        document.querySelectorAll("#inbox-filter-pills .pill").forEach((p) => p.classList.toggle("active", p === inboxPill));
        renderInbox();
        return;
      }

      const evPill = e.target.closest("#schedule-filter-pills .pill");
      if (evPill) {
        state.scheduleFilter = evPill.dataset.evfilter;
        document.querySelectorAll("#schedule-filter-pills .pill").forEach((p) => p.classList.toggle("active", p === evPill));
        renderSchedule();
        return;
      }

      const drPill = e.target.closest("#drive-filter-pills .pill");
      if (drPill) {
        state.driveFilter = drPill.dataset.dfilter;
        document.querySelectorAll("#drive-filter-pills .pill").forEach((p) => p.classList.toggle("active", p === drPill));
        renderDrive();
        return;
      }

      if (e.target.classList.contains("select-check")) {
        const card = e.target.closest("[data-item-id]");
        if (!card) return;
        const itemType = card.dataset.itemType;
        const itemId = card.dataset.itemId;
        const checked = e.target.checked;

        if (e.shiftKey && state.lastSelectedKey) {
          const scope = card.parentElement;
          const allBoxes = Array.from(scope.querySelectorAll(".select-check"));
          const idxCurr = allBoxes.indexOf(e.target);
          const prevEl = scope.querySelector(
            `[data-item-type="${CSS.escape(state.lastSelectedKey.split(":")[0])}"][data-item-id="${CSS.escape(state.lastSelectedKey.split(":").slice(1).join(":"))}"] .select-check`
          );
          const idxPrev = prevEl ? allBoxes.indexOf(prevEl) : -1;
          if (idxPrev !== -1 && idxCurr !== -1) {
            const [lo, hi] = [Math.min(idxPrev, idxCurr), Math.max(idxPrev, idxCurr)];
            for (let i = lo; i <= hi; i++) {
              allBoxes[i].checked = checked;
              const c = allBoxes[i].closest("[data-item-id]");
              if (c) toggleSelection(c.dataset.itemType, c.dataset.itemId, checked, c);
            }
            return;
          }
        }
        toggleSelection(itemType, itemId, checked, card);
        return;
      }

      const bulkBtn = e.target.closest("[data-bulk]");
      if (bulkBtn) {
        await runBulkAction(bulkBtn.dataset.bulk);
        return;
      }
      if (e.target.id === "bulk-clear-btn") {
        clearSelection();
        return;
      }
      if (e.target.id === "btn-inbox-select-all") return selectAllInContainer("inbox-list");
      if (e.target.id === "btn-drive-select-all") return selectAllInContainer("drive-list");
      if (e.target.id === "btn-studio-select-all") return selectAllInContainer("studio-list");

      const actBtn = e.target.closest("[data-act]");
      if (actBtn) {
        const card = actBtn.closest("[data-item-id]");
        if (!card) return;
        const itemType = card.dataset.itemType;
        const itemId = card.dataset.itemId;
        const listMap = { email: "emails", drive: "drive_files", studio: "studio_artifacts" };
        const item = (state.data[listMap[itemType]] || []).find((x) => x.id === itemId);
        const tr = item?.triage || {};
        const act = actBtn.dataset.act;
        if (act === "pin") {
          playSound("triage");
          await sendTriage(itemType, itemId, { pinned: !tr.pinned });
        } else if (act === "done") {
          const nextDone = !tr.done;
          playSound("triage");
          const res = await sendTriage(itemType, itemId, { done: nextDone, clear_snooze: true });
          if (res?.ok) {
            const prev = res.prevTriage || {};
            toast(nextDone ? "Marked done" : "Reopened", {
              actionLabel: "Undo",
              onAction: () => {
                playSound("task-undo");
                void sendTriage(itemType, itemId, {
                  done: Boolean(prev.done),
                  snoozed_until: prev.snoozed_until || "",
                  clear_snooze: !prev.snoozed_until,
                });
              },
            });
          }
        } else if (act === "irrelevant") {
          const nextIrr = !tr.irrelevant;
          playSound(nextIrr ? "delete" : "triage");
          const res = await sendTriage(itemType, itemId, { irrelevant: nextIrr, done: false });
          if (res?.ok) {
            const prev = res.prevTriage || {};
            toast(nextIrr ? "Marked as irrelevant" : "Restored to active feed", {
              actionLabel: "Undo",
              onAction: () => {
                playSound("task-undo");
                void sendTriage(itemType, itemId, {
                  irrelevant: Boolean(prev.irrelevant),
                  done: Boolean(prev.done),
                });
              },
            });
          }
        } else if (act === "delete") {
          await runBulkAction("delete", [{ item_type: itemType, item_id: itemId }]);
        } else if (act === "snooze-4h") {
          const until = new Date(Date.now() + 4 * 3600 * 1000).toISOString();
          playSound("triage");
          const res = await sendTriage(itemType, itemId, { snoozed_until: until });
          if (res?.ok) {
            const prev = res.prevTriage || {};
            toast("Snoozed for 4 hours", {
              actionLabel: "Undo",
              onAction: () => {
                playSound("task-undo");
                void sendTriage(itemType, itemId, {
                  snoozed_until: prev.snoozed_until || "",
                  clear_snooze: !prev.snoozed_until,
                });
              },
            });
          }
        } else if (act === "snooze-tmrw") {
          const d = new Date(Date.now() + 86400000);
          d.setHours(7, 0, 0, 0);
          playSound("triage");
          const res = await sendTriage(itemType, itemId, { snoozed_until: d.toISOString() });
          if (res?.ok) {
            const prev = res.prevTriage || {};
            toast("Snoozed until tomorrow 7:00 AM", {
              actionLabel: "Undo",
              onAction: () => {
                playSound("task-undo");
                void sendTriage(itemType, itemId, {
                  snoozed_until: prev.snoozed_until || "",
                  clear_snooze: !prev.snoozed_until,
                });
              },
            });
          }
        } else if (act === "note") {
          state.noteTarget = { itemType, itemId, label: item?.subject || item?.name || item?.title || itemId };
          document.getElementById("note-item-label").textContent = state.noteTarget.label;
          document.getElementById("m-note-text").value = tr.note || "";
          openModalEl(document.getElementById("note-modal"), document.getElementById("m-note-text"));
        } else if (act === "promote") {
          await promoteToTask(itemType, itemId);
        }
        return;
      }

      const delDl = e.target.closest("[data-del-deadline]");
      if (delDl) {
        const id = Number(delDl.dataset.delDeadline);
        if (!IS_SNAPSHOT) {
          playSound("delete");
          await apiFetch(`/api/deadlines/${id}`, { method: "DELETE" });
          await loadData();
        }
        return;
      }

      const estBtn = e.target.closest("[data-task-est]");
      if (estBtn) {
        const id = Number(estBtn.dataset.taskEst);
        const t = (state.data.tasks || []).find((x) => x.id === id);
        if (!t) return;
        const cycle = [0, 15, 30, 45, 60];
        const idx = cycle.indexOf(Number(t.est_minutes) || 0);
        const nextEst = cycle[(idx + 1) % cycle.length];
        t.est_minutes = nextEst;
        playSound("tick");
        renderOverview();
        if (IS_SNAPSHOT) {
          saveSnapshotOverrides((ov) => { ov.tasks = state.data.tasks; });
        } else {
          void apiFetch(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ est_minutes: nextEst }) });
        }
        return;
      }

      const slotBtn = e.target.closest("[data-task-slot]");
      if (slotBtn) {
        const id = Number(slotBtn.dataset.taskSlot);
        const t = (state.data.tasks || []).find((x) => x.id === id);
        const pop = document.getElementById("slot-popover");
        const inp = document.getElementById("slot-popover-input");
        if (!t || !pop || !inp) return;
        state.slotTargetTaskId = id;
        inp.value = t.scheduled_start || "09:00";
        const rect = slotBtn.getBoundingClientRect();
        pop.style.top = `${Math.min(window.innerHeight - 60, rect.bottom + 6)}px`;
        pop.style.left = `${Math.max(12, Math.min(window.innerWidth - 230, rect.left - 80))}px`;
        pop.classList.remove("hidden");
        inp.focus();
        return;
      }

      if (e.target.id === "empty-add-task-btn") {
        document.getElementById("btn-new-task")?.click();
        return;
      }

      const tlTask = e.target.closest("[data-pomo-focus-task]");
      if (tlTask) {
        selectPomoTask(tlTask.dataset.pomoFocusTask);
        switchView("focus");
        return;
      }

      const habitToggle = e.target.closest("[data-habit-toggle]");
      if (habitToggle) {
        const hid = Number(habitToggle.dataset.habitToggle);
        const h = (state.data.habits || []).find((x) => x.id === hid);
        if (!h) return;
        h.completed_today = !h.completed_today;
        h.streak_days = h.completed_today ? (h.streak_days || 0) + 1 : Math.max(0, (h.streak_days || 1) - 1);
        playSound(h.completed_today ? "task-done" : "task-undo");
        renderHabits();
        if (!IS_SNAPSHOT) {
          void apiFetch(`/api/habits/${hid}/toggle`, { method: "POST" }).then((updated) => {
            if (updated && state.data?.habits) {
              state.data.habits = state.data.habits.map((x) => (x.id === hid ? updated : x));
              renderHabits();
            }
          });
        }
        return;
      }

      const habitDel = e.target.closest("[data-habit-del]");
      if (habitDel) {
        const hid = Number(habitDel.dataset.habitDel);
        state.data.habits = (state.data.habits || []).filter((x) => x.id !== hid);
        playSound("delete");
        renderHabits();
        if (!IS_SNAPSHOT) {
          void apiFetch(`/api/habits/${hid}`, { method: "DELETE" });
        }
        return;
      }

      const taskDel = e.target.closest(".task-del");
      if (taskDel) {
        const row = taskDel.closest("[data-task-id]");
        const id = Number(row.dataset.taskId);
        const prevTasks = [...(state.data.tasks || [])];
        playSound("delete");
        state.data.tasks = prevTasks.filter((t) => t.id !== id);
        recomputeLocalCounts();
        renderAll();
        if (IS_SNAPSHOT) {
          saveSnapshotOverrides((ov) => { ov.tasks = state.data.tasks; });
        } else {
          try {
            await apiFetch(`/api/tasks/${id}`, { method: "DELETE" });
          } catch (err) {
            state.data.tasks = prevTasks;
            recomputeLocalCounts();
            renderAll();
            toast(`Could not delete task: ${err.message}`);
          }
        }
        return;
      }

      const closeBtn = e.target.closest(".close-modal");
      if (closeBtn) {
        closeModalEl(document.getElementById(closeBtn.dataset.close));
        return;
      }

      if (e.target.classList.contains("modal-backdrop")) {
        closeModalEl(e.target);
        return;
      }

      const palItem = e.target.closest(".palette-item[data-pidx]");
      if (palItem) {
        executePaletteItem(state.paletteItems[Number(palItem.dataset.pidx)]);
      }
    });

    document.addEventListener("change", async (e) => {
      if (e.target.classList.contains("task-toggle")) {
        const row = e.target.closest("[data-task-id]");
        const id = Number(row.dataset.taskId);
        const completed = e.target.checked;
        const t = (state.data.tasks || []).find((x) => x.id === id);
        const prevVal = t ? t.completed : completed ? 0 : 1;
        playSound(completed ? "task-done" : "task-undo");
        if (t) t.completed = completed ? 1 : 0;
        recomputeLocalCounts();
        renderAll();
        if (IS_SNAPSHOT) {
          saveSnapshotOverrides((ov) => { ov.tasks = state.data.tasks; });
        } else {
          try {
            await apiFetch(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ completed }) });
          } catch (err) {
            if (t) t.completed = prevVal;
            recomputeLocalCounts();
            renderAll();
            toast(`Could not update task: ${err.message}`);
          }
        }
      }
    });

    // Search inputs
    document.getElementById("inbox-search").addEventListener("input", (e) => {
      state.inboxQuery = e.target.value;
      renderInbox();
    });
    document.getElementById("drive-search").addEventListener("input", (e) => {
      state.driveQuery = e.target.value;
      renderDrive();
    });
    document.getElementById("studio-search").addEventListener("input", (e) => {
      state.studioQuery = e.target.value;
      renderStudioAndFocus();
    });

    // Quick task form
    document.getElementById("quick-task-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const inp = document.getElementById("quick-task-input");
      const title = inp.value.trim();
      if (!title) return;
      inp.value = "";
      playSound("confirm");
      await createTask({ title, subject_tag: "General", priority: "medium" });
    });

    // Modals
    document.getElementById("btn-new-task").addEventListener("click", () => {
      openModalEl(document.getElementById("task-modal"), document.getElementById("m-task-title"));
    });
    for (const btnId of ["btn-new-deadline", "btn-schedule-add-deadline"]) {
      document.getElementById(btnId).addEventListener("click", () => {
        openModalEl(document.getElementById("deadline-modal"), document.getElementById("m-dl-title"));
      });
    }

    document.getElementById("modal-task-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      playSound("confirm");
      await createTask({
        title: document.getElementById("m-task-title").value.trim(),
        subject_tag: document.getElementById("m-task-subject").value,
        priority: document.getElementById("m-task-priority").value,
        due_date: document.getElementById("m-task-due").value,
      });
      e.target.reset();
      closeModalEl(document.getElementById("task-modal"));
      toast("Task added");
    });

    document.getElementById("modal-deadline-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      if (IS_SNAPSHOT) {
        toast("Custom deadlines require the local server");
        return;
      }
      const rawDt = document.getElementById("m-dl-dt").value;
      const iso = rawDt.length === 16 ? `${rawDt}:00+08:00` : rawDt;
      playSound("confirm");
      await apiFetch("/api/deadlines", {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("m-dl-title").value.trim(),
          subject_tag: document.getElementById("m-dl-subject").value,
          kind: document.getElementById("m-dl-kind").value,
          target_iso: iso,
          notes: document.getElementById("m-dl-notes").value.trim(),
        }),
      });
      e.target.reset();
      closeModalEl(document.getElementById("deadline-modal"));
      toast("Countdown added");
      await loadData();
    });

    document.getElementById("modal-note-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!state.noteTarget) return;
      const note = document.getElementById("m-note-text").value.trim();
      playSound("confirm");
      await sendTriage(state.noteTarget.itemType, state.noteTarget.itemId, { note });
      closeModalEl(document.getElementById("note-modal"));
      toast("Note saved");
    });

    // Studio rescan
    for (const btnId of ["btn-scan-studio", "btn-studio-rescan"]) {
      document.getElementById(btnId).addEventListener("click", async () => {
        if (IS_SNAPSHOT) return toast("Rescan requires local server");
        const res = await apiFetch("/api/scan-local", { method: "POST" });
        toast(`Studio scanned: ${res.count} local files`);
        await loadData();
      });
    }

    // Pomodoro & Focus Wheel Controls (Overview + Goals Tab)
    document.querySelectorAll(".pomo-mode-btn").forEach((b) => {
      b.addEventListener("click", () => switchPomoMode(b.dataset.pomoMode));
    });
    for (const id of ["pomo-subject-select", "goals-pomo-subject-select"]) {
      document.getElementById(id)?.addEventListener("change", (e) => {
        state.pomo.subject = e.target.value || "General";
        syncPomoSubjectSelects();
        savePomoPrefs();
        renderPomoUI();
      });
    }
    for (const id of ["pomo-task-select", "goals-pomo-task-select"]) {
      document.getElementById(id)?.addEventListener("change", (e) => {
        selectPomoTask(e.target.value || "", { autoStart: false });
      });
    }
    for (const id of ["pomo-task-done-btn", "goals-pomo-task-done-btn"]) {
      document.getElementById(id)?.addEventListener("click", () => {
        void completeSelectedPomoTask();
      });
    }
    for (const id of ["pomo-start-btn", "goals-pomo-start-btn"]) {
      document.getElementById(id)?.addEventListener("click", togglePomo);
    }
    for (const id of ["pomo-reset-btn", "goals-pomo-reset-btn"]) {
      document.getElementById(id)?.addEventListener("click", () => resetPomo(true, true));
    }
    const handlePomoLog = async () => {
      const p = state.pomo;
      if (p.mode === "break") return toast("Switch to Focus mode to log study minutes");
      if (p.phase === "idle") {
        playSound("confirm");
        await logFocusSession(p.minutes, inferFocusModeTag(p.minutes));
        return;
      }
      const elapsedSec = Math.max(0, p.sessionTotalSeconds - p.secondsLeft);
      if (elapsedSec < 60) {
        return toast("Focus for at least 1 minute to log elapsed time (or Reset to log full block)");
      }
      const loggedMin = Math.min(240, Math.max(1, Math.round(elapsedSec / 60)));
      resetPomo(false, false);
      playSound("confirm");
      await logFocusSession(loggedMin, inferFocusModeTag(loggedMin));
    };
    for (const id of ["pomo-log-btn", "goals-pomo-log-btn"]) {
      document.getElementById(id)?.addEventListener("click", () => {
        void handlePomoLog();
      });
    }
    document.querySelectorAll(".pomo-pip-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        void togglePomoPip();
      });
    });
    document.querySelectorAll(".goals-pomo-preset").forEach((btn) => {
      btn.addEventListener("click", () => {
        setActivePomoMinutes(btn.dataset.pomoMin);
      });
    });
    document.querySelectorAll(".pomo-break-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        setActivePomoMinutes(btn.dataset.breakMin);
      });
    });
    document.getElementById("goals-pomo-dec")?.addEventListener("click", (e) => {
      const isBreak = state.pomo.mode === "break";
      const step = e.shiftKey ? (isBreak ? 5 : 1) : isBreak ? 1 : 5;
      const curr = isBreak ? state.pomo.breakMinutes : state.pomo.focusMinutes;
      setActivePomoMinutes(curr - step);
    });
    document.getElementById("goals-pomo-inc")?.addEventListener("click", (e) => {
      const isBreak = state.pomo.mode === "break";
      const step = e.shiftKey ? (isBreak ? 5 : 1) : isBreak ? 1 : 5;
      const curr = isBreak ? state.pomo.breakMinutes : state.pomo.focusMinutes;
      setActivePomoMinutes(curr + step);
    });
    const pomoMinInput = document.getElementById("goals-pomo-min-input");
    pomoMinInput?.addEventListener("change", (e) => {
      setActivePomoMinutes(e.target.value);
    });
    pomoMinInput?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        setActivePomoMinutes(e.target.value);
        pomoMinInput.blur();
      }
    });
    loadAmbientPrefs();
    document.getElementById("pomo-autocycle-btn")?.addEventListener("click", () => {
      state.pomo.autoCycle = !state.pomo.autoCycle;
      savePomoPrefs();
      playSound("tick");
      renderPomoUI();
      toast(state.pomo.autoCycle ? "Auto-Cycle enabled" : "Auto-Cycle off");
    });
    document.getElementById("pomo-flow-btn")?.addEventListener("click", () => {
      state.pomo.flowMode = !state.pomo.flowMode;
      savePomoPrefs();
      playSound("tick");
      renderPomoUI();
      toast(state.pomo.flowMode ? "Overtime Flow enabled" : "Overtime Flow off");
    });
    document.getElementById("pomo-longbreak-btn")?.addEventListener("click", () => {
      const opts = [15, 20, 30];
      const idx = opts.indexOf(state.pomo.longBreakMinutes);
      state.pomo.longBreakMinutes = opts[(idx + 1) % opts.length];
      savePomoPrefs();
      playSound("tick");
      renderPomoUI();
    });
    document.querySelectorAll(".pomo-ambient-btn[data-ambient]").forEach((btn) => {
      btn.addEventListener("click", () => {
        setAmbientMode(btn.dataset.ambient);
      });
    });
    document.getElementById("pomo-clock-btn")?.addEventListener("click", () => {
      setClockAmbient(!state.ambient.clock);
    });
    document.getElementById("clock-style-select")?.addEventListener("change", (e) => {
      setClockStyle(e.target.value);
    });
    document.getElementById("pomo-chime-btn")?.addEventListener("click", () => {
      cycleClockChime();
    });
    document.getElementById("ambient-volume")?.addEventListener("input", (e) => {
      state.ambient.volume = Math.max(0, Math.min(1, Number(e.target.value) / 100));
      saveAmbientPrefs();
      if (soundEngine.ctx) {
        if (ambientEngine.masterGain) {
          ambientEngine.masterGain.gain.setTargetAtTime(ambientTargetGain(), soundEngine.ctx.currentTime, 0.05);
        }
        if (ambientEngine.clockGain) {
          ambientEngine.clockGain.gain.setTargetAtTime(clockTargetGain(), soundEngine.ctx.currentTime, 0.05);
        }
      }
    });
    document.getElementById("btn-add-habit")?.addEventListener("click", () => {
      if (IS_SNAPSHOT) return toast("Adding habits requires the local server");
      const form = document.getElementById("habit-inline-form");
      const inp = document.getElementById("habit-inline-name");
      if (!form || !inp) return;
      form.classList.toggle("hidden");
      if (!form.classList.contains("hidden")) {
        inp.value = "";
        inp.focus();
      }
    });
    document.getElementById("habit-inline-cancel")?.addEventListener("click", () => {
      document.getElementById("habit-inline-form")?.classList.add("hidden");
    });
    document.getElementById("habit-inline-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const form = e.currentTarget;
      const inp = document.getElementById("habit-inline-name");
      const name = inp?.value.trim();
      if (!name) return;
      const created = await apiFetch("/api/habits", {
        method: "POST",
        body: JSON.stringify({ name, icon: "✓" }),
      });
      state.data.habits = [...(state.data.habits || []), created];
      form.classList.add("hidden");
      if (inp) inp.value = "";
      playSound("confirm");
      renderHabits();
    });

    const saveSlotPopover = (val) => {
      const id = state.slotTargetTaskId;
      const pop = document.getElementById("slot-popover");
      pop?.classList.add("hidden");
      if (!id) return;
      const t = (state.data.tasks || []).find((x) => x.id === id);
      if (!t) return;
      t.scheduled_start = val;
      playSound("confirm");
      renderOverview();
      if (IS_SNAPSHOT) {
        saveSnapshotOverrides((ov) => { ov.tasks = state.data.tasks; });
      } else {
        void apiFetch(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ scheduled_start: val }) });
      }
    };
    document.getElementById("slot-popover-save")?.addEventListener("click", () => {
      const val = document.getElementById("slot-popover-input")?.value || "";
      saveSlotPopover(val);
    });
    document.getElementById("slot-popover-clear")?.addEventListener("click", () => {
      saveSlotPopover("");
    });
    document.getElementById("pomo-compact-start-btn")?.addEventListener("click", togglePomo);
    document.getElementById("pomo-dock-toggle-btn")?.addEventListener("click", (e) => {
      const body = document.getElementById("pomo-dock-body");
      const btn = e.currentTarget;
      if (!body) return;
      const collapsed = body.classList.toggle("collapsed");
      btn.setAttribute("aria-expanded", String(!collapsed));
      btn.textContent = collapsed ? "Adjust ▾" : "Hide ▴";
      if (!collapsed && state.pomo.phase === "idle") {
        requestAnimationFrame(() => syncWheelsToMinutes(state.pomo.minutes, false));
      }
    });
    document.getElementById("btn-daily-ritual")?.addEventListener("click", () => openRitualModal());
    document.getElementById("ritual-intention-pill")?.addEventListener("click", () => openRitualModal("morning"));
    document.querySelectorAll(".ritual-tab[data-ritual-tab]").forEach((btn) => {
      btn.addEventListener("click", () => openRitualModal(btn.dataset.ritualTab));
    });
    document.querySelectorAll(".ritual-target-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.ritualTargetMin = Number(btn.dataset.targetMin) || 120;
        document.querySelectorAll(".ritual-target-btn").forEach((b) => b.classList.toggle("active", b === btn));
      });
    });
    document.getElementById("ritual-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (state.ritualTab === "history") return;
      const kind = state.ritualTab === "evening" ? "evening" : "morning";
      const intention = document.getElementById("ritual-intention-input")?.value.trim() || "";
      const winNote = document.getElementById("ritual-win-input")?.value.trim() || "";
      const saveBtn = document.getElementById("ritual-save-btn");
      if (saveBtn) saveBtn.disabled = true;
      try {
        if (IS_SNAPSHOT) {
          const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Manila" });
          state.data.rituals = state.data.rituals || { date: todayStr, history: [] };
          state.data.rituals[kind] = { day: todayStr, kind, intention, study_target_min: state.ritualTargetMin, win_note: winNote };
          const hist = Array.isArray(state.data.rituals.history) ? state.data.rituals.history : [];
          let todayEntry = hist.find((h) => h.date === todayStr);
          if (!todayEntry) {
            todayEntry = { date: todayStr, morning: null, evening: null };
            hist.unshift(todayEntry);
          }
          todayEntry[kind] = state.data.rituals[kind];
          state.data.rituals.history = hist;
        } else {
          state.data.rituals = await apiFetch("/api/rituals", {
            method: "POST",
            body: JSON.stringify({ kind, intention, study_target_min: state.ritualTargetMin, win_note: winNote }),
          });
        }
        closeModalEl(document.getElementById("ritual-modal"));
        playSound("confirm");
        renderRitualUI();
        toast(kind === "morning" ? "Morning plan saved" : "Evening shutdown logged");
      } catch (err) {
        toast(`Could not save ritual: ${err?.message || "Server error — restart Command Center"}`);
      } finally {
        if (saveBtn) saveBtn.disabled = false;
      }
    });

    document.getElementById("topbar-pomo-pill")?.addEventListener("click", () => {
      switchView("focus");
    });

    // Palette keyboard & triggers
    document.getElementById("open-palette-btn").addEventListener("click", openPalette);
    document.getElementById("palette-input").addEventListener("input", (e) => updatePaletteResults(e.target.value));

    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        state.paletteOpen ? closePalette() : openPalette();
        return;
      }
      if (e.key === "Escape") {
        closeAllModals();
        setSidebarOpen(false);
        const am = document.getElementById("appearance-menu");
        if (am) am.classList.add("hidden");
        document.getElementById("appearance-picker-btn")?.setAttribute("aria-expanded", "false");
        document.getElementById("slot-popover")?.classList.add("hidden");
        document.getElementById("habit-inline-form")?.classList.add("hidden");
        const qm = document.getElementById("quick-add-menu");
        if (qm) qm.classList.add("hidden");
        document.getElementById("quick-add-btn")?.setAttribute("aria-expanded", "false");
        if (state.selected.size) clearSelection();
        return;
      }
      if (e.key === "Tab") {
        const activeModal = document.querySelector(".modal-backdrop:not(.hidden)");
        if (activeModal) {
          const focusables = getFocusableInModal(activeModal);
          if (focusables.length) {
            const first = focusables[0];
            const last = focusables[focusables.length - 1];
            if (e.shiftKey && (document.activeElement === first || !activeModal.contains(document.activeElement))) {
              e.preventDefault();
              last.focus();
            } else if (!e.shiftKey && (document.activeElement === last || !activeModal.contains(document.activeElement))) {
              e.preventDefault();
              first.focus();
            }
          }
          return;
        }
      }
      if ((e.key === "Enter" || e.key === " ") && e.target?.matches?.(".timeline-row.is-task[data-pomo-focus-task]")) {
        e.preventDefault();
        selectPomoTask(e.target.dataset.pomoFocusTask);
        switchView("focus");
        return;
      }
      if (state.paletteOpen) {
        if (e.key === "ArrowDown") {
          e.preventDefault();
          state.paletteIndex = Math.min(state.paletteItems.length - 1, state.paletteIndex + 1);
          renderPaletteList();
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          state.paletteIndex = Math.max(0, state.paletteIndex - 1);
          renderPaletteList();
        } else if (e.key === "Enter") {
          e.preventDefault();
          executePaletteItem(state.paletteItems[state.paletteIndex]);
        }
        return;
      }
      const isTyping =
        e.target &&
        (e.target.tagName === "INPUT" ||
          e.target.tagName === "TEXTAREA" ||
          e.target.tagName === "SELECT" ||
          e.target.isContentEditable);
      const anyModalOpen = Boolean(document.querySelector(".modal-backdrop:not(.hidden)"));
      if (!isTyping && !anyModalOpen && !e.ctrlKey && !e.metaKey && !e.altKey) {
        const viewByKey = { 1: "overview", 2: "inbox", 3: "schedule", 4: "library", 5: "focus" };
        if (viewByKey[e.key]) {
          e.preventDefault();
          switchView(viewByKey[e.key]);
          return;
        }
        if (e.key === "/") {
          e.preventDefault();
          if (state.view === "inbox") document.getElementById("inbox-search")?.focus();
          else if (state.view === "library") {
            const targetId = state.libraryTab === "studio" ? "studio-search" : "drive-search";
            document.getElementById(targetId)?.focus();
          } else {
            openPalette();
          }
          return;
        }
        if (e.key === "n") {
          e.preventDefault();
          document.getElementById("btn-new-task")?.click();
          return;
        }
        if (e.key === "N" && e.shiftKey) {
          e.preventDefault();
          document.getElementById("btn-new-deadline")?.click();
          return;
        }
        if ((e.key === "[" || e.key === "]") && state.view === "library") {
          e.preventDefault();
          switchLibraryTab(e.key === "[" ? "drive" : "studio");
          return;
        }
        if (e.key === "r") {
          e.preventDefault();
          void refreshDashboardData();
          return;
        }
        if (e.key === "d") {
          e.preventDefault();
          openRitualModal();
        }
      }
    });
  }

  function setupAutoHideScrollbar() {
    const root = document.documentElement;
    let hideTimer = null;
    let nearEdge = false;

    function scheduleHide() {
      if (hideTimer) clearTimeout(hideTimer);
      hideTimer = setTimeout(() => {
        if (!nearEdge) root.classList.remove("is-scrolling");
      }, 900);
    }

    function reveal() {
      root.classList.add("is-scrolling");
      scheduleHide();
    }

    window.addEventListener("scroll", reveal, { passive: true });
    window.addEventListener(
      "pointermove",
      (e) => {
        const scrollable = root.scrollHeight > window.innerHeight + 2;
        const atRightEdge = scrollable && window.innerWidth - e.clientX <= 20;
        if (atRightEdge) {
          nearEdge = true;
          root.classList.add("is-scrolling");
          if (hideTimer) clearTimeout(hideTimer);
        } else if (nearEdge) {
          nearEdge = false;
          scheduleHide();
        }
      },
      { passive: true },
    );
    document.addEventListener("pointerleave", () => {
      nearEdge = false;
      scheduleHide();
    });
  }

  function initDesktopShell() {
    let activated = false;
    function activate() {
      if (activated || !window.pywebview?.api) return;
      activated = true;
      document.documentElement.classList.add("is-desktop-shell");
      const bar = document.getElementById("desktop-titlebar");
      if (bar) bar.classList.remove("hidden");
      const handles = document.getElementById("win-resize-handles");
      if (handles) handles.classList.remove("hidden");

      const minBtn = document.getElementById("win-btn-min");
      const maxBtn = document.getElementById("win-btn-max");
      const closeBtn = document.getElementById("win-btn-close");
      const dragEl = document.getElementById("desktop-titlebar-drag");

      minBtn?.addEventListener("click", () => window.pywebview.api.minimize());
      const doToggleMax = async () => {
        const isMax = await window.pywebview.api.toggle_maximize();
        document.documentElement.classList.toggle("is-maximized", Boolean(isMax));
        if (maxBtn) {
          maxBtn.title = isMax ? "Restore" : "Maximize";
          maxBtn.setAttribute("aria-label", isMax ? "Restore" : "Maximize");
          maxBtn.innerHTML = isMax
            ? `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="8" width="12" height="12" rx="1"/><path d="M8 8V5a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1h-3"/></svg>`
            : `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="5" width="14" height="14" rx="1"/></svg>`;
        }
      };
      maxBtn?.addEventListener("click", doToggleMax);
      dragEl?.addEventListener("dblclick", doToggleMax);
      closeBtn?.addEventListener("click", () => window.pywebview.api.close());

      handles?.addEventListener("mousedown", (e) => {
        if (e.button !== 0) return;
        const handle = e.target.closest("[data-resize]");
        if (!handle) return;
        e.preventDefault();
        window.pywebview.api.start_resize(handle.dataset.resize);
      });

      initPomoPipSupport();
      window.__onDesktopPipClosed = () => {
        state.pomo.desktopPipOpen = false;
        state.pomo.lastPipPayloadJson = "";
        updatePomoPip();
      };
      window.__handlePipAction = (action, value) => {
        if (action === "toggle") togglePomo();
        else if (action === "reset") resetPomo(false, true);
        else if (action === "mode") switchPomoMode(value);
      };

      document.addEventListener("click", (e) => {
        const anchor = e.target.closest('a[target="_blank"][href]');
        if (!anchor) return;
        const rawHref = anchor.getAttribute("href");
        if (!rawHref || rawHref === "#") return;
        try {
          const resolved = new URL(rawHref, window.location.origin).href;
          if (resolved.startsWith("http://") || resolved.startsWith("https://")) {
            e.preventDefault();
            window.pywebview.api.open_external(resolved);
          }
        } catch {}
      });
    }
    activate();
    window.addEventListener("pywebviewready", activate);
  }

  document.addEventListener("DOMContentLoaded", () => {
    initDesktopShell();
    loadPomoPrefs();
    initPomoWheels();
    initPomoPipSupport();
    bindEvents();
    setupAutoHideScrollbar();
    updateClock();
    setInterval(updateClock, 1000);
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) updateClock();
    });
    const syncRefreshBtn = document.getElementById("btn-sync-refresh");
    if (syncRefreshBtn) {
      if (IS_SNAPSHOT) syncRefreshBtn.classList.add("hidden");
      else syncRefreshBtn.addEventListener("click", () => void refreshDashboardData());
    }
    window.addEventListener("hashchange", () => restoreViewFromHashOrStorage());
    renderPomoUI();
    requestAnimationFrame(() => syncWheelsToMinutes(state.pomo.minutes, false));
    loadData()
      .then(() => restoreViewFromHashOrStorage())
      .catch((err) => {
        console.error(err);
        toast(`Failed to load data: ${err.message}`);
      });
  });
})();
