"use strict";

const $ = (id) => document.getElementById(id);
const state = { snapshot: null, busy: false, analyticsBusy: false, playing: false, timer: null, toastTimer: null };
const svgNS = "http://www.w3.org/2000/svg";

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) },
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `Request failed (${response.status}).`);
  return payload;
}

function setConnection(online) {
  const node = $("connection");
  node.className = `connection ${online ? "online" : "offline"}`;
  node.lastElementChild.textContent = online ? "Connected" : "Disconnected";
}

function showToast(message, isError = false) {
  const node = $("toast");
  node.textContent = message;
  node.className = `toast visible${isError ? " error" : ""}`;
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => { node.className = "toast"; }, 3200);
}

function svgElement(name, attributes = {}) {
  const node = document.createElementNS(svgNS, name);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, String(value)));
  return node;
}

function renderMap(snapshot) {
  const svg = $("arena");
  const { width, height, obstacles } = snapshot.grid;
  const cell = 46;
  const margin = 22;
  const mapWidth = width * cell + margin * 2;
  const mapHeight = height * cell + margin * 2;
  svg.setAttribute("viewBox", `0 0 ${mapWidth} ${mapHeight}`);
  svg.replaceChildren();
  const title = svgElement("title");
  title.textContent = "Live swarm arena";
  const desc = svgElement("desc");
  desc.textContent = `${snapshot.robots.length} robots, ${snapshot.tasks.length} missions, and ${obstacles.length} blocked cells on a ${width} by ${height} grid.`;
  svg.append(title, desc);

  const obstacleKeys = new Set(obstacles.map((point) => `${point.x},${point.y}`));
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const blocked = obstacleKeys.has(`${x},${y}`);
      svg.append(svgElement("rect", {
        x: margin + x * cell + 1, y: margin + y * cell + 1,
        width: cell - 2, height: cell - 2, rx: 5,
        class: blocked ? "obstacle-cell" : "grid-cell",
      }));
    }
  }

  snapshot.tasks.forEach((task) => {
    const cx = margin + task.position.x * cell + cell / 2;
    const cy = margin + task.position.y * cell + cell / 2;
    const colorClass = task.status === "completed" ? "task-completed" : task.status === "assigned" ? "task-assigned" : task.status === "cancelled" ? "task-cancelled" : "task-pending";
    const group = svgElement("g", { "aria-label": `Mission ${task.id}: ${task.status}` });
    group.append(svgElement("path", { d: `M ${cx} ${cy - 9} L ${cx + 9} ${cy} L ${cx} ${cy + 9} L ${cx - 9} ${cy} Z`, class: colorClass }));
    const label = svgElement("text", { x: cx, y: cy + 21, class: "task-label" });
    label.textContent = task.id;
    group.append(label);
    const tooltip = svgElement("title");
    tooltip.textContent = `${task.id} · ${task.status} · priority ${task.priority}`;
    group.append(tooltip);
    svg.append(group);
  });

  snapshot.robots.forEach((robot) => {
    const cx = margin + robot.position.x * cell + cell / 2;
    const cy = margin + robot.position.y * cell + cell / 2;
    const group = svgElement("g", { "aria-label": `Robot ${robot.id}: ${robot.status}` });
    group.append(svgElement("circle", { cx, cy, r: 15, class: "robot-glow" }));
    group.append(svgElement("circle", { cx, cy, r: 9, class: "robot-core" }));
    const label = svgElement("text", { x: cx, y: cy, class: "robot-label" });
    label.textContent = robot.id.slice(-2);
    group.append(label);
    const tooltip = svgElement("title");
    tooltip.textContent = `${robot.id} · ${robot.status} · battery ${robot.battery_percent}%`;
    group.append(tooltip);
    svg.append(group);
  });
  $("map-size").textContent = `${width} × ${height} GRID`;
  $("task-x").max = String(width - 1);
  $("task-y").max = String(height - 1);
}

function renderRobots(robots) {
  const container = $("robot-list");
  $("fleet-count-label").textContent = `${robots.length} UNITS`;
  if (!robots.length) {
    container.innerHTML = '<p class="empty-state">No robots registered.</p>';
    return;
  }
  container.replaceChildren();
  robots.forEach((robot) => {
    const row = document.createElement("div");
    row.className = "robot-row";
    const avatar = document.createElement("span");
    avatar.className = "robot-avatar";
    avatar.textContent = robot.id.slice(-2);
    const info = document.createElement("div");
    info.className = "robot-info";
    const name = document.createElement("strong");
    name.textContent = robot.id;
    const detail = document.createElement("small");
    detail.textContent = `(${robot.position.x}, ${robot.position.y}) · ${robot.current_task_id || "Standby"}`;
    info.append(name, detail);
    const battery = document.createElement("span");
    battery.className = "battery-mini";
    const fill = document.createElement("i");
    fill.style.width = `${robot.battery_percent}%`;
    fill.style.background = robot.battery_percent < 25 ? "var(--amber)" : "var(--green)";
    battery.append(fill);
    const status = document.createElement("span");
    status.className = `state-chip ${robot.status}`;
    status.textContent = robot.status.replaceAll("_", " ");
    row.append(avatar, info, battery, status);
    container.append(row);
  });
}

async function cancelTask(taskId) {
  if (state.busy) return;
  state.busy = true;
  try {
    const result = await request(`/api/tasks/${encodeURIComponent(taskId)}/cancel`, { method: "POST" });
    render(result.state);
    showToast(`Mission ${taskId} cancelled.`);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    state.busy = false;
  }
}

function renderTasks(tasks) {
  const container = $("task-list");
  $("task-count-label").textContent = `${tasks.length} MISSIONS`;
  const visible = tasks.slice().sort((a, b) => b.priority - a.priority || a.id.localeCompare(b.id));
  if (!visible.length) {
    container.innerHTML = '<p class="empty-state">No missions queued. Dispatch one above.</p>';
    return;
  }
  container.replaceChildren();
  visible.forEach((task) => {
    const row = document.createElement("div");
    row.className = "task-row";
    const marker = document.createElement("span");
    marker.className = `task-marker ${task.status}`;
    const info = document.createElement("div");
    info.className = "task-info";
    const name = document.createElement("strong");
    name.textContent = task.id;
    const detail = document.createElement("small");
    detail.textContent = `Target (${task.position.x}, ${task.position.y}) · P${task.priority}`;
    info.append(name, detail);
    const status = document.createElement("span");
    status.className = `state-chip ${task.status}`;
    status.textContent = task.status;
    row.append(marker, info, status);
    if (task.status === "pending" || task.status === "assigned") {
      const cancel = document.createElement("button");
      cancel.className = "task-cancel";
      cancel.type = "button";
      cancel.textContent = "Cancel";
      cancel.setAttribute("aria-label", `Cancel mission ${task.id}`);
      cancel.addEventListener("click", () => { void cancelTask(task.id); });
      row.append(cancel);
    }
    container.append(row);
  });
}

function renderEvents(events) {
  const container = $("event-list");
  if (!events.length) {
    container.innerHTML = '<li class="empty-state">No system events yet.</li>';
    return;
  }
  container.replaceChildren();
  events.slice().reverse().slice(0, 8).forEach((event, index) => {
    const item = document.createElement("li");
    const number = document.createElement("span");
    number.className = "event-index";
    number.textContent = String(index + 1).padStart(2, "0");
    const copy = document.createElement("span");
    copy.className = "event-copy";
    copy.textContent = event.message;
    const tick = document.createElement("span");
    tick.className = "event-tick";
    tick.textContent = `T${event.tick}`;
    item.append(number, copy, tick);
    container.append(item);
  });
}

function renderAnalytics(analytics) {
  const fleet = analytics.fleet;
  const missions = analytics.missions;
  $("utilization-value").textContent = `${fleet.utilization_percent}%`;
  $("utilization-bar").style.width = `${fleet.utilization_percent}%`;
  $("utilization-detail").textContent = `${fleet.active_robots} active · ${fleet.idle_robots} idle · ${fleet.robot_count} total`;
  $("completion-value").textContent = `${missions.completion_percent}%`;
  $("completion-bar").style.width = `${missions.completion_percent}%`;
  $("completion-detail").textContent = `${missions.completed} completed · ${missions.pending + missions.assigned} open · ${missions.total} total`;
  const battery = fleet.battery_bands;
  $("battery-health-value").textContent = `${battery.critical} / ${battery.low} / ${battery.normal}`;
  $("battery-health-detail").textContent = "Critical / low / normal units";
  const priority = missions.priority_bands;
  $("priority-value").textContent = `${priority.critical} / ${priority.high}`;
  $("priority-detail").textContent = `${priority.normal} normal · ${priority.low} low priority missions`;
}

async function refreshAnalytics() {
  if (state.analyticsBusy) return;
  state.analyticsBusy = true;
  try {
    renderAnalytics(await request("/api/analytics"));
  } catch (error) {
    $("utilization-detail").textContent = "Analytics temporarily unavailable";
  } finally {
    state.analyticsBusy = false;
  }
}

function render(snapshot) {
  state.snapshot = snapshot;
  $("tick-value").textContent = String(snapshot.tick).padStart(4, "0");
  $("robot-count").textContent = snapshot.metrics.robot_count;
  $("active-count").textContent = snapshot.metrics.active_robots;
  $("pending-count").textContent = snapshot.metrics.pending_tasks;
  $("battery-value").textContent = `${snapshot.metrics.average_battery}%`;
  $("battery-bar").style.width = `${snapshot.metrics.average_battery}%`;
  renderMap(snapshot);
  renderRobots(snapshot.robots);
  renderTasks(snapshot.tasks);
  renderEvents(snapshot.recent_events);
  void refreshAnalytics();
  setConnection(true);
}

async function refresh() {
  try {
    render(await request("/api/state"));
  } catch (error) {
    setConnection(false);
    showToast(error.message, true);
  }
}

function stopSimulation() {
  state.playing = false;
  clearInterval(state.timer);
  state.timer = null;
  $("run-button").innerHTML = '<span aria-hidden="true">▶</span> Run simulation';
}

async function stepSimulation(steps = 1) {
  if (state.busy) return;
  state.busy = true;
  ["step-button", "step-ten-button", "reset-button", "run-button"].forEach((id) => { $(id).disabled = true; });
  try {
    render(await request("/api/step", { method: "POST", body: JSON.stringify({ steps }) }));
  } catch (error) {
    showToast(error.message, true);
    if (state.playing) stopSimulation();
  } finally {
    state.busy = false;
    ["step-button", "step-ten-button", "reset-button", "run-button"].forEach((id) => { $(id).disabled = false; });
  }
}

function startSimulation() {
  if (state.playing) {
    stopSimulation();
    return;
  }
  state.playing = true;
  $("run-button").innerHTML = '<span aria-hidden="true">Ⅱ</span> Pause simulation';
  state.timer = setInterval(() => { void stepSimulation(1); }, 700);
  void stepSimulation(1);
}

$("run-button").addEventListener("click", startSimulation);
$("step-button").addEventListener("click", () => { void stepSimulation(1); });
$("step-ten-button").addEventListener("click", () => { void stepSimulation(10); });
$("reset-button").addEventListener("click", async () => {
  stopSimulation();
  try {
    render(await request("/api/reset", { method: "POST" }));
    showToast("Demonstration scenario restored.");
  } catch (error) { showToast(error.message, true); }
});

$("task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const formNode = event.currentTarget;
  const form = new FormData(formNode);
  const payload = {
    id: String(form.get("id")).trim(), x: Number(form.get("x")), y: Number(form.get("y")),
    priority: Number(form.get("priority")), payload: Number(form.get("payload")),
  };
  try {
    const result = await request("/api/tasks", { method: "POST", body: JSON.stringify(payload) });
    render(result.state);
    formNode.reset();
    $("task-priority").value = "5";
    $("task-payload").value = "1";
    showToast(`Mission ${payload.id} added to the queue.`);
  } catch (error) { showToast(error.message, true); }
});

window.addEventListener("beforeunload", stopSimulation);
void refresh();
setInterval(() => { if (!state.busy) void refresh(); }, 2500);
