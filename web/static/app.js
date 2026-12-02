const state = {
  activeTab: "console",
  selectedTaskId: null,
  activeTaskId: null,
  eventSource: null,
  timerId: null,
  taskStartedAt: null,
  tasks: [],
  // Sort rules state
  sortRules: [],
  unsortedChannels: [],
  sortDirty: false,
  sortTextMode: false,
  dragIndex: null,
  // Config state
  configs: {},
  selectedConfigKey: "scraper",
  configJsonMode: false,
  // TVG rules state
  tvgDefaultText: "",
  tvgPreviewItems: [],
  tvgRulesList: [],
  tvgTextMode: false,
  tvgDragIndex: null,
  // Group rules state
  grpPreviewItems: [],
  grpRulesList: [],
  grpTextMode: false,
  grpDragIndex: null,
  // M3U profiles state
  profiles: [],
  profileAreas: [],
  profileChannels: [],
  selectedProfileName: null,
  editingExcludeIds: new Set(),
  // Changes state
  changes: [],
  changesMarkdown: "",
};

const els = {
  serverDot: document.getElementById("server-dot"),
  statRaw: document.getElementById("stat-raw"),
  statIptv: document.getElementById("stat-iptv"),
  statPlaylists: document.getElementById("stat-playlists"),
  btnRefresh: document.getElementById("btn-refresh"),
  // Console
  genArea: document.getElementById("gen-area"),
  btnGenAllProfiles: document.getElementById("btn-gen-all-profiles"),
  formGenerate: document.getElementById("form-generate"),
  btnGenUnused: document.getElementById("btn-gen-unused"),
  taskBadge: document.getElementById("task-badge"),
  taskCmd: document.getElementById("task-cmd"),
  taskElapsed: document.getElementById("task-elapsed"),
  chkAutoscroll: document.getElementById("chk-autoscroll"),
  btnCancel: document.getElementById("btn-cancel"),
  btnCopy: document.getElementById("btn-copy"),
  btnClear: document.getElementById("btn-clear"),
  progressWrap: document.getElementById("progress-wrap"),
  progressLabel: document.getElementById("progress-label"),
  progressStats: document.getElementById("progress-stats"),
  progressFill: document.getElementById("progress-fill"),
  terminalOutput: document.getElementById("terminal-output"),
  historyCount: document.getElementById("history-count"),
  historyList: document.getElementById("history-list"),
  // Sort
  sortSummary: document.getElementById("sort-summary"),
  sortSearch: document.getElementById("sort-search"),
  btnSortMode: document.getElementById("btn-sort-mode"),
  btnSortReload: document.getElementById("btn-sort-reload"),
  btnSortSave: document.getElementById("btn-sort-save"),
  formSortAdd: document.getElementById("form-sort-add"),
  sortNewGroup: document.getElementById("sort-new-group"),
  sortNewName: document.getElementById("sort-new-name"),
  sortList: document.getElementById("sort-list"),
  sortTextContainer: document.getElementById("sort-text-container"),
  sortTextEditor: document.getElementById("sort-text-editor"),
  unsortedCount: document.getElementById("unsorted-count"),
  unsortedList: document.getElementById("unsorted-list"),
  // Config
  configNav: document.getElementById("config-nav"),
  configTitle: document.getElementById("config-title"),
  configDesc: document.getElementById("config-desc"),
  btnConfigMode: document.getElementById("btn-config-mode"),
  btnConfigReload: document.getElementById("btn-config-reload"),
  btnConfigSave: document.getElementById("btn-config-save"),
  configFormContainer: document.getElementById("config-form-container"),
  configJsonContainer: document.getElementById("config-json-container"),
  configJsonEditor: document.getElementById("config-json-editor"),
  // TVG rules
  btnTvgMode: document.getElementById("btn-tvg-mode"),
  btnTvgReset: document.getElementById("btn-tvg-reset"),
  btnTvgPreview: document.getElementById("btn-tvg-preview"),
  btnTvgSave: document.getElementById("btn-tvg-save"),
  tvgRuleError: document.getElementById("tvg-rule-error"),
  tvgVisualContainer: document.getElementById("tvg-visual-container"),
  tvgTextContainer: document.getElementById("tvg-text-container"),
  formTvgAdd: document.getElementById("form-tvg-add"),
  tvgNewKind: document.getElementById("tvg-new-kind"),
  tvgNewLeft: document.getElementById("tvg-new-left"),
  tvgNewRight: document.getElementById("tvg-new-right"),
  tvgRuleList: document.getElementById("tvg-rule-list"),
  tvgRulesEditor: document.getElementById("tvg-rules-editor"),
  tvgPreviewStats: document.getElementById("tvg-preview-stats"),
  chkTvgChangedOnly: document.getElementById("chk-tvg-changed-only"),
  chkTvgDupOnly: document.getElementById("chk-tvg-dup-only"),
  tvgPreviewSearch: document.getElementById("tvg-preview-search"),
  tvgSampleId: document.getElementById("tvg-sample-id"),
  tvgSampleName: document.getElementById("tvg-sample-name"),
  tvgSampleOutput: document.getElementById("tvg-sample-output"),
  tvgPreviewTbody: document.getElementById("tvg-preview-tbody"),
  // Group rules
  btnGrpMode: document.getElementById("btn-grp-mode"),
  btnGrpPreview: document.getElementById("btn-grp-preview"),
  btnGrpSave: document.getElementById("btn-grp-save"),
  grpRuleError: document.getElementById("grp-rule-error"),
  grpVisualContainer: document.getElementById("grp-visual-container"),
  grpTextContainer: document.getElementById("grp-text-container"),
  formGrpAdd: document.getElementById("form-grp-add"),
  grpNewKind: document.getElementById("grp-new-kind"),
  grpNewLeft: document.getElementById("grp-new-left"),
  grpNewRight: document.getElementById("grp-new-right"),
  grpRuleList: document.getElementById("grp-rule-list"),
  grpRulesEditor: document.getElementById("grp-rules-editor"),
  grpPreviewStats: document.getElementById("grp-preview-stats"),
  grpPreviewFilter: document.getElementById("grp-preview-filter"),
  grpPreviewSearch: document.getElementById("grp-preview-search"),
  grpSampleId: document.getElementById("grp-sample-id"),
  grpSampleName: document.getElementById("grp-sample-name"),
  grpSampleOutput: document.getElementById("grp-sample-output"),
  grpPreviewTbody: document.getElementById("grp-preview-tbody"),
  // Profiles
  profileNav: document.getElementById("profile-nav"),
  btnProfileNew: document.getElementById("btn-profile-new"),
  btnProfileGenAll: document.getElementById("btn-profile-gen-all"),
  profileEditorTitle: document.getElementById("profile-editor-title"),
  btnProfileGenerate: document.getElementById("btn-profile-generate"),
  btnProfileDelete: document.getElementById("btn-profile-delete"),
  btnProfileSave: document.getElementById("btn-profile-save"),
  profileSubscribeUrl: document.getElementById("profile-subscribe-url"),
  btnProfileCopyUrl: document.getElementById("btn-profile-copy-url"),
  pfName: document.getElementById("pf-name"),
  pfFilename: document.getElementById("pf-filename"),
  pfStreamType: document.getElementById("pf-stream-type"),
  pfArea: document.getElementById("pf-area"),
  pfPlayerFormat: document.getElementById("pf-player-format"),
  pfUnicastFields: document.getElementById("pf-unicast-fields"),
  pfMulticastFields: document.getElementById("pf-multicast-fields"),
  pfLivePrefix: document.getElementById("pf-live-prefix"),
  pfCatchupPrefix: document.getElementById("pf-catchup-prefix"),
  pfUdpxy: document.getElementById("pf-udpxy"),
  pfEnableCatchup: document.getElementById("pf-enable-catchup"),
  pfKeepQueryWrap: document.getElementById("pf-keep-query-wrap"),
  pfKeepQuery: document.getElementById("pf-keep-query"),
  pfEnabled: document.getElementById("pf-enabled"),
  pfExcludeCount: document.getElementById("pf-exclude-count"),
  pfExcludeOnly: document.getElementById("pf-exclude-only"),
  pfDupOnly: document.getElementById("pf-dup-only"),
  pfExcludeSearch: document.getElementById("pf-exclude-search"),
  pfExcludeGrid: document.getElementById("pf-exclude-grid"),
  // Changes
  changesCount: document.getElementById("changes-count"),
  btnChangesCopyMd: document.getElementById("btn-changes-copy-md"),
  btnChangesReload: document.getElementById("btn-changes-reload"),
  formChangeAdd: document.getElementById("form-change-add"),
  changeNewDate: document.getElementById("change-new-date"),
  changeNewSummary: document.getElementById("change-new-summary"),
  changesList: document.getElementById("changes-list"),
  toast: document.getElementById("toast"),
};

const AREA_LABELS = {
  binzhou: "滨州",
  dezhou: "德州",
  dongying: "东营",
  heze: "荷泽",
  jinan: "济南",
  jining: "济宁",
  laiwu: "莱芜",
  liaocheng: "聊城",
  linyi: "临沂",
  qingdao: "青岛",
  rizhao: "日照",
  taian: "泰安",
  weifang: "威海/潍坊",
  weihai: "威海",
  yantai: "烟台",
  zaozhuang: "枣庄",
  zibo: "淄博",
};
AREA_LABELS.weifang = "潍坊";

function formatAreaLabel(area) {
  return AREA_LABELS[area] ? `${AREA_LABELS[area]} (${area})` : area;
}

const STATUS_LABELS = {
  idle: "空闲",
  running: "运行中",
  success: "成功",
  failed: "失败",
  cancelled: "已停止",
};

function showToast(message) {
  els.toast.textContent = message;
  els.toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    els.toast.classList.add("hidden");
  }, 3000);
}

// ---------------------------------------------------------------------------
// Tab Navigation
// ---------------------------------------------------------------------------
function switchTab(tab) {
  state.activeTab = tab;
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tab);
  });
  document.getElementById("view-console").classList.toggle("hidden", tab !== "console");
  document.getElementById("view-profiles").classList.toggle("hidden", tab !== "profiles");
  document.getElementById("view-sort").classList.toggle("hidden", tab !== "sort");
  document.getElementById("view-tvg-rules").classList.toggle("hidden", tab !== "tvg-rules");
  document.getElementById("view-group-rules").classList.toggle("hidden", tab !== "group-rules");
  document.getElementById("view-changes").classList.toggle("hidden", tab !== "changes");
  document.getElementById("view-config").classList.toggle("hidden", tab !== "config");

  if (tab === "profiles") loadProfiles();
  if (tab === "sort") loadSortRules();
  if (tab === "tvg-rules") loadTvgRules();
  if (tab === "group-rules") loadGroupRules();
  if (tab === "changes") loadChanges();
  if (tab === "config") loadConfigs();
}

document.querySelectorAll(".nav-tab").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

// ---------------------------------------------------------------------------
// Task Console
// ---------------------------------------------------------------------------
function formatTime(iso) {
  if (!iso) return "-";
  return new Date(iso).toLocaleTimeString("zh-CN", { hour12: false });
}

function formatDuration(startIso, endIso) {
  if (!startIso) return "";
  const start = new Date(startIso).getTime();
  const end = endIso ? new Date(endIso).getTime() : Date.now();
  const sec = Math.max(0, Math.floor((end - start) / 1000));
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

function classifyLogLine(line) {
  const lower = line.toLowerCase();
  if (lower.includes("error") || lower.includes("traceback") || lower.includes("failed") || lower.includes("exception")) {
    return "log-error";
  }
  if (lower.includes("warn") || lower.includes("stopping task") || lower.includes("no available")) {
    return "log-warn";
  }
  if (lower.includes("success") || lower.includes("saved") || lower.includes("available") || lower.includes("completed")) {
    return "log-ok";
  }
  return "";
}

function appendLogLine(line) {
  const span = document.createElement("span");
  const cls = classifyLogLine(line);
  span.className = cls ? `log-line ${cls}` : "log-line";
  span.textContent = line;
  els.terminalOutput.appendChild(span);
  if (els.chkAutoscroll.checked) {
    els.terminalOutput.scrollTop = els.terminalOutput.scrollHeight;
  }
}

function setControlsDisabled(disabled) {
  document.querySelectorAll("[data-cmd], #form-generate button").forEach((btn) => {
    btn.disabled = disabled;
  });
  els.serverDot.classList.toggle("running", disabled);
}

function updateBadge(status) {
  els.taskBadge.className = `badge badge-${status}`;
  els.taskBadge.textContent = STATUS_LABELS[status] || status;
  els.btnCancel.classList.toggle("hidden", status !== "running");
}

function stopTimer() {
  if (state.timerId) {
    clearInterval(state.timerId);
    state.timerId = null;
  }
}

function startTimer(startIso) {
  stopTimer();
  state.taskStartedAt = startIso;
  els.taskElapsed.textContent = formatDuration(startIso);
  state.timerId = setInterval(() => {
    els.taskElapsed.textContent = formatDuration(state.taskStartedAt);
  }, 1000);
}

function closeStream() {
  if (state.eventSource) {
    state.eventSource.close();
    state.eventSource = null;
  }
}

function updateProgress(progress) {
  if (!progress || !progress.total) {
    els.progressWrap.classList.add("hidden");
    return;
  }
  els.progressWrap.classList.remove("hidden");
  els.progressLabel.textContent = progress.label || "处理中...";
  els.progressStats.textContent = `${progress.current} / ${progress.total} (${progress.percent}%)`;
  els.progressFill.style.width = `${progress.percent}%`;
}

function renderTaskHeader(task) {
  updateBadge(task.status);
  els.taskCmd.textContent = `python main.py ${task.args.join(" ")}`;
  updateProgress(task.progress);
  if (task.status === "running") {
    startTimer(task.created_at);
  } else {
    stopTimer();
    const exitText = task.exit_code !== null && task.exit_code !== undefined ? ` (exit ${task.exit_code})` : "";
    els.taskElapsed.textContent = `${formatDuration(task.created_at, task.finished_at)}${exitText}`;
  }
}

function connectTaskStream(task) {
  closeStream();
  state.selectedTaskId = task.id;
  els.terminalOutput.textContent = "";
  updateProgress(task.progress || null);
  renderTaskHeader(task);
  renderHistory();

  const source = new EventSource(`/api/tasks/${task.id}/stream`);
  state.eventSource = source;

  source.addEventListener("log", (ev) => {
    appendLogLine(JSON.parse(ev.data).line);
  });

  source.addEventListener("progress", (ev) => {
    updateProgress(JSON.parse(ev.data));
  });

  source.addEventListener("done", (ev) => {
    const finished = JSON.parse(ev.data);
    closeStream();
    if (state.activeTaskId === finished.id) {
      state.activeTaskId = null;
      setControlsDisabled(false);
    }
    renderTaskHeader(finished);
    refreshStatus();
    refreshHistory();
  });

  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED) closeStream();
  };
}

async function openTaskDetail(taskId) {
  closeStream();
  try {
    const res = await fetch(`/api/tasks/${taskId}`);
    if (!res.ok) throw new Error("加载任务失败");
    const task = await res.json();
    state.selectedTaskId = task.id;
    if (task.status === "running") {
      connectTaskStream(task);
      return;
    }
    els.terminalOutput.textContent = "";
    renderTaskHeader(task);
    if (!task.logs.length) {
      els.terminalOutput.innerHTML = '<span class="log-muted">（无输出）</span>';
    } else {
      task.logs.forEach(appendLogLine);
    }
    renderHistory();
  } catch (err) {
    showToast(err.message);
  }
}

function renderHistory() {
  els.historyCount.textContent = `${state.tasks.length} 条`;
  if (!state.tasks.length) {
    els.historyList.innerHTML = '<div class="empty-state">暂无运行记录</div>';
    return;
  }
  els.historyList.innerHTML = "";
  for (const task of state.tasks) {
    const item = document.createElement("div");
    item.className = `history-item${task.id === state.selectedTaskId ? " active" : ""}`;
    item.innerHTML = `
      <div class="history-left">
        <span class="badge badge-${task.status}">${STATUS_LABELS[task.status] || task.status}</span>
        <span class="history-cmd">${task.args.join(" ")}</span>
      </div>
      <span class="history-time">${formatTime(task.created_at)}</span>
    `;
    item.addEventListener("click", () => openTaskDetail(task.id));
    els.historyList.appendChild(item);
  }
}

async function refreshStatus() {
  try {
    const res = await fetch("/api/status");
    const data = await res.json();
    els.statRaw.textContent = data.raw.exists ? `${data.raw.count} 频道` : "未抓取";
    els.statIptv.textContent = data.iptv.exists ? `${data.iptv.count} 频道` : "未格式化";
    els.statPlaylists.textContent = `${data.playlists.count} 个`;

    const currentArea = els.genArea.value;
    els.genArea.innerHTML = "";
    (data.areas || []).forEach((area) => {
      const opt = document.createElement("option");
      opt.value = area;
      opt.textContent = formatAreaLabel(area);
      if (area === (currentArea || "taian")) opt.selected = true;
      els.genArea.appendChild(opt);
    });

    if (data.active_task) {
      state.activeTaskId = data.active_task.id;
      setControlsDisabled(true);
      if (state.selectedTaskId !== data.active_task.id) {
        connectTaskStream(data.active_task);
      }
    } else {
      state.activeTaskId = null;
      setControlsDisabled(false);
    }
  } catch {
    showToast("无法连接到后端服务");
  }
}

async function refreshHistory() {
  try {
    const res = await fetch("/api/tasks");
    const data = await res.json();
    state.tasks = data.tasks || [];
    renderHistory();
  } catch {
    // ignore
  }
}

async function runCommand(command, params = {}) {
  try {
    const res = await fetch("/api/tasks/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command, params }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "启动任务失败");
    state.activeTaskId = data.id;
    setControlsDisabled(true);
    await refreshHistory();
    connectTaskStream(data);
  } catch (err) {
    showToast(err.message);
  }
}

document.querySelectorAll("[data-cmd]").forEach((btn) => {
  btn.addEventListener("click", () => runCommand(btn.dataset.cmd));
});

els.btnGenAllProfiles.addEventListener("click", () => {
  runCommand("generate", { all_profiles: true });
});

els.formGenerate.addEventListener("submit", (ev) => {
  ev.preventDefault();
});

els.btnGenUnused.addEventListener("click", () => {
  runCommand("generate_unused", { area: els.genArea.value });
});

els.btnCancel.addEventListener("click", async () => {
  if (!state.selectedTaskId) return;
  try {
    const res = await fetch(`/api/tasks/${state.selectedTaskId}/cancel`, { method: "POST" });
    if (!res.ok) throw new Error("停止任务失败");
    showToast("已发送停止信号");
  } catch (err) {
    showToast(err.message);
  }
});

els.btnCopy.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(els.terminalOutput.textContent || "");
    showToast("日志已复制");
  } catch {
    showToast("复制失败");
  }
});

els.btnClear.addEventListener("click", () => {
  els.terminalOutput.textContent = "";
});

els.btnRefresh.addEventListener("click", () => {
  refreshStatus();
  refreshHistory();
  if (state.activeTab === "sort") loadSortRules();
  if (state.activeTab === "config") loadConfigs();
  showToast("已刷新");
});

// ---------------------------------------------------------------------------
// Channel Sort Rules
// ---------------------------------------------------------------------------
async function loadSortRules() {
  try {
    const res = await fetch("/api/sort-rules");
    const data = await res.json();
    state.sortRules = (data.rules || []).map((r) => ({
      group_name: r.group_name || "",
      channel_name: r.channel_name || "",
    }));
    state.unsortedChannels = data.unsorted_channels || [];
    state.sortDirty = false;
    if (state.sortTextMode) {
      els.sortTextEditor.value = serializeSortRules(state.sortRules);
    }
    renderSortView();
  } catch {
    showToast("加载排序规则失败");
  }
}

function serializeSortRules(rules) {
  const lines = [];
  let lastGroup = null;
  for (const r of rules) {
    const grp = (r.group_name || "").trim();
    if (grp && grp !== lastGroup) {
      if (lines.length > 0) lines.push("");
      lines.push(`#${grp}`);
      lastGroup = grp;
    } else if (!grp && lastGroup !== null && lastGroup !== "") {
      if (lines.length > 0) lines.push("");
      lastGroup = "";
    }
    if (r.channel_name && r.channel_name.trim()) {
      lines.push(r.channel_name.trim());
    }
  }
  return lines.join("\n");
}

function parseSortText(text) {
  const rules = [];
  let currentGroup = "";
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("#")) {
      currentGroup = line.replace(/^#+/, "").trim();
      continue;
    }
    rules.push({ group_name: currentGroup, channel_name: line });
  }
  return rules;
}

function renderSortView() {
  const keyword = els.sortSearch.value.trim().toLowerCase();
  els.btnSortMode.textContent = state.sortTextMode ? "切换列表视图" : "切换文本编辑";
  els.sortSearch.classList.toggle("hidden", state.sortTextMode);
  els.formSortAdd.classList.toggle("hidden", state.sortTextMode);
  els.sortList.classList.toggle("hidden", state.sortTextMode);
  els.sortTextContainer.classList.toggle("hidden", !state.sortTextMode);

  if (state.sortTextMode) {
    const parsedCount = parseSortText(els.sortTextEditor.value).length;
    els.sortSummary.textContent = `${parsedCount} 条规则（文本模式${state.sortDirty ? " · 未保存" : ""}）`;
  } else {
    els.sortSummary.textContent = `${state.sortRules.length} 条规则${state.sortDirty ? "（有未保存改动）" : ""}`;
  }

  if (!state.sortTextMode) {
    els.sortList.innerHTML = "";
    const indexed = state.sortRules
      .map((rule, index) => ({ rule, index }))
      .filter(({ rule }) => {
        if (!keyword) return true;
        return (
          rule.channel_name.toLowerCase().includes(keyword) ||
          rule.group_name.toLowerCase().includes(keyword)
        );
      });

    if (!indexed.length) {
      els.sortList.innerHTML = '<div class="empty-state">无匹配规则</div>';
    } else {
      for (const { rule, index } of indexed) {
        const row = document.createElement("div");
        row.className = "sort-row";
        row.draggable = !keyword;

        row.addEventListener("dragstart", () => {
          state.dragIndex = index;
          row.classList.add("dragging");
        });
        row.addEventListener("dragend", () => {
          row.classList.remove("dragging");
          state.dragIndex = null;
        });
        row.addEventListener("dragover", (e) => {
          if (state.dragIndex !== null) e.preventDefault();
        });
        row.addEventListener("drop", (e) => {
          e.preventDefault();
          if (state.dragIndex === null || state.dragIndex === index) return;
          const [moved] = state.sortRules.splice(state.dragIndex, 1);
          state.sortRules.splice(index, 0, moved);
          state.sortDirty = true;
          renderSortView();
        });

        const idxEl = document.createElement("span");
        idxEl.className = "sort-idx";
        idxEl.title = "拖拽排序";
        idxEl.textContent = String(index + 1);

        const groupInput = document.createElement("input");
        groupInput.type = "text";
        groupInput.value = rule.group_name;
        groupInput.placeholder = "分组";
        groupInput.addEventListener("input", (e) => {
          state.sortRules[index].group_name = e.target.value;
          state.sortDirty = true;
        });

        const nameInput = document.createElement("input");
        nameInput.type = "text";
        nameInput.value = rule.channel_name;
        nameInput.placeholder = "频道名";
        nameInput.addEventListener("input", (e) => {
          state.sortRules[index].channel_name = e.target.value;
          state.sortDirty = true;
        });

        const actions = document.createElement("div");
        actions.className = "sort-row-actions";

        const btnUp = document.createElement("button");
        btnUp.className = "btn btn-ghost btn-sm";
        btnUp.textContent = "↑";
        btnUp.disabled = index === 0;
        btnUp.addEventListener("click", () => {
          [state.sortRules[index - 1], state.sortRules[index]] = [
            state.sortRules[index],
            state.sortRules[index - 1],
          ];
          state.sortDirty = true;
          renderSortView();
        });

        const btnDown = document.createElement("button");
        btnDown.className = "btn btn-ghost btn-sm";
        btnDown.textContent = "↓";
        btnDown.disabled = index === state.sortRules.length - 1;
        btnDown.addEventListener("click", () => {
          [state.sortRules[index + 1], state.sortRules[index]] = [
            state.sortRules[index],
            state.sortRules[index + 1],
          ];
          state.sortDirty = true;
          renderSortView();
        });

        const btnDel = document.createElement("button");
        btnDel.className = "btn btn-danger btn-sm";
        btnDel.textContent = "删";
        btnDel.addEventListener("click", () => {
          state.sortRules.splice(index, 1);
          state.sortDirty = true;
          renderSortView();
        });

        actions.append(btnUp, btnDown, btnDel);
        row.append(idxEl, groupInput, nameInput, actions);
        els.sortList.appendChild(row);
      }
    }
  }

  // Unsorted channels
  els.unsortedCount.textContent = `${state.unsortedChannels.length} 个`;
  els.unsortedList.innerHTML = "";
  if (!state.unsortedChannels.length) {
    els.unsortedList.innerHTML = '<div class="empty-state">全部频道均已排序</div>';
  } else {
    state.unsortedChannels.forEach((name, idx) => {
      const item = document.createElement("div");
      item.className = "unsorted-item";
      const label = document.createElement("span");
      label.textContent = name;
      const btnAdd = document.createElement("button");
      btnAdd.className = "btn btn-secondary btn-sm";
      btnAdd.textContent = "+ 加入";
      btnAdd.addEventListener("click", () => {
        if (state.sortTextMode) {
          const cur = els.sortTextEditor.value.trimEnd();
          els.sortTextEditor.value = cur ? `${cur}\n${name}` : name;
        }
        state.sortRules.push({ group_name: "", channel_name: name });
        state.unsortedChannels.splice(idx, 1);
        state.sortDirty = true;
        renderSortView();
      });
      item.append(label, btnAdd);
      els.unsortedList.appendChild(item);
    });
  }
}

els.sortSearch.addEventListener("input", renderSortView);
els.btnSortReload.addEventListener("click", async () => {
  await loadSortRules();
  if (state.sortTextMode) {
    els.sortTextEditor.value = serializeSortRules(state.sortRules);
    renderSortView();
  }
});

els.btnSortMode.addEventListener("click", () => {
  if (!state.sortTextMode) {
    els.sortTextEditor.value = serializeSortRules(state.sortRules);
    state.sortTextMode = true;
  } else {
    state.sortRules = parseSortText(els.sortTextEditor.value);
    state.sortTextMode = false;
  }
  renderSortView();
});

els.sortTextEditor.addEventListener("input", () => {
  state.sortDirty = true;
  const parsedCount = parseSortText(els.sortTextEditor.value).length;
  els.sortSummary.textContent = `${parsedCount} 条规则（文本模式 · 未保存）`;
});

els.formSortAdd.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const name = els.sortNewName.value.trim();
  if (!name) return;
  state.sortRules.push({
    group_name: els.sortNewGroup.value.trim(),
    channel_name: name,
  });
  els.sortNewName.value = "";
  state.sortDirty = true;
  renderSortView();
});

els.btnSortSave.addEventListener("click", async () => {
  try {
    const rulesToSave = state.sortTextMode
      ? parseSortText(els.sortTextEditor.value)
      : state.sortRules;
    const res = await fetch("/api/sort-rules", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rules: rulesToSave }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "保存失败");
    state.sortDirty = false;
    await loadSortRules();
    if (state.sortTextMode) {
      els.sortTextEditor.value = serializeSortRules(state.sortRules);
      renderSortView();
    }
    showToast(`已保存 ${data.count} 条排序规则`);
  } catch (err) {
    showToast(err.message);
  }
});

// ---------------------------------------------------------------------------
// Config Management
// ---------------------------------------------------------------------------
async function loadConfigs() {
  try {
    const res = await fetch("/api/configs");
    const data = await res.json();
    state.configs = data.configs || {};
    renderConfigNav();
    renderConfigEditor();
  } catch {
    showToast("加载配置失败");
  }
}

function renderConfigNav() {
  els.configNav.innerHTML = "";
  for (const cfg of Object.values(state.configs)) {
    const btn = document.createElement("button");
    btn.className = `segmented-item${cfg.key === state.selectedConfigKey ? " active" : ""}`;
    btn.textContent = cfg.title;
    btn.addEventListener("click", () => {
      state.selectedConfigKey = cfg.key;
      renderConfigNav();
      renderConfigEditor();
    });
    els.configNav.appendChild(btn);
  }
}

function createField(labelText, inputEl) {
  const wrap = document.createElement("label");
  const span = document.createElement("span");
  span.textContent = labelText;
  wrap.append(span, inputEl);
  return wrap;
}

function createTextInput(value, key, type = "text") {
  const input = document.createElement("input");
  input.type = type;
  input.value = value ?? "";
  input.dataset.cfgKey = key;
  return input;
}

function createListTextarea(arr, key) {
  const ta = document.createElement("textarea");
  ta.className = "config-textarea";
  ta.value = Array.isArray(arr) ? arr.join("\n") : "";
  ta.dataset.cfgListKey = key;
  ta.placeholder = "每行一项";
  return ta;
}

function createKvTable(obj, key, valueIsNumber = false) {
  const container = document.createElement("div");
  container.className = "kv-table";
  container.dataset.cfgKvKey = key;
  container.dataset.kvNumber = valueIsNumber ? "1" : "0";

  const rowsWrap = document.createElement("div");
  rowsWrap.className = "kv-table";

  function addRow(k = "", v = "") {
    const row = document.createElement("div");
    row.className = "kv-row";
    const kInput = document.createElement("input");
    kInput.type = "text";
    kInput.value = k;
    kInput.placeholder = "键";
    const vInput = document.createElement("input");
    vInput.type = "text";
    vInput.value = v;
    vInput.placeholder = valueIsNumber ? "数字" : "值";
    const del = document.createElement("button");
    del.type = "button";
    del.className = "btn btn-danger btn-sm";
    del.textContent = "删";
    del.addEventListener("click", () => row.remove());
    row.append(kInput, vInput, del);
    rowsWrap.appendChild(row);
  }

  Object.entries(obj || {}).forEach(([k, v]) => addRow(k, String(v)));

  const btnAdd = document.createElement("button");
  btnAdd.type = "button";
  btnAdd.className = "btn btn-secondary btn-sm";
  btnAdd.textContent = "+ 添加一项";
  btnAdd.addEventListener("click", () => addRow());

  container.append(rowsWrap, btnAdd);
  return container;
}

function renderConfigEditor() {
  const cfg = state.configs[state.selectedConfigKey];
  if (!cfg) return;

  els.configTitle.textContent = cfg.title;
  els.configDesc.textContent = `${cfg.filename} · ${cfg.description}`;
  els.btnConfigMode.textContent = state.configJsonMode ? "切换可视化表单" : "切换原始 JSON";
  els.configJsonEditor.value = JSON.stringify(cfg.data, null, 2);

  els.configFormContainer.classList.toggle("hidden", state.configJsonMode);
  els.configJsonContainer.classList.toggle("hidden", !state.configJsonMode);

  if (state.configJsonMode) return;

  const d = cfg.data || {};
  els.configFormContainer.innerHTML = "";

  if (cfg.key === "scraper") {
    const grid = document.createElement("div");
    grid.className = "config-grid";
    grid.append(
      createField("EAS IP", createTextInput(d.eas_ip, "eas_ip")),
      createField("EAS 端口", createTextInput(d.eas_port, "eas_port")),
      createField("User ID", createTextInput(d.user_id, "user_id")),
      createField("STB ID", createTextInput(d.stb_id, "stb_id")),
      createField("MAC 地址", createTextInput(d.mac, "mac")),
      createField("Custom Str", createTextInput(d.custom_str, "custom_str")),
      createField("Encrypt Key", createTextInput(d.encrypt_key, "encrypt_key"))
    );
    els.configFormContainer.appendChild(grid);
  } else if (cfg.key === "generator") {
    const grid = document.createElement("div");
    grid.className = "config-grid";
    grid.append(
      createField("EPG 地址 (url_tvg)", createTextInput(d.url_tvg, "url_tvg")),
      createField("台标前缀 (logo_base)", createTextInput(d.logo_base, "logo_base")),
      createField("组播代理模板 (udpxy_base_url)", createTextInput(d.udpxy_base_url, "udpxy_base_url"))
    );
    els.configFormContainer.appendChild(grid);
  } else if (cfg.key === "postprocessor") {
    const grid = document.createElement("div");
    grid.className = "config-grid";
    grid.append(
      createField("并发线程数 (workers)", createTextInput(d.workers, "workers", "number")),
      createField("回看天数偏移 (playback_offset)", createTextInput(d.playback_offset, "playback_offset", "number")),
      createField("探测提前分钟 (playback_minutes_ago)", createTextInput(d.playback_minutes_ago, "playback_minutes_ago", "number")),
      createField("鉴权检测频道 (auth_test_channel_name)", createTextInput(d.auth_test_channel_name, "auth_test_channel_name"))
    );
    const lists = document.createElement("div");
    lists.className = "config-grid";
    lists.append(
      createField("候选回看节点 (playback_hosts，每行一个 IP)", createListTextarea(d.playback_hosts, "playback_hosts")),
      createField("仅处理包含关键词的频道 (留空表示全部)", createListTextarea(d.process_channel_keywords, "process_channel_keywords"))
    );
    els.configFormContainer.append(grid, lists);
  } else if (cfg.key === "formatter") {
    const grid = document.createElement("div");
    grid.className = "config-grid";
    grid.append(
      createField("并发线程数 (workers)", createTextInput(d.workers, "workers", "number")),
      createField("回看时间模板 (timeshift)", createTextInput(d.timeshift, "timeshift"))
    );
    els.configFormContainer.appendChild(grid);
  } else if (cfg.key === "scheduler") {
    const grid = document.createElement("div");
    grid.className = "config-grid";
    grid.append(
      createField("更新间隔（小时）", createTextInput(d.interval_hours ?? 6, "interval_hours", "number"))
    );
    const checks = document.createElement("div");
    checks.className = "checkbox-group";
    const mkCheck = (labelText, key, checked) => {
      const lbl = document.createElement("label");
      lbl.className = "checkbox-row";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = !!checked;
      cb.dataset.cfgBoolKey = key;
      const span = document.createElement("span");
      span.textContent = labelText;
      lbl.append(cb, span);
      return lbl;
    };
    checks.append(
      mkCheck("启用后台定时自动更新", "enabled", d.enabled),
      mkCheck("包含回看探测 (playback)", "run_playback", d.run_playback ?? true),
      mkCheck("包含频道变更检测 (diff)", "run_diff", d.run_diff ?? true),
      mkCheck("完成后生成全部 M3U Profile", "generate_all_profiles", d.generate_all_profiles ?? true)
    );
    els.configFormContainer.append(checks, grid);
  }
}

function collectConfigData() {
  const cfg = state.configs[state.selectedConfigKey];
  if (state.configJsonMode) {
    return JSON.parse(els.configJsonEditor.value);
  }

  const next = structuredClone(cfg.data || {});

  els.configFormContainer.querySelectorAll("[data-cfg-key]").forEach((el) => {
    const k = el.dataset.cfgKey;
    next[k] = el.type === "number" ? Number(el.value) : el.value.trim();
  });

  els.configFormContainer.querySelectorAll("[data-cfg-bool-key]").forEach((el) => {
    const k = el.dataset.cfgBoolKey;
    next[k] = !!el.checked;
  });

  els.configFormContainer.querySelectorAll("[data-cfg-list-key]").forEach((el) => {
    const k = el.dataset.cfgListKey;
    next[k] = el.value
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
  });

  els.configFormContainer.querySelectorAll("[data-cfg-kv-key]").forEach((el) => {
    const k = el.dataset.cfgKvKey;
    const isNum = el.dataset.kvNumber === "1";
    const obj = {};
    el.querySelectorAll(".kv-row").forEach((row) => {
      const inputs = row.querySelectorAll("input");
      const keyStr = inputs[0].value.trim();
      const valStr = inputs[1].value.trim();
      if (!keyStr) return;
      obj[keyStr] = isNum ? Number(valStr) : valStr;
    });
    if (k === "__root__") {
      Object.keys(next).forEach((oldKey) => delete next[oldKey]);
      Object.assign(next, obj);
    } else {
      next[k] = obj;
    }
  });

  return next;
}

els.btnConfigMode.addEventListener("click", () => {
  try {
    if (!state.configJsonMode) {
      const data = collectConfigData();
      state.configs[state.selectedConfigKey].data = data;
    } else {
      state.configs[state.selectedConfigKey].data = JSON.parse(els.configJsonEditor.value);
    }
    state.configJsonMode = !state.configJsonMode;
    renderConfigEditor();
  } catch (err) {
    showToast(`JSON 格式有误：${err.message}`);
  }
});

els.btnConfigReload.addEventListener("click", loadConfigs);

els.btnConfigSave.addEventListener("click", async () => {
  try {
    const data = collectConfigData();
    const res = await fetch(`/api/configs/${state.selectedConfigKey}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ data }),
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.detail || "保存配置失败");
    state.configs[state.selectedConfigKey].data = body.data;
    renderConfigEditor();
    refreshStatus();
    showToast(`已保存 ${body.filename}`);
  } catch (err) {
    showToast(`保存失败：${err.message}`);
  }
});

// ---------------------------------------------------------------------------
// TVG Name Rules (Visual + DSL + Live Preview)
// ---------------------------------------------------------------------------
function parseTvgDslToList(text) {
  const list = [];
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const colon = line.indexOf(":");
    if (colon === -1) continue;
    const kind = line.slice(0, colon).trim().toLowerCase();
    const body = line.slice(colon + 1).trim();
    if (kind === "strip") {
      list.push({ kind: "strip", left: body, right: "" });
    } else if (["id", "exact", "replace", "regex"].includes(kind)) {
      const arrow = body.indexOf("=>");
      const left = arrow === -1 ? body : body.slice(0, arrow).trim();
      const right = arrow === -1 ? "" : body.slice(arrow + 2).trim();
      list.push({ kind, left, right });
    }
  }
  return list;
}

function serializeTvgListToDsl(list) {
  return (
    list
      .filter((r) => (r.left || "").trim())
      .map((r) => {
        if (r.kind === "strip") return `strip: ${r.left.trim()}`;
        return `${r.kind}: ${r.left.trim()} => ${(r.right || "").trim()}`;
      })
      .join("\n") + "\n"
  );
}

function getCurrentTvgRulesText() {
  return state.tvgTextMode
    ? els.tvgRulesEditor.value
    : serializeTvgListToDsl(state.tvgRulesList);
}

function updateTvgAddBarInputs() {
  const isStrip = els.tvgNewKind.value === "strip";
  els.tvgNewRight.classList.toggle("hidden", isStrip);
  if (isStrip) {
    els.tvgNewLeft.placeholder = '要删除的字样，逗号分隔，如 超高清, 高清, " "';
  } else if (els.tvgNewKind.value === "id") {
    els.tvgNewLeft.placeholder = "频道号 (如 8)";
    els.tvgNewRight.placeholder = "目标台名 (如 CCTV5+)";
  } else if (els.tvgNewKind.value === "regex") {
    els.tvgNewLeft.placeholder = "正则表达式";
    els.tvgNewRight.placeholder = "替换为 (如 \\1)";
  } else {
    els.tvgNewLeft.placeholder = "匹配内容";
    els.tvgNewRight.placeholder = "替换为（留空表示删除）";
  }
}

function renderTvgVisualList() {
  els.btnTvgMode.textContent = state.tvgTextMode ? "切换可视化编辑" : "切换文本编辑";
  els.tvgVisualContainer.classList.toggle("hidden", state.tvgTextMode);
  els.tvgTextContainer.classList.toggle("hidden", !state.tvgTextMode);
  if (state.tvgTextMode) return;

  els.tvgRuleList.innerHTML = "";
  if (!state.tvgRulesList.length) {
    els.tvgRuleList.innerHTML = '<div class="empty-state">暂无规则，请在上方添加</div>';
    return;
  }

  state.tvgRulesList.forEach((rule, index) => {
    const row = document.createElement("div");
    row.className = "tvg-rule-row";
    row.draggable = true;

    row.addEventListener("dragstart", () => {
      state.tvgDragIndex = index;
      row.classList.add("dragging");
    });
    row.addEventListener("dragend", () => {
      row.classList.remove("dragging");
      state.tvgDragIndex = null;
    });
    row.addEventListener("dragover", (e) => {
      if (state.tvgDragIndex !== null) e.preventDefault();
    });
    row.addEventListener("drop", (e) => {
      e.preventDefault();
      if (state.tvgDragIndex === null || state.tvgDragIndex === index) return;
      const [moved] = state.tvgRulesList.splice(state.tvgDragIndex, 1);
      state.tvgRulesList.splice(index, 0, moved);
      renderTvgVisualList();
      scheduleSamplePreview();
    });

    const idxEl = document.createElement("span");
    idxEl.className = "sort-idx";
    idxEl.title = "拖拽排序";
    idxEl.textContent = String(index + 1);

    const kindSelect = document.createElement("select");
    [
      ["strip", "strip 删字"],
      ["id", "id 频道号"],
      ["exact", "exact 精确"],
      ["replace", "replace 替换"],
      ["regex", "regex 正则"],
    ].forEach(([val, label]) => {
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = label;
      if (val === rule.kind) opt.selected = true;
      kindSelect.appendChild(opt);
    });
    kindSelect.addEventListener("change", (e) => {
      state.tvgRulesList[index].kind = e.target.value;
      renderTvgVisualList();
      scheduleSamplePreview();
    });

    const inputsWrap = document.createElement("div");
    inputsWrap.className =
      rule.kind === "strip" ? "tvg-rule-inputs single" : "tvg-rule-inputs";

    const leftInput = document.createElement("input");
    leftInput.type = "text";
    leftInput.value = rule.left;
    leftInput.addEventListener("input", (e) => {
      state.tvgRulesList[index].left = e.target.value;
      scheduleSamplePreview();
    });
    inputsWrap.appendChild(leftInput);

    if (rule.kind !== "strip") {
      const arrow = document.createElement("span");
      arrow.className = "tvg-arrow";
      arrow.textContent = "=>";
      const rightInput = document.createElement("input");
      rightInput.type = "text";
      rightInput.value = rule.right;
      rightInput.addEventListener("input", (e) => {
        state.tvgRulesList[index].right = e.target.value;
        scheduleSamplePreview();
      });
      inputsWrap.append(arrow, rightInput);
    }

    const actions = document.createElement("div");
    actions.className = "sort-row-actions";

    const btnUp = document.createElement("button");
    btnUp.className = "btn btn-ghost btn-sm";
    btnUp.textContent = "↑";
    btnUp.disabled = index === 0;
    btnUp.addEventListener("click", () => {
      [state.tvgRulesList[index - 1], state.tvgRulesList[index]] = [
        state.tvgRulesList[index],
        state.tvgRulesList[index - 1],
      ];
      renderTvgVisualList();
      scheduleSamplePreview();
    });

    const btnDown = document.createElement("button");
    btnDown.className = "btn btn-ghost btn-sm";
    btnDown.textContent = "↓";
    btnDown.disabled = index === state.tvgRulesList.length - 1;
    btnDown.addEventListener("click", () => {
      [state.tvgRulesList[index + 1], state.tvgRulesList[index]] = [
        state.tvgRulesList[index],
        state.tvgRulesList[index + 1],
      ];
      renderTvgVisualList();
      scheduleSamplePreview();
    });

    const btnDel = document.createElement("button");
    btnDel.className = "btn btn-danger btn-sm";
    btnDel.textContent = "删";
    btnDel.addEventListener("click", () => {
      state.tvgRulesList.splice(index, 1);
      renderTvgVisualList();
      scheduleSamplePreview();
    });

    actions.append(btnUp, btnDown, btnDel);
    row.append(idxEl, kindSelect, inputsWrap, actions);
    els.tvgRuleList.appendChild(row);
  });
}

async function loadTvgRules() {
  try {
    const res = await fetch("/api/tvg-rules");
    const data = await res.json();
    state.tvgDefaultText = data.default_text || "";
    els.tvgRulesEditor.value = data.rules_text || "";
    state.tvgRulesList = parseTvgDslToList(data.rules_text || "");
    els.tvgRuleError.classList.add("hidden");
    updateTvgAddBarInputs();
    renderTvgVisualList();
    await previewTvgRules();
  } catch {
    showToast("加载台名规则失败");
  }
}

async function previewTvgRules() {
  try {
    const res = await fetch("/api/tvg-rules/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        rules_text: getCurrentTvgRulesText(),
        sample_name: els.tvgSampleName.value.trim(),
        sample_id: els.tvgSampleId.value.trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      els.tvgRuleError.textContent = data.detail || "规则语法错误";
      els.tvgRuleError.classList.remove("hidden");
      return;
    }
    els.tvgRuleError.classList.add("hidden");
    state.tvgPreviewItems = data.items || [];
    const dupMap = {};
    for (const item of state.tvgPreviewItems) {
      dupMap[item.tvg_name] = (dupMap[item.tvg_name] || 0) + 1;
    }
    const dupGroupCount = Object.values(dupMap).filter((c) => c > 1).length;
    els.tvgPreviewStats.textContent = `共 ${data.total} 个频道 · ${data.changed_count} 个变化 · ${dupGroupCount} 组重名`;
    els.tvgSampleOutput.textContent =
      data.sample_result !== null && data.sample_result !== undefined
        ? `→ ${data.sample_result}`
        : "→ -";
    renderTvgPreviewTable();
  } catch {
    showToast("试算预览失败");
  }
}

function renderTvgPreviewTable() {
  const kw = els.tvgPreviewSearch.value.trim().toLowerCase();
  const changedOnly = els.chkTvgChangedOnly.checked;
  const dupOnly = els.chkTvgDupOnly.checked;

  const dupMap = {};
  for (const item of state.tvgPreviewItems) {
    dupMap[item.tvg_name] = (dupMap[item.tvg_name] || 0) + 1;
  }

  let rows = state.tvgPreviewItems.filter((item) => {
    if (changedOnly && !item.changed) return false;
    if (dupOnly && (dupMap[item.tvg_name] || 0) <= 1) return false;
    if (!kw) return true;
    return (
      item.channel_name.toLowerCase().includes(kw) ||
      item.tvg_name.toLowerCase().includes(kw) ||
      item.tvg_id.includes(kw)
    );
  });

  if (dupOnly) {
    rows = [...rows].sort((a, b) => a.tvg_name.localeCompare(b.tvg_name, "zh-CN"));
  }

  if (!rows.length) {
    els.tvgPreviewTbody.innerHTML = '<tr><td colspan="3" class="empty-state">无匹配频道</td></tr>';
    return;
  }

  els.tvgPreviewTbody.innerHTML = "";
  for (const item of rows) {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.className = "log-muted";
    tdId.textContent = item.tvg_id || "-";

    const tdOrig = document.createElement("td");
    tdOrig.textContent = item.channel_name;

    const tdOut = document.createElement("td");
    tdOut.textContent = item.tvg_name;
    if (item.changed) tdOut.className = "preview-changed";

    const count = dupMap[item.tvg_name] || 0;
    if (count > 1) {
      const badge = document.createElement("span");
      badge.className = "dup-badge";
      badge.textContent = `重名 ×${count}`;
      tdOut.appendChild(badge);
    }

    tr.append(tdId, tdOrig, tdOut);
    els.tvgPreviewTbody.appendChild(tr);
  }
}

els.tvgNewKind.addEventListener("change", updateTvgAddBarInputs);

els.formTvgAdd.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const kind = els.tvgNewKind.value;
  const left = els.tvgNewLeft.value.trim();
  const right = els.tvgNewRight.value.trim();
  if (!left) return;
  state.tvgRulesList.push({ kind, left, right: kind === "strip" ? "" : right });
  els.tvgNewLeft.value = "";
  els.tvgNewRight.value = "";
  renderTvgVisualList();
  previewTvgRules();
});

els.btnTvgMode.addEventListener("click", () => {
  if (!state.tvgTextMode) {
    els.tvgRulesEditor.value = serializeTvgListToDsl(state.tvgRulesList);
    state.tvgTextMode = true;
  } else {
    state.tvgRulesList = parseTvgDslToList(els.tvgRulesEditor.value);
    state.tvgTextMode = false;
  }
  renderTvgVisualList();
  previewTvgRules();
});

els.btnTvgPreview.addEventListener("click", previewTvgRules);
els.chkTvgChangedOnly.addEventListener("change", renderTvgPreviewTable);
els.chkTvgDupOnly.addEventListener("change", renderTvgPreviewTable);
els.tvgPreviewSearch.addEventListener("input", renderTvgPreviewTable);

let sampleDebounce = null;
function scheduleSamplePreview() {
  clearTimeout(sampleDebounce);
  sampleDebounce = setTimeout(previewTvgRules, 220);
}
els.tvgSampleName.addEventListener("input", scheduleSamplePreview);
els.tvgSampleId.addEventListener("input", scheduleSamplePreview);

els.btnTvgReset.addEventListener("click", () => {
  els.tvgRulesEditor.value = state.tvgDefaultText;
  state.tvgRulesList = parseTvgDslToList(state.tvgDefaultText);
  renderTvgVisualList();
  previewTvgRules();
  showToast("已恢复默认规则（未保存）");
});

els.btnTvgSave.addEventListener("click", async () => {
  try {
    const textToSave = getCurrentTvgRulesText();
    const res = await fetch("/api/tvg-rules", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rules_text: textToSave }),
    });
    const data = await res.json();
    if (!res.ok) {
      els.tvgRuleError.textContent = data.detail || "规则语法错误";
      els.tvgRuleError.classList.remove("hidden");
      return;
    }
    els.tvgRuleError.classList.add("hidden");
    els.tvgRulesEditor.value = data.rules_text;
    state.tvgRulesList = parseTvgDslToList(data.rules_text);
    renderTvgVisualList();
    await previewTvgRules();
    showToast(`已保存 ${data.rule_count} 条台名规则`);
  } catch (err) {
    showToast(`保存失败：${err.message}`);
  }
});

// ---------------------------------------------------------------------------
// Group Rules (Visual + DSL + Live Preview)
// ---------------------------------------------------------------------------
function parseGroupDslToList(text) {
  const list = [];
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const colon = line.indexOf(":");
    if (colon === -1) continue;
    const kind = line.slice(0, colon).trim().toLowerCase();
    const body = line.slice(colon + 1).trim();
    if (kind === "default") {
      list.push({ kind: "default", left: body, right: "" });
    } else if (["contains", "exact", "id", "regex"].includes(kind)) {
      const arrow = body.indexOf("=>");
      const left = arrow === -1 ? body : body.slice(0, arrow).trim();
      const right = arrow === -1 ? "" : body.slice(arrow + 2).trim();
      list.push({ kind, left, right });
    }
  }
  return list;
}

function serializeGroupListToDsl(list) {
  return (
    list
      .filter((r) => (r.left || "").trim())
      .map((r) => {
        if (r.kind === "default") return `default: ${r.left.trim()}`;
        return `${r.kind}: ${r.left.trim()} => ${(r.right || "").trim()}`;
      })
      .join("\n") + "\n"
  );
}

function getCurrentGroupRulesText() {
  return state.grpTextMode
    ? els.grpRulesEditor.value
    : serializeGroupListToDsl(state.grpRulesList);
}

function updateGroupAddBarInputs() {
  const isDefault = els.grpNewKind.value === "default";
  els.grpNewRight.classList.toggle("hidden", isDefault);
  if (isDefault) {
    els.grpNewLeft.placeholder = "默认分组名（如 其他频道）";
  } else if (els.grpNewKind.value === "id") {
    els.grpNewLeft.placeholder = "频道号 (如 8)";
    els.grpNewRight.placeholder = "分组名 (如 央视频道)";
  } else {
    els.grpNewLeft.placeholder = "匹配内容（如 CCTV / 卫视）";
    els.grpNewRight.placeholder = "分组名（如 央视频道）";
  }
}

function renderGroupVisualList() {
  els.btnGrpMode.textContent = state.grpTextMode ? "切换可视化编辑" : "切换文本编辑";
  els.grpVisualContainer.classList.toggle("hidden", state.grpTextMode);
  els.grpTextContainer.classList.toggle("hidden", !state.grpTextMode);
  if (state.grpTextMode) return;

  els.grpRuleList.innerHTML = "";
  if (!state.grpRulesList.length) {
    els.grpRuleList.innerHTML = '<div class="empty-state">暂无分组规则</div>';
    return;
  }

  state.grpRulesList.forEach((rule, index) => {
    const row = document.createElement("div");
    row.className = "tvg-rule-row";
    row.draggable = true;

    row.addEventListener("dragstart", () => {
      state.grpDragIndex = index;
      row.classList.add("dragging");
    });
    row.addEventListener("dragend", () => {
      row.classList.remove("dragging");
      state.grpDragIndex = null;
    });
    row.addEventListener("dragover", (e) => {
      if (state.grpDragIndex !== null) e.preventDefault();
    });
    row.addEventListener("drop", (e) => {
      e.preventDefault();
      if (state.grpDragIndex === null || state.grpDragIndex === index) return;
      const [moved] = state.grpRulesList.splice(state.grpDragIndex, 1);
      state.grpRulesList.splice(index, 0, moved);
      renderGroupVisualList();
      scheduleGroupPreview();
    });

    const idxEl = document.createElement("span");
    idxEl.className = "sort-idx";
    idxEl.title = "拖拽排序";
    idxEl.textContent = String(index + 1);

    const kindSelect = document.createElement("select");
    [
      ["contains", "contains 包含"],
      ["exact", "exact 精确"],
      ["id", "id 频道号"],
      ["regex", "regex 正则"],
      ["default", "default 默认"],
    ].forEach(([val, label]) => {
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = label;
      if (val === rule.kind) opt.selected = true;
      kindSelect.appendChild(opt);
    });
    kindSelect.addEventListener("change", (e) => {
      state.grpRulesList[index].kind = e.target.value;
      renderGroupVisualList();
      scheduleGroupPreview();
    });

    const inputsWrap = document.createElement("div");
    inputsWrap.className =
      rule.kind === "default" ? "tvg-rule-inputs single" : "tvg-rule-inputs";

    const leftInput = document.createElement("input");
    leftInput.type = "text";
    leftInput.value = rule.left;
    leftInput.addEventListener("input", (e) => {
      state.grpRulesList[index].left = e.target.value;
      scheduleGroupPreview();
    });
    inputsWrap.appendChild(leftInput);

    if (rule.kind !== "default") {
      const arrow = document.createElement("span");
      arrow.className = "tvg-arrow";
      arrow.textContent = "=>";
      const rightInput = document.createElement("input");
      rightInput.type = "text";
      rightInput.value = rule.right;
      rightInput.addEventListener("input", (e) => {
        state.grpRulesList[index].right = e.target.value;
        scheduleGroupPreview();
      });
      inputsWrap.append(arrow, rightInput);
    }

    const actions = document.createElement("div");
    actions.className = "sort-row-actions";

    const btnUp = document.createElement("button");
    btnUp.className = "btn btn-ghost btn-sm";
    btnUp.textContent = "↑";
    btnUp.disabled = index === 0;
    btnUp.addEventListener("click", () => {
      [state.grpRulesList[index - 1], state.grpRulesList[index]] = [
        state.grpRulesList[index],
        state.grpRulesList[index - 1],
      ];
      renderGroupVisualList();
      scheduleGroupPreview();
    });

    const btnDown = document.createElement("button");
    btnDown.className = "btn btn-ghost btn-sm";
    btnDown.textContent = "↓";
    btnDown.disabled = index === state.grpRulesList.length - 1;
    btnDown.addEventListener("click", () => {
      [state.grpRulesList[index + 1], state.grpRulesList[index]] = [
        state.grpRulesList[index],
        state.grpRulesList[index + 1],
      ];
      renderGroupVisualList();
      scheduleGroupPreview();
    });

    const btnDel = document.createElement("button");
    btnDel.className = "btn btn-danger btn-sm";
    btnDel.textContent = "删";
    btnDel.addEventListener("click", () => {
      state.grpRulesList.splice(index, 1);
      renderGroupVisualList();
      scheduleGroupPreview();
    });

    actions.append(btnUp, btnDown, btnDel);
    row.append(idxEl, kindSelect, inputsWrap, actions);
    els.grpRuleList.appendChild(row);
  });
}

async function loadGroupRules() {
  try {
    const res = await fetch("/api/group-rules");
    const data = await res.json();
    els.grpRulesEditor.value = data.rules_text || "";
    state.grpRulesList = parseGroupDslToList(data.rules_text || "");
    els.grpRuleError.classList.add("hidden");
    updateGroupAddBarInputs();
    renderGroupVisualList();
    await previewGroupRules();
  } catch {
    showToast("加载分组规则失败");
  }
}

async function previewGroupRules() {
  try {
    const res = await fetch("/api/group-rules/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        rules_text: getCurrentGroupRulesText(),
        sample_name: els.grpSampleName.value.trim(),
        sample_id: els.grpSampleId.value.trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      els.grpRuleError.textContent = data.detail || "规则语法错误";
      els.grpRuleError.classList.remove("hidden");
      return;
    }
    els.grpRuleError.classList.add("hidden");
    state.grpPreviewItems = data.items || [];
    const groups = Object.entries(data.group_counts || {});
    els.grpPreviewStats.textContent = `共 ${data.total} 个频道 · ${groups.length} 个分组`;
    els.grpSampleOutput.textContent =
      data.sample_result !== null && data.sample_result !== undefined
        ? `→ ${data.sample_result}`
        : "→ -";

    const currentFilter = els.grpPreviewFilter.value;
    els.grpPreviewFilter.innerHTML = '<option value="">全部分组</option>';
    groups
      .sort((a, b) => b[1] - a[1])
      .forEach(([grp, count]) => {
        const opt = document.createElement("option");
        opt.value = grp;
        opt.textContent = `${grp} (${count})`;
        if (grp === currentFilter) opt.selected = true;
        els.grpPreviewFilter.appendChild(opt);
      });

    renderGroupPreviewTable();
  } catch {
    showToast("分组试算失败");
  }
}

function renderGroupPreviewTable() {
  const kw = els.grpPreviewSearch.value.trim().toLowerCase();
  const grpFilter = els.grpPreviewFilter.value;
  const rows = state.grpPreviewItems.filter((item) => {
    if (grpFilter && item.group_title !== grpFilter) return false;
    if (!kw) return true;
    return (
      item.tvg_name.toLowerCase().includes(kw) ||
      item.channel_name.toLowerCase().includes(kw) ||
      item.group_title.toLowerCase().includes(kw) ||
      item.tvg_id.includes(kw)
    );
  });

  if (!rows.length) {
    els.grpPreviewTbody.innerHTML = '<tr><td colspan="3" class="empty-state">无匹配频道</td></tr>';
    return;
  }

  els.grpPreviewTbody.innerHTML = "";
  for (const item of rows) {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.className = "log-muted";
    tdId.textContent = item.tvg_id || "-";

    const tdName = document.createElement("td");
    tdName.textContent = item.tvg_name;

    const tdGrp = document.createElement("td");
    tdGrp.className = "preview-changed";
    tdGrp.textContent = item.group_title;

    tr.append(tdId, tdName, tdGrp);
    els.grpPreviewTbody.appendChild(tr);
  }
}

els.grpNewKind.addEventListener("change", updateGroupAddBarInputs);

els.formGrpAdd.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const kind = els.grpNewKind.value;
  const left = els.grpNewLeft.value.trim();
  const right = els.grpNewRight.value.trim();
  if (!left) return;
  state.grpRulesList.push({ kind, left, right: kind === "default" ? "" : right });
  els.grpNewLeft.value = "";
  els.grpNewRight.value = "";
  renderGroupVisualList();
  previewGroupRules();
});

els.btnGrpMode.addEventListener("click", () => {
  if (!state.grpTextMode) {
    els.grpRulesEditor.value = serializeGroupListToDsl(state.grpRulesList);
    state.grpTextMode = true;
  } else {
    state.grpRulesList = parseGroupDslToList(els.grpRulesEditor.value);
    state.grpTextMode = false;
  }
  renderGroupVisualList();
  previewGroupRules();
});

els.btnGrpPreview.addEventListener("click", previewGroupRules);
els.grpPreviewFilter.addEventListener("change", renderGroupPreviewTable);
els.grpPreviewSearch.addEventListener("input", renderGroupPreviewTable);

let grpDebounce = null;
function scheduleGroupPreview() {
  clearTimeout(grpDebounce);
  grpDebounce = setTimeout(previewGroupRules, 220);
}
els.grpSampleName.addEventListener("input", scheduleGroupPreview);
els.grpSampleId.addEventListener("input", scheduleGroupPreview);

els.btnGrpSave.addEventListener("click", async () => {
  try {
    const textToSave = getCurrentGroupRulesText();
    const res = await fetch("/api/group-rules", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rules_text: textToSave }),
    });
    const data = await res.json();
    if (!res.ok) {
      els.grpRuleError.textContent = data.detail || "规则语法错误";
      els.grpRuleError.classList.remove("hidden");
      return;
    }
    els.grpRuleError.classList.add("hidden");
    els.grpRulesEditor.value = data.rules_text;
    state.grpRulesList = parseGroupDslToList(data.rules_text);
    renderGroupVisualList();
    await previewGroupRules();
    showToast(`已保存 ${data.rule_count} 条分组规则`);
  } catch (err) {
    showToast(`保存失败：${err.message}`);
  }
});

// ---------------------------------------------------------------------------
// M3U Profiles Management
// ---------------------------------------------------------------------------
function updateProfileStreamFields() {
  const isMul = els.pfStreamType.value === "multicast";
  els.pfUnicastFields.classList.toggle("hidden", isMul);
  els.pfMulticastFields.classList.toggle("hidden", !isMul);
}

function updateProfileSubscribeUrl() {
  const name = els.pfName.value.trim();
  const isAllMul =
    els.pfStreamType.value === "multicast" && els.pfArea.value === "all";
  const isAllFmt = els.pfPlayerFormat.value === "all";
  let filename = els.pfFilename.value.trim() || (name ? `${name}.m3u` : "");
  if (filename) {
    let stem = filename.endsWith(".m3u") ? filename.slice(0, -4) : filename;
    if (isAllMul && !stem.includes("{area}")) {
      stem = `${stem}-{area}`;
    } else if (!isAllMul && stem.includes("{area}")) {
      stem = stem.replaceAll("{area}", els.pfArea.value || "taian");
    }
    if (isAllFmt && !stem.includes("{format}")) {
      stem = `${stem}-{format}`;
    } else if (!isAllFmt && stem.includes("{format}")) {
      stem = stem.replaceAll("{format}", els.pfPlayerFormat.value || "aptv");
    }
    filename = `${stem}.m3u`;
  }
  els.profileSubscribeUrl.textContent = filename
    ? `${window.location.origin}/m3u/${filename}`
    : "-";
}

async function loadProfiles(selectName = null) {
  try {
    const res = await fetch("/api/profiles");
    const data = await res.json();
    state.profiles = data.profiles || [];
    state.profileAreas = data.areas || [];
    state.profileChannels = data.channels || [];

    els.pfArea.innerHTML = "";
    const allOpt = document.createElement("option");
    allOpt.value = "all";
    allOpt.textContent = "全部地市 (all)";
    els.pfArea.appendChild(allOpt);
    state.profileAreas.forEach((area) => {
      const opt = document.createElement("option");
      opt.value = area;
      opt.textContent = formatAreaLabel(area);
      els.pfArea.appendChild(opt);
    });

    if (selectName) {
      state.selectedProfileName = selectName;
    } else if (
      !state.selectedProfileName ||
      !state.profiles.some((p) => p.name === state.selectedProfileName)
    ) {
      state.selectedProfileName = state.profiles[0]?.name || null;
    }

    renderProfileNav();
    const current = state.profiles.find((p) => p.name === state.selectedProfileName);
    if (current) {
      fillProfileForm(current);
    } else {
      fillProfileForm(null);
    }
  } catch {
    showToast("加载 M3U Profile 失败");
  }
}

function renderProfileNav() {
  els.profileNav.innerHTML = "";
  if (!state.profiles.length) {
    els.profileNav.innerHTML = '<div class="empty-state">暂无 Profile</div>';
    return;
  }
  for (const pf of state.profiles) {
    const btn = document.createElement("button");
    btn.className = `config-nav-item${pf.name === state.selectedProfileName ? " active" : ""}`;
    const areaLabel =
      pf.area === "all" ? "全部地市" : AREA_LABELS[pf.area] || pf.area;
    const fmtLabel =
      pf.player_format === "all" ? "全部格式" : pf.player_format || "aptv";
    const queryTag = pf.keep_unicast_query ? " · 带参数" : "";
    const metaText =
      pf.stream_type === "multicast"
        ? `组播 · ${areaLabel}${queryTag} · ${fmtLabel}`
        : `单播${queryTag} · ${fmtLabel}`;
    btn.innerHTML = `<strong>${pf.name}</strong><small>${metaText}</small>`;
    btn.addEventListener("click", () => {
      state.selectedProfileName = pf.name;
      renderProfileNav();
      fillProfileForm(pf);
    });
    els.profileNav.appendChild(btn);
  }
}

function fillProfileForm(pf) {
  if (!pf) {
    els.profileEditorTitle.textContent = "新建 M3U Profile";
    els.pfName.value = "";
    els.pfFilename.value = "";
    els.pfStreamType.value = "unicast";
    els.pfArea.value = "taian";
    els.pfPlayerFormat.value = "aptv";
    els.pfLivePrefix.value = "";
    els.pfCatchupPrefix.value = "";
    els.pfUdpxy.value = "";
    els.pfEnableCatchup.checked = true;
    els.pfKeepQuery.checked = false;
    els.pfEnabled.checked = true;
    state.editingExcludeIds = new Set();
  } else {
    els.profileEditorTitle.textContent = pf.name;
    els.pfName.value = pf.name;
    els.pfFilename.value = pf.output_filename || "";
    els.pfStreamType.value = pf.stream_type || "unicast";
    els.pfArea.value = pf.area || "taian";
    els.pfPlayerFormat.value =
      pf.player_format === "standard" ? "aptv" : pf.player_format || "aptv";
    els.pfLivePrefix.value = pf.live_rtsp_prefix || "";
    els.pfCatchupPrefix.value = pf.catchup_rtsp_prefix || "";
    els.pfUdpxy.value = pf.udpxy_base_url || "";
    els.pfEnableCatchup.checked = !!pf.enable_catchup;
    els.pfKeepQuery.checked = !!pf.keep_unicast_query;
    els.pfEnabled.checked = !!pf.enabled;
    state.editingExcludeIds = new Set((pf.exclude_ids || []).map(String));
  }
  updateProfileStreamFields();
  updateProfileSubscribeUrl();
  renderExcludeGrid();
}

function renderExcludeGrid() {
  const kw = els.pfExcludeSearch.value.trim().toLowerCase();
  const onlyExcluded = els.pfExcludeOnly.checked;
  const onlyDup = els.pfDupOnly.checked;

  const tvgCounts = {};
  for (const ch of state.profileChannels) {
    tvgCounts[ch.tvg_name] = (tvgCounts[ch.tvg_name] || 0) + 1;
  }
  const dupGroupCount = Object.values(tvgCounts).filter((c) => c > 1).length;
  els.pfExcludeCount.textContent = `已排除 ${state.editingExcludeIds.size} 个 · ${dupGroupCount} 组重名`;

  let list = state.profileChannels.filter((ch) => {
    const isEx = state.editingExcludeIds.has(ch.user_channel_id);
    if (onlyExcluded && !isEx) return false;
    if (onlyDup && (tvgCounts[ch.tvg_name] || 0) <= 1) return false;
    if (!kw) return true;
    return (
      ch.user_channel_id.includes(kw) ||
      ch.tvg_name.toLowerCase().includes(kw) ||
      ch.channel_name.toLowerCase().includes(kw) ||
      ch.group_title.toLowerCase().includes(kw)
    );
  });

  if (onlyDup) {
    list = [...list].sort((a, b) => a.tvg_name.localeCompare(b.tvg_name, "zh-CN"));
  }

  els.pfExcludeGrid.innerHTML = "";
  if (!list.length) {
    els.pfExcludeGrid.innerHTML = '<div class="empty-state">无匹配频道</div>';
    return;
  }

  for (const ch of list) {
    const isEx = state.editingExcludeIds.has(ch.user_channel_id);
    const label = document.createElement("label");
    label.className = `exclude-chip${isEx ? " excluded" : ""}`;
    label.title = `#${ch.user_channel_id} ${ch.tvg_name} / 原名: ${ch.channel_name} (${ch.group_title})`;

    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = isEx;
    cb.addEventListener("change", () => {
      if (cb.checked) {
        state.editingExcludeIds.add(ch.user_channel_id);
      } else {
        state.editingExcludeIds.delete(ch.user_channel_id);
      }
      renderExcludeGrid();
    });

    const num = document.createElement("span");
    num.className = "ch-num";
    num.textContent = `#${ch.user_channel_id}`;

    const name = document.createElement("span");
    name.className = "ch-name";
    name.textContent =
      tvgCounts[ch.tvg_name] > 1 && ch.channel_name !== ch.tvg_name
        ? `${ch.tvg_name} (${ch.channel_name})`
        : ch.tvg_name;

    label.append(cb, num, name);
    els.pfExcludeGrid.appendChild(label);
  }
}

els.pfStreamType.addEventListener("change", () => {
  updateProfileStreamFields();
  updateProfileSubscribeUrl();
});
els.pfArea.addEventListener("change", updateProfileSubscribeUrl);
els.pfPlayerFormat.addEventListener("change", updateProfileSubscribeUrl);
els.pfName.addEventListener("input", updateProfileSubscribeUrl);
els.pfFilename.addEventListener("input", updateProfileSubscribeUrl);
els.pfExcludeSearch.addEventListener("input", renderExcludeGrid);
els.pfExcludeOnly.addEventListener("change", renderExcludeGrid);
els.pfDupOnly.addEventListener("change", renderExcludeGrid);

els.btnProfileNew.addEventListener("click", () => {
  state.selectedProfileName = null;
  renderProfileNav();
  fillProfileForm(null);
  els.pfName.focus();
});

els.btnProfileCopyUrl.addEventListener("click", async () => {
  const url = els.profileSubscribeUrl.textContent;
  if (!url || url === "-") return;
  try {
    await navigator.clipboard.writeText(url);
    showToast("订阅链接已复制");
  } catch {
    showToast("复制失败");
  }
});

els.btnProfileSave.addEventListener("click", async () => {
  const payload = {
    original_name: state.selectedProfileName,
    name: els.pfName.value.trim(),
    output_filename: els.pfFilename.value.trim(),
    stream_type: els.pfStreamType.value,
    area: els.pfArea.value,
    player_format: els.pfPlayerFormat.value,
    live_rtsp_prefix: els.pfLivePrefix.value.trim(),
    catchup_rtsp_prefix: els.pfCatchupPrefix.value.trim(),
    udpxy_base_url: els.pfUdpxy.value.trim(),
    enable_catchup: els.pfEnableCatchup.checked,
    keep_unicast_query: els.pfKeepQuery.checked,
    enabled: els.pfEnabled.checked,
    exclude_ids: Array.from(state.editingExcludeIds),
  };
  if (!payload.name) {
    showToast("请填写 Profile 名称");
    return;
  }
  try {
    const res = await fetch("/api/profiles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "保存失败");
    await loadProfiles(data.name);
    showToast(`已保存 Profile: ${data.name}`);
  } catch (err) {
    showToast(err.message);
  }
});

els.btnProfileDelete.addEventListener("click", async () => {
  if (!state.selectedProfileName) return;
  try {
    const res = await fetch(`/api/profiles/${encodeURIComponent(state.selectedProfileName)}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error("删除失败");
    showToast(`已删除 ${state.selectedProfileName}`);
    state.selectedProfileName = null;
    await loadProfiles();
  } catch (err) {
    showToast(err.message);
  }
});

els.btnProfileGenerate.addEventListener("click", async () => {
  const name = els.pfName.value.trim();
  if (!name) return;
  try {
    const res = await fetch(`/api/profiles/${encodeURIComponent(name)}/generate`, {
      method: "POST",
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "生成失败");
    refreshStatus();
    if (data.file_count && data.file_count > 1) {
      showToast(`已生成 ${data.file_count} 个 M3U 文件（每份 ${data.channel_count} 频道）`);
    } else {
      showToast(`已生成 ${data.output_filename}（${data.channel_count} 频道）`);
    }
  } catch (err) {
    showToast(err.message);
  }
});

els.btnProfileGenAll.addEventListener("click", async () => {
  try {
    const res = await fetch("/api/profiles/generate-all", { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "批量生成失败");
    refreshStatus();
    showToast(`已批量生成 ${data.count} 个 Profile`);
  } catch (err) {
    showToast(err.message);
  }
});

// ---------------------------------------------------------------------------
// Channel Changes History
// ---------------------------------------------------------------------------
async function loadChanges() {
  try {
    const res = await fetch("/api/changes");
    const data = await res.json();
    state.changes = data.changes || [];
    state.changesMarkdown = data.markdown || "";
    if (!els.changeNewDate.value) {
      els.changeNewDate.value = new Date().toISOString().slice(0, 10);
    }
    renderChangesList();
  } catch {
    showToast("加载变更记录失败");
  }
}

function renderChangesList() {
  els.changesCount.textContent = `${state.changes.length} 条记录`;
  els.changesList.innerHTML = "";
  if (!state.changes.length) {
    els.changesList.innerHTML = '<div class="empty-state">暂无变更记录</div>';
    return;
  }

  for (const item of state.changes) {
    const row = document.createElement("div");
    row.className = "change-row";

    const dateInput = document.createElement("input");
    dateInput.type = "text";
    dateInput.value = item.change_date;

    const summaryInput = document.createElement("input");
    summaryInput.type = "text";
    summaryInput.value = item.summary;

    const actions = document.createElement("div");
    actions.className = "sort-row-actions";

    const btnSave = document.createElement("button");
    btnSave.className = "btn btn-secondary btn-sm";
    btnSave.textContent = "保存";
    btnSave.addEventListener("click", async () => {
      try {
        const res = await fetch(`/api/changes/${item.id}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            change_date: dateInput.value.trim(),
            summary: summaryInput.value.trim(),
          }),
        });
        if (!res.ok) throw new Error("保存失败");
        await loadChanges();
        showToast("已更新变更记录");
      } catch (err) {
        showToast(err.message);
      }
    });

    const btnDel = document.createElement("button");
    btnDel.className = "btn btn-danger btn-sm";
    btnDel.textContent = "删除";
    btnDel.addEventListener("click", async () => {
      try {
        const res = await fetch(`/api/changes/${item.id}`, { method: "DELETE" });
        if (!res.ok) throw new Error("删除失败");
        await loadChanges();
        showToast("已删除该条记录");
      } catch (err) {
        showToast(err.message);
      }
    });

    actions.append(btnSave, btnDel);
    row.append(dateInput, summaryInput, actions);
    els.changesList.appendChild(row);
  }
}

els.btnChangesReload.addEventListener("click", loadChanges);
els.btnChangesCopyMd.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(state.changesMarkdown || "");
    showToast("Markdown 表格已复制");
  } catch {
    showToast("复制失败");
  }
});

els.formChangeAdd.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const res = await fetch("/api/changes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        change_date: els.changeNewDate.value.trim(),
        summary: els.changeNewSummary.value.trim(),
      }),
    });
    if (!res.ok) throw new Error("新增失败");
    els.changeNewSummary.value = "";
    await loadChanges();
    showToast("已新增变更记录");
  } catch (err) {
    showToast(err.message);
  }
});

// Initial load
refreshStatus();
refreshHistory();
