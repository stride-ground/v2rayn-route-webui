/* v2rayN 路由管理 WebUI 前端逻辑：原生 JS，无外网请求。 */
"use strict";

const state = {
  locations: [],
  selectedLocationId: null,
  profiles: [],
  selectedSourceProfileId: null,
  editSourceId: null,
  serverDown: false,
  detail: null,
  sites: [],
  v2raynRunning: false,
  dbPath: null,
  busy: false,
};

function $(id) { return document.getElementById(id); }

async function api(path, method, body) {
  const opts = { method: method || "GET", headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json; charset=utf-8";
    opts.body = JSON.stringify(body);
  }
  const resp = await fetch(path, opts);
  let data = null;
  try { data = await resp.json(); } catch (e) { /* 保持 null */ }
  if (!resp.ok) {
    const err = new Error((data && data.message) || ("请求失败（HTTP " + resp.status + "）"));
    err.code = data && data.code;
    throw err;
  }
  return data;
}

function showBanner(text, kind) {
  const el = $("banner-msg");
  el.textContent = text;
  el.className = "banner " + (kind || "info");
}
function hideBanner() {
  $("banner-msg").className = "banner hidden";
}

function setBusy(busy) {
  state.busy = busy;
  if (state.serverDown) busy = true;
  document.querySelectorAll("button").forEach(b => {
    if (b.closest("#confirm-dialog")) return;
    b.disabled = busy;
  });
  const sel = $("location-select");
  if (sel) sel.disabled = busy;
}

async function run(fn) {
  if (state.busy) return;
  setBusy(true);
  hideBanner();
  try {
    await fn();
  } catch (e) {
    showBanner(e.message || String(e), "error");
  } finally {
    setBusy(false);
  }
}

/* ---------- 位置区块 ---------- */

function renderLocations() {
  const sel = $("location-select");
  sel.innerHTML = "";
  if (!state.locations.length) {
    const opt = document.createElement("option");
    opt.textContent = "（尚无保存的位置）";
    opt.value = "";
    sel.appendChild(opt);
  } else {
    state.locations.forEach(loc => {
      const opt = document.createElement("option");
      opt.value = loc.id;
      opt.textContent = loc.name;
      sel.appendChild(opt);
    });
    sel.value = state.selectedLocationId || state.locations[0].id;
  }
  updateLocationPreview(sel.value);
}

function updateLocationPreview(id) {
  const current = state.locations.find(l => l.id === id);
  $("location-resolved").textContent = current
    ? ("解析路径：" + current.resolved_db_path)
    : "新增位置后此处显示解析出的 guiNDB.db 路径";
}

function clearLocationForm() {
  state.editSourceId = null;
  $("location-name").value = "";
  $("location-path").value = "";
}

async function refreshState() {
  const data = await api("/api/state");
  state.locations = data.locations || [];
  state.selectedLocationId = data.last_location_id;
  state.v2raynRunning = !!data.v2rayn_running;
  $("banner-running").className = state.v2raynRunning ? "banner warn" : "banner hidden";
  $("backup-time").textContent = data.last_backup_at || "尚无备份";
  renderLocations();
}

async function selectLocation(id) {
  await api("/api/locations/" + encodeURIComponent(id) + "/select", "POST", {});
  state.selectedLocationId = id;
  renderLocations();
  await inspect(false);
}

async function inspect(keepSelection) {
  if (!state.selectedLocationId) return;
  const data = await api("/api/inspect", "POST", { location_id: state.selectedLocationId });
  state.profiles = data.profiles || [];
  state.dbPath = data.db_path;
  state.v2raynRunning = !!data.v2rayn_running;
  $("banner-running").className = state.v2raynRunning ? "banner warn" : "banner hidden";
  if (!keepSelection) {
    state.selectedSourceProfileId = guessSourceProfile();
  }
  renderProfiles();
  if (state.selectedSourceProfileId) {
    await inspectDetail();
  } else {
    state.detail = null;
    state.sites = [];
    renderSites();
    renderRules();
  }
}

function guessSourceProfile() {
  const activeCopy = state.profiles.find(p => p.is_active && p.is_managed_copy);
  if (activeCopy) {
    const src = state.profiles.find(p => !p.is_managed_copy && (p.remarks + "-WebUI托管") === activeCopy.remarks);
    if (src) return src.id;
  }
  const active = state.profiles.find(p => p.is_active && !p.is_managed_copy);
  if (active) return active.id;
  const cn = state.profiles.find(p => !p.is_managed_copy && p.remarks.indexOf("绕过大陆") >= 0);
  if (cn) return cn.id;
  const first = state.profiles.find(p => !p.is_managed_copy);
  return first ? first.id : null;
}

async function inspectDetail() {
  const data = await api("/api/inspect", "POST", {
    location_id: state.selectedLocationId,
    profile_id: state.selectedSourceProfileId,
  });
  state.detail = data.detail;
  state.sites = (data.detail && data.detail.script_domains) ? data.detail.script_domains.slice() : [];
  renderSites();
  renderRules();
}

function renderProfiles() {
  const tbody = document.querySelector("#profile-table tbody");
  tbody.innerHTML = "";
  $("profiles-empty").className = state.profiles.length ? "muted hidden" : "muted";
  state.profiles.forEach(p => {
    const tr = document.createElement("tr");
    if (p.id === state.selectedSourceProfileId) tr.className = "selected";
    const status = [];
    if (p.is_active) status.push("active");
    if (p.parse_error) status.push("读取失败");
    const type = p.is_managed_copy ? "托管副本" : "原始/其他";
    [p.remarks, String(p.rule_count), status.join(" ") || "-", type].forEach(text => {
      const td = document.createElement("td");
      td.textContent = text;
      tr.appendChild(td);
    });
    tr.addEventListener("click", () => run(async () => {
      if (p.is_managed_copy) {
        showBanner("请选择源方案而不是托管副本；脚本会自动找到对应副本。", "info");
        return;
      }
      state.selectedSourceProfileId = p.id;
      renderProfiles();
      await inspectDetail();
    }));
    tbody.appendChild(tr);
  });
}

/* ---------- 自定义网站 ---------- */

function renderSites() {
  const ul = $("site-list");
  ul.innerHTML = "";
  if (!state.sites.length) {
    const li = document.createElement("li");
    li.className = "muted";
    li.textContent = "（空）添加域名后在此显示；写入时以该列表为完整目标状态";
    ul.appendChild(li);
    return;
  }
  state.sites.forEach((host, idx) => {
    const li = document.createElement("li");
    const span = document.createElement("span");
    span.textContent = host;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "删除";
    btn.className = "danger-outline small";
    btn.addEventListener("click", () => {
      state.sites.splice(idx, 1);
      renderSites();
    });
    li.appendChild(span);
    li.appendChild(btn);
    ul.appendChild(li);
  });
}

function addSitesFromText(text) {
  const added = [];
  text.split(/\r?\n/).forEach(line => {
    const v = line.trim();
    if (v && !state.sites.includes(v)) {
      state.sites.push(v);
      added.push(v);
    }
  });
  if (added.length) renderSites();
  return added.length;
}

/* ---------- 规则分类视图 ---------- */

const CATEGORY_LABELS = {
  script: "脚本添加",
  inherited: "原生/继承",
  manual: "手动/其他",
};

function renderRules() {
  const box = $("rules-groups");
  box.innerHTML = "";
  if (!state.detail) {
    $("rules-empty").className = "muted";
    $("rules-context").textContent = "";
    return;
  }
  $("rules-empty").className = "muted hidden";
  const d = state.detail;
  $("rules-context").textContent =
    "正在查看方案「" + d.remarks + "」" + (d.is_managed_copy ? "（托管副本）" : "") +
    (d.source_remarks ? "，源方案「" + d.source_remarks + "」" : "");

  ["script", "inherited", "manual"].forEach(cat => {
    const items = (d.rules || []).filter(r => r.category === cat);
    const h = document.createElement("h3");
    h.textContent = CATEGORY_LABELS[cat] + "（" + items.length + "）";
    box.appendChild(h);
    if (!items.length) {
      const p = document.createElement("p");
      p.className = "muted";
      p.textContent = "（无）";
      box.appendChild(p);
      return;
    }
    const table = document.createElement("table");
    table.className = cat === "script" ? "rules script" : "rules";
    const thead = document.createElement("thead");
    thead.innerHTML = "<tr><th>remarks</th><th>outboundTag</th><th>domain/ip 摘要</th><th>enabled</th></tr>";
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    items.forEach(item => {
      const tr = document.createElement("tr");
      const summary = [item.domain_summary, item.ip_summary].filter(x => x).join("；") || "-";
      [item.remarks || "-", item.outboundTag || "-", summary, item.enabled === false ? "false" : "true"].forEach(text => {
        const td = document.createElement("td");
        td.textContent = text;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    box.appendChild(table);
  });
}

/* ---------- 确认对话框 ---------- */

function openConfirm(title, bodyHtml, showRisk) {
  return new Promise(resolve => {
    const dlg = $("confirm-dialog");
    $("confirm-title").textContent = title;
    $("confirm-body").innerHTML = bodyHtml;
    $("risk-row").className = showRisk ? "" : "hidden";
    $("risk-checkbox").checked = false;
    const ok = $("confirm-ok");
    const cancel = $("confirm-cancel");
    function cleanup(result) {
      ok.removeEventListener("click", onOk);
      cancel.removeEventListener("click", onCancel);
      dlg.close();
      resolve(result);
    }
    function onOk() { cleanup({ confirmed: true, risk: $("risk-checkbox").checked }); }
    function onCancel() { cleanup({ confirmed: false, risk: false }); }
    ok.addEventListener("click", onOk);
    cancel.addEventListener("click", onCancel);
    dlg.showModal();
  });
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

/* ---------- 事件绑定 ---------- */

function bindEvents() {
  $("btn-loc-add").addEventListener("click", () => run(async () => {
    const name = $("location-name").value.trim();
    const input = $("location-path").value.trim();
    if (!input) { showBanner("请填写 v2rayN 位置路径", "error"); return; }
    const data = await api("/api/locations", "POST", { name: name, input_path: input });
    showBanner("位置已保存：" + data.location.resolved_db_path, "success");
    state.editSourceId = null;
    $("location-name").value = "";
    $("location-path").value = "";
    await refreshState();
    state.selectedLocationId = data.location.id;
    renderLocations();
    await inspect(false);
  }));

  $("btn-loc-verify").addEventListener("click", () => run(async () => {
    const input = $("location-path").value.trim();
    if (!input) { showBanner("请先填写要验证的路径", "error"); return; }
    const data = await api("/api/locations/verify", "POST", { input_path: input });
    showBanner("路径有效，解析到：" + data.resolved_db_path, "success");
  }));

  $("btn-loc-select").addEventListener("click", () => run(async () => {
    const id = $("location-select").value;
    if (!id) { showBanner("没有可选择的位置", "error"); return; }
    await selectLocation(id);
    showBanner("已选择位置并读取路由方案。", "success");
  }));

  $("location-select").addEventListener("change", () => run(async () => {
    const sel = $("location-select");
    const id = sel.value;
    updateLocationPreview(id);
    if (!id || id === state.selectedLocationId) return;
    const dirty = $("location-name").value.trim() || $("location-path").value.trim();
    if (dirty) {
      const answer = await openConfirm(
        "切换位置",
        "<p>当前输入尚未保存，切换配置会清空当前输入。是否确认切换？</p>",
        false
      );
      if (!answer.confirmed) {
        sel.value = state.selectedLocationId || "";
        updateLocationPreview(sel.value);
        return;
      }
    }
    clearLocationForm();
    await selectLocation(id);
  }));

  $("btn-loc-edit").addEventListener("click", () => run(async () => {
    const id = $("location-select").value;
    if (!id) { showBanner("没有可编辑的位置", "error"); return; }
    const current = state.locations.find(l => l.id === id);
    const name = $("location-name").value.trim();
    const input = $("location-path").value.trim();
    const body = {};
    if (name) body.name = name;
    if (input) body.input_path = input;
    if (!Object.keys(body).length) {
      $("location-name").value = current ? current.name : "";
      $("location-path").value = current ? current.input_path : "";
      state.editSourceId = id;
      showBanner("已把位置「" + (current ? current.name : id) + "」填入输入框，修改后再次点击「编辑」保存。", "info");
      return;
    }
    if (state.editSourceId && state.editSourceId !== id) {
      const src = state.locations.find(l => l.id === state.editSourceId);
      showBanner("已阻止可能的误操作：输入框内容是从位置「" + (src ? src.name : state.editSourceId) +
        "」原样填入的，而当前选中的是「" + (current ? current.name : id) +
        "」。如确要编辑当前选中的位置，请先手动修改输入框内容再保存；或清空输入框后重新点击「编辑」填入。", "error");
      return;
    }
    await api("/api/locations/" + encodeURIComponent(id), "PUT", body);
    showBanner("位置已更新。", "success");
    state.editSourceId = null;
    $("location-name").value = "";
    $("location-path").value = "";
    await refreshState();
  }));

  ["location-name", "location-path"].forEach(fid => {
    $(fid).addEventListener("input", () => { state.editSourceId = null; });
  });

  $("btn-loc-delete").addEventListener("click", () => run(async () => {
    const id = $("location-select").value;
    if (!id) { showBanner("没有可删除的位置", "error"); return; }
    const current = state.locations.find(l => l.id === id);
    const answer = await openConfirm(
      "删除位置",
      "<p>确定删除位置「" + escapeHtml(current ? current.name : id) + "」？只删除本工具的记录，不会修改 v2rayN。</p>",
      false
    );
    if (!answer.confirmed) return;
    await api("/api/locations/" + encodeURIComponent(id), "DELETE");
    showBanner("位置已删除。", "success");
    state.profiles = [];
    state.detail = null;
    state.sites = [];
    state.selectedSourceProfileId = null;
    await refreshState();
    renderProfiles();
    renderSites();
    renderRules();
  }));

  $("btn-loc-scan").addEventListener("click", () => run(async () => {
    const data = await api("/api/locations/scan-common", "POST", {});
    const box = $("scan-results");
    box.innerHTML = "";
    if (!data.candidates.length) {
      box.className = "muted";
      box.textContent = "常见位置未发现 guiNDB.db；便携版请手动输入路径。";
      return;
    }
    box.className = "";
    data.candidates.forEach(c => {
      const div = document.createElement("div");
      div.className = "scan-item";
      const span = document.createElement("span");
      span.textContent = c;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "使用该路径";
      btn.className = "small";
      btn.addEventListener("click", () => {
        $("location-path").value = c;
        state.editSourceId = null;
        box.className = "hidden";
      });
      div.appendChild(span);
      div.appendChild(btn);
      box.appendChild(div);
    });
  }));

  $("btn-site-add").addEventListener("click", () => {
    const v = $("site-input").value.trim();
    if (!v) return;
    if (state.sites.includes(v)) {
      showBanner("该输入已在列表中", "info");
      return;
    }
    state.sites.push(v);
    $("site-input").value = "";
    renderSites();
  });

  $("site-input").addEventListener("keydown", e => {
    if (e.key === "Enter") $("btn-site-add").click();
  });

  $("btn-site-batch-add").addEventListener("click", () => {
    const n = addSitesFromText($("site-batch").value);
    if (n) {
      $("site-batch").value = "";
      showBanner("已添加 " + n + " 条输入。", "success");
    }
  });

  $("btn-site-clear").addEventListener("click", () => {
    state.sites = [];
    renderSites();
  });

  $("btn-apply").addEventListener("click", () => run(async () => {
    if (!state.selectedLocationId || !state.selectedSourceProfileId) {
      showBanner("请先选择位置和源路由方案", "error");
      return;
    }
    const src = state.profiles.find(p => p.id === state.selectedSourceProfileId);
    const body =
      "<p>即将写入真实 v2rayN 数据库：</p>" +
      "<ul>" +
      "<li>数据库：<code>" + escapeHtml(state.dbPath || "") + "</code></li>" +
      "<li>源方案：「" + escapeHtml(src ? src.remarks : "") + "」</li>" +
      "<li>托管副本：「" + escapeHtml((src ? src.remarks : "") + "-WebUI托管") + "」（不存在则创建）</li>" +
      "<li>脚本域名：" + state.sites.length + " 条（完整目标状态" + (state.sites.length ? "" : "，空集合将移除脚本规则") + "）</li>" +
      "<li>写入前自动备份完整 RoutingItem 表</li>" +
      "</ul><p>写入后需重启 v2rayN 或重新切换路由方案才会生效。</p>";
    const answer = await openConfirm("确认写入 v2rayN", body, state.v2raynRunning);
    if (!answer.confirmed) return;
    const data = await api("/api/apply", "POST", {
      location_id: state.selectedLocationId,
      source_profile_id: state.selectedSourceProfileId,
      sites: state.sites,
      confirm: true,
      risk_acknowledged: answer.risk,
    });
    showBanner("写入成功，备份已生成。" + (data.restart_notice || ""), "success");
    await refreshState();
    await inspect(true);
  }));

  $("btn-restore").addEventListener("click", () => run(async () => {
    if (!state.selectedLocationId || !state.selectedSourceProfileId) {
      showBanner("请先选择位置和源路由方案", "error");
      return;
    }
    const src = state.profiles.find(p => p.id === state.selectedSourceProfileId);
    const body =
      "<p>一键恢复初始化将：</p>" +
      "<ul>" +
      "<li>把原方案「" + escapeHtml(src ? src.remarks : "") + "」重新设为 active</li>" +
      "<li>写入前自动备份完整 RoutingItem 表</li>" +
      "</ul>" +
      "<p>托管副本处理方式：</p>" +
      "<label><input type='radio' name='restore-mode' value='delete' checked> 删除托管副本（推荐，恢复初始状态）</label><br>" +
      "<label><input type='radio' name='restore-mode' value='keep'> 保留托管副本（停用但不删除）</label>";
    const answer = await openConfirm("确认恢复初始化", body, state.v2raynRunning);
    if (!answer.confirmed) return;
    const deleteManaged = !document.querySelector("input[name='restore-mode']:checked") ||
      document.querySelector("input[name='restore-mode']:checked").value === "delete";
    const data = await api("/api/restore", "POST", {
      location_id: state.selectedLocationId,
      source_profile_id: state.selectedSourceProfileId,
      delete_managed: deleteManaged,
      confirm: true,
      risk_acknowledged: answer.risk,
    });
    showBanner("恢复完成。" + (data.restart_notice || ""), "success");
    state.sites = [];
    await refreshState();
    await inspect(true);
  }));

  $("btn-shutdown").addEventListener("click", () => run(async () => {
    const answer = await openConfirm(
      "关闭后台服务",
      "<p>关闭后本页面将失去连接，需要重新启动服务才能继续使用。未保存的输入会丢失；已写入 v2rayN 的内容不受影响。是否确认关闭？</p>",
      false
    );
    if (!answer.confirmed) return;
    await api("/api/shutdown", "POST", {});
    state.serverDown = true;
    setBusy(false);
    showBanner("后台服务已关闭，可以直接关闭此页面。", "info");
  }));
}

document.addEventListener("DOMContentLoaded", () => {
  bindEvents();
  run(async () => {
    await refreshState();
    if (state.selectedLocationId) {
      await inspect(false);
    } else {
      renderProfiles();
      renderSites();
      renderRules();
    }
  });
});
