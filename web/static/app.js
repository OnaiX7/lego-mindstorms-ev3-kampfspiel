"use strict";

/* EV3 Arena – Oberfläche. Das Spiel selbst läuft im Server (Python); diese Seite zeigt den
   Stand an, nimmt Klicks entgegen und spielt Effekte zu den Ereignissen ab. */

const ART = dex => `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/${dex}.png`;
const SEAT_NAME = ["Spieler oben", "Spieler unten"];
const SEAT_SHORT = ["oben", "unten"];
const MOVE_ICON = { ram: "💥", whirl: "🌀", siren: "🔊", laser: "⚡", repair: "💚" };
// Maße des Felds in Container-Einheiten; müssen zu .floor in style.css passen (Verhältnis 35:30, Band 5)
const T = 2.716, CW = 21.605, CH = 18.518;
const TOUCH_ONLY = window.matchMedia("(hover: none)").matches;

const app = {
  info: null,
  chars: {},
  picks: [null, null],
  controls: ["human", "human"],
  mode: "virtual",
  seat: 0,
  lastSetup: null,
  gen: 0,                 // zählt Kämpfe, damit alte Abfrageschleifen enden
  match: { id: 0, version: 0, since: 0, state: null, fresh: true },
  battle: null,           // Referenzen auf die Elemente des laufenden Kampfes
  hover: null,
  armed: null,
  queue: [],
  playing: false,
  device: localStorage.getItem("device") || "both",
  robots: null,
  watching: false,
};

const $ = id => document.getElementById(id);
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "html") el.innerHTML = value;
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child != null && child !== false) el.append(child.nodeType ? child : document.createTextNode(child));
  }
  return el;
}

async function api(path, options) {
  const response = await fetch(path, options);
  let data = null;
  try { data = await response.json(); } catch (e) { /* keine JSON-Antwort */ }
  if (!response.ok) throw new Error((data && data.error) || `Fehler ${response.status}`);
  return data;
}
const post = (path, body) => api(path, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}),
});

const fieldName = ([col, row]) => "ABCDEFGH"[col] + (row + 1);
const sameField = (a, b) => a[0] === b[0] && a[1] === b[1];
const hpClass = ratio => (ratio < .25 ? "low" : ratio < .55 ? "mid" : "");
const xMark = slot => h("span", {
  html: `<svg class="x" viewBox="0 0 22 22" aria-hidden="true"><path d="M3 3 19 19M19 3 3 19" stroke="var(--p${slot})" stroke-width="4.5"/></svg>`,
}).firstChild;

/* ---------- Bausteine: Bild, Feld, Figur ---------- */

function artFor(char) {
  const img = h("img", { src: ART(char.dex), alt: "", decoding: "async" });
  img.addEventListener("error", () => img.replaceWith(h("span", { class: "initial" }, char.name[0])));
  return img;
}

function createFloor({ interactive, mini }) {
  const { columns, rows, starts } = app.info.board;
  const floor = h("div", { class: "floor" + (mini ? " mini" : "") });
  floor.style.setProperty("--cols", columns);
  floor.style.setProperty("--rows", rows);
  const grid = h("div", { class: "grid" });
  const cells = [];
  for (let row = 0; row < rows; row++) {
    cells.push([]);
    for (let col = 0; col < columns; col++) {
      const cell = h(interactive ? "button" : "div", { class: "cell", type: interactive ? "button" : null },
        h("span", { class: "coord" }, fieldName([col, row])),
        h("span", { class: "zone" }),
        h("span", { class: "badge", hidden: true }));
      cell.dataset.col = col;
      cell.dataset.row = row;
      starts.forEach((start, slot) => {
        if (start[0] === col && start[1] === row) cell.classList.add("start", `start-${slot}`);
      });
      cells[row].push(cell);
      grid.append(cell);
    }
  }
  const fx = h("div", { class: "fx" });
  floor.append(grid, h("div", { class: "midline" }), fx);
  return { el: floor, grid, cells, fx, tokens: [] };
}

function createToken(floor, slot, char, name) {
  const mini = h("div", { class: "mini-hp" }, h("i"));
  const mover = h("div", { class: "mover" },
    h("div", { class: "disc" }, artFor(char)),
    h("div", { class: "facing" }),
    mini);
  const floaters = h("div", { class: "floaters" });
  const el = h("div", { class: `token p${slot}`, role: "img", "aria-label": name }, mover, floaters);
  el.style.setProperty("--tone", char.tone);
  floor.el.append(el);
  const token = { el, mover, floaters, hp: mini.firstChild };
  floor.tokens[slot] = token;
  return token;
}

function placeToken(token, position, heading) {
  token.el.style.setProperty("--col", position[0]);
  token.el.style.setProperty("--row", position[1]);
  token.el.style.setProperty("--heading", heading);
}

/* ---------- Auswahl ---------- */

function initSetup() {
  const picker = $("picker");
  picker.replaceChildren(...app.info.characters.map(char => {
    const card = h("button", { type: "button", class: "mon", "data-id": char.id, onclick: () => pick(char.id) },
      h("span", { class: "art" }, artFor(char)),
      h("span", { class: "info" },
        h("span", { class: "name" }, char.name),
        h("span", { class: "types" }, char.types.join(" · ")),
        h("span", { class: "stats" },
          h("span", {}, h("b", {}, char.hp), " HP"),
          h("span", {}, "Tempo ", h("b", {}, char.speed)),
          h("span", {}, h("b", {}, char.movePoints), " Felder"))));
    card.style.setProperty("--tone", char.tone);
    return card;
  }));
  document.querySelectorAll('input[name="mode"]').forEach(input => input.addEventListener("change", () => {
    app.mode = input.value;
    updateSetup();
  }));
  $("start").addEventListener("click", startMatch);
  $("check-robots").addEventListener("click", checkRobots);
  $("join-notice").addEventListener("click", event => {
    if (event.target.matches("button")) joinRunning();
  });
  updateSetup();
}

function pick(id) {
  const other = 1 - app.seat;
  if (app.picks[other] === id) return;
  app.picks[app.seat] = app.picks[app.seat] === id ? null : id;
  if (app.picks[app.seat] && app.picks[other] == null) app.seat = other;
  updateSetup();
}

function updateSetup() {
  const picks = app.picks;
  // Tabs: für wen wird gerade gewählt?
  $("seat-tabs").replaceChildren(...[0, 1].map(slot => h("button", {
    type: "button", class: `seat-tab p${slot}`, "aria-pressed": app.seat === slot,
    onclick: () => { app.seat = slot; updateSetup(); },
  }, xMark(slot), SEAT_NAME[slot], h("span", { class: "picked" }, picks[slot] ? app.chars[picks[slot]].name : "wählen"))));
  $("picker-hint").textContent = `Du wählst gerade für den Spieler ${SEAT_SHORT[app.seat]}.`;

  document.querySelectorAll(".mon").forEach(card => {
    const id = card.dataset.id;
    const owner = picks.indexOf(id);
    card.classList.toggle("picked-0", owner === 0);
    card.classList.toggle("picked-1", owner === 1);
    card.disabled = owner === 1 - app.seat;
    card.querySelector(".seat-badge")?.remove();
    if (owner >= 0) card.append(h("span", { class: "seat-badge" }, SEAT_SHORT[owner]));
    card.setAttribute("aria-pressed", owner >= 0);
  });

  // Aufstellung auf dem Feld
  const floor = createFloor({ interactive: false, mini: true });
  picks.forEach((id, slot) => {
    if (!id) return;
    const token = createToken(floor, slot, app.chars[id], app.chars[id].name);
    placeToken(token, app.info.board.starts[slot], slot === 0 ? 2 : 0);
    token.hp.style.width = "100%";
  });
  $("lineup-floor").replaceChildren(floor.el);

  $("seat-rows").replaceChildren(...[0, 1].map(slot => h("div", { class: `seat-row p${slot}` },
    h("span", { class: "who" }, SEAT_NAME[slot]),
    h("span", { class: "segmented", role: "group", "aria-label": `Steuerung ${SEAT_NAME[slot]}` },
      ...[["human", "Mensch"], ["computer", "Computer"]].map(([value, label]) =>
        h("label", {},
          h("input", {
            type: "radio", name: `control-${slot}`, value, checked: app.controls[slot] === value,
            onchange: () => { app.controls[slot] = value; },
          }),
          h("span", {}, label)))),
    picks[slot]
      ? h("span", { class: "what" }, app.chars[picks[slot]].name)
      : h("span", { class: "what empty" }, "noch kein Pokémon"))));

  $("robot-check").classList.toggle("hidden", app.mode !== "live");
  renderRobotLamps();
  $("start").disabled = !(picks[0] && picks[1]);
  renderLinkState();
}

function renderRobotLamps() {
  const box = $("robot-lamps");
  if (!app.robots) {
    box.replaceChildren(h("small", {}, "Beide EV3 müssen laufen und mit dem Broker verbunden sein."));
    return;
  }
  box.replaceChildren(...app.robots.map(robot => h("div", {},
    h("span", { class: `lamp ${robot.online ? "on" : "off"}` }, `Roboter ${robot.name}: ${robot.online ? "bereit" : "antwortet nicht"}`),
    robot.online ? null : h("small", {}, robot.error))));
}

async function checkRobots() {
  const button = $("check-robots");
  button.disabled = true;
  button.textContent = "Prüfe …";
  try {
    app.robots = (await api("/api/robots")).robots;
  } catch (error) {
    app.robots = null;
    showSetupError(error.message);
  }
  button.disabled = false;
  button.textContent = "Roboter prüfen";
  renderRobotLamps();
  renderLinkState();
}

function showSetupError(message) {
  const box = $("setup-error");
  box.textContent = message || "";
  box.classList.toggle("hidden", !message);
}

async function startMatch() {
  showSetupError("");
  const body = {
    mode: app.mode,
    players: app.picks.map((character, slot) => ({ character, control: app.controls[slot] })),
  };
  $("start").disabled = true;
  try {
    const result = await post("/api/match", body);
    app.lastSetup = body;
    enterBattle(result.matchId);
  } catch (error) {
    showSetupError(error.message);
  }
  $("start").disabled = !(app.picks[0] && app.picks[1]);
}

/* Läuft schon ein Kampf (z. B. auf einem anderen Gerät gestartet), kann man ihm beitreten. */
async function watchForRunningMatch() {
  if (app.watching) return;
  app.watching = true;
  while (app.screen === "setup") {
    try {
      const state = await api("/api/state?matchId=-1&version=-1&since=0");
      const box = $("join-notice");
      if (state.phase === "playing") {
        box.replaceChildren(
          `Ein Kampf läuft: ${state.players[0].name} gegen ${state.players[1].name}. `,
          h("button", { type: "button", class: "btn quiet" }, "Zuschauen oder mitspielen"));
        box.dataset.matchId = state.matchId;
        box.classList.remove("hidden");
      } else {
        box.classList.add("hidden");
      }
    } catch (error) { /* Server kurz nicht erreichbar */ }
    await sleep(2500);
  }
  app.watching = false;
}

function joinRunning() {
  enterBattle(Number($("join-notice").dataset.matchId));
}

/* ---------- Kampf aufbauen ---------- */

function showScreen(name) {
  app.screen = name;
  $("screen-setup").classList.toggle("hidden", name !== "setup");
  $("screen-battle").classList.toggle("hidden", name !== "battle");
  renderLinkState();
}

function enterBattle(matchId) {
  app.gen += 1;
  app.match = { id: matchId, version: 0, since: 0, state: null, fresh: true };
  app.hover = null;
  app.armed = null;
  app.queue = [];
  app.battle = null;
  $("overlay").classList.add("hidden");
  delete $("overlay").dataset.shown;
  $("log").replaceChildren();
  delete $("log").dataset.newest;
  showScreen("battle");
  pollLoop(app.gen);
}

function backToSetup() {
  app.gen += 1;
  app.battle = null;
  app.match.state = null;
  showScreen("setup");
  watchForRunningMatch();
}

function buildBattle(state) {
  const floor = createFloor({ interactive: true, mini: false });
  const plates = [0, 1].map(slot => buildPlate(slot, state.players[slot]));
  state.players.forEach(player => createToken(floor, player.slot, app.chars[player.character], player.name));
  $("battle-floor").replaceChildren(floor.el);
  [0, 1].forEach(slot => $(`plate-${slot}`).replaceChildren(...plates[slot].parts));
  floor.grid.addEventListener("click", onCellClick);
  floor.grid.addEventListener("mouseover", onCellHover);
  floor.grid.addEventListener("focusin", onCellHover);
  floor.grid.addEventListener("mouseleave", () => setReachInfo(null));
  app.battle = { floor, plates, state };
  $("device").value = app.device;
}

function buildPlate(slot, player) {
  const char = app.chars[player.character];
  const face = h("span", { class: "face" }, artFor(char));
  face.style.setProperty("--tone", char.tone);
  const hpNum = h("span", { class: "hp-num" });
  const fill = h("div", { class: "hp-fill" });
  const who = `${SEAT_NAME[slot]}, ${player.control === "computer" ? "Computer" : "Mensch"}${player.hasRobot ? ", mit Roboter" : ""}`;
  const parts = [
    h("span", { class: "turn-flag" }),
    face,
    h("div", { class: "nm" }, player.name, h("span", { class: "seat" }, who)),
    hpNum,
    h("div", { class: "hp-track", role: "progressbar", "aria-label": `Lebenspunkte ${player.name}` }, fill),
  ];
  return { parts, hpNum, fill };
}

/* ---------- Server abfragen ---------- */

async function pollLoop(gen) {
  let failures = 0;
  while (gen === app.gen) {
    try {
      const query = new URLSearchParams({
        matchId: app.match.id, version: app.match.version, since: app.match.since,
      });
      const state = await api(`/api/state?${query}`);
      if (gen !== app.gen) return;
      failures = 0;
      setServerOnline(true);
      if (state.phase === "idle") { backToSetup(); return; }
      if (state.matchId !== app.match.id) { enterBattle(state.matchId); return; }  // anderes Gerät hat neu gestartet
      applyState(state);
      if (state.phase !== "playing") return;
    } catch (error) {
      failures += 1;
      setServerOnline(false);
      await sleep(Math.min(4000, 700 * failures));
    }
  }
}

let serverOnline = true;
function setServerOnline(online) {
  serverOnline = online;
  renderLinkState();
}

function applyState(state) {
  const match = app.match;
  match.version = state.version;
  match.since = state.lastEvent;
  match.state = state;
  if (!app.battle) buildBattle(state);
  app.battle.state = state;
  if (match.fresh) {
    match.fresh = false;          // wer später dazukommt, sieht den Stand, aber keine alten Effekte
  } else {
    app.queue.push(...state.events);
    runQueue();
  }
  renderAll();
}

/* ---------- Anzeige des Kampfes ---------- */

function renderAll() {
  const state = app.match.state;
  if (!state || !app.battle) return;
  renderPlates(state);
  renderTokens(state);
  renderBoard();
  renderBanner(state);
  renderTimeline();
  renderPrompt(state);
  renderLog(state);
  renderLinkState();
  maybeShowOverlay();
}

function renderPlates(state) {
  state.players.forEach(player => {
    const plate = app.battle.plates[player.slot];
    const ratio = player.hp / player.maxHp;
    plate.hpNum.replaceChildren(String(player.hp), h("small", {}, ` / ${player.maxHp}`));
    plate.fill.style.width = `${ratio * 100}%`;
    plate.fill.className = `hp-fill ${hpClass(ratio)}`;
    const el = $(`plate-${player.slot}`);
    el.classList.toggle("active", state.active === player.slot && state.phase === "playing");
    el.classList.toggle("defeated", player.hp <= 0);
  });
}

function renderTokens(state) {
  state.players.forEach(player => {
    const token = app.battle.floor.tokens[player.slot];
    placeToken(token, player.position, player.heading);
    const ratio = player.hp / player.maxHp;
    token.hp.style.width = `${ratio * 100}%`;
    token.hp.className = hpClass(ratio);
    token.el.classList.toggle("active", state.active === player.slot);
    token.el.classList.toggle("moving", player.moving);
    token.el.classList.toggle("defeated", player.hp <= 0);
  });
}

function canAct(slot) {
  return app.device === "both" || app.device === String(slot);
}

function activePrompt() {
  const prompt = app.match.state && app.match.state.prompt;
  return prompt && canAct(prompt.slot) ? prompt : null;
}

function renderBoard() {
  const { floor } = app.battle;
  const state = app.match.state;
  const prompt = activePrompt();
  const reach = new Map();
  if (prompt && prompt.kind === "destination") {
    prompt.fields.forEach(entry => reach.set(entry.field.join(","), entry.moves.length));
  }
  const zone = new Set((app.hover && app.hover.fields || []).map(field => field.join(",")));
  const enemyKeys = new Set(state.players.map(player => player.position.join(",")));
  floor.cells.forEach((rowCells, row) => rowCells.forEach((cell, col) => {
    const key = `${col},${row}`;
    const reachable = reach.has(key);
    const armed = app.armed && app.armed.kind === "field" && app.armed.key === key;
    cell.disabled = !reachable;
    cell.classList.toggle("reach", reachable);
    cell.classList.toggle("armed", Boolean(armed));
    cell.classList.toggle("seat-1", reachable && prompt.slot === 1);
    cell.classList.toggle("in-zone", zone.has(key));
    cell.classList.toggle("has-enemy", zone.has(key) && enemyKeys.has(key));
    const badge = cell.querySelector(".badge");
    const count = reach.get(key) || 0;
    badge.hidden = !(reachable && count > 0);
    badge.textContent = count;
    cell.setAttribute("aria-label", reachable
      ? `Feld ${fieldName([col, row])}: hierhin laufen${count ? `, ${count} Fähigkeiten einsetzbar` : ", kein Gegner in Reichweite"}`
      : `Feld ${fieldName([col, row])}`);
  }));
}

function renderBanner(state) {
  $("banner").textContent = state.banner;
}

function renderLog(state) {
  const list = $("log");
  const newest = state.log.length ? state.log[state.log.length - 1].id : 0;
  if (list.dataset.newest === String(newest)) return;
  list.dataset.newest = newest;
  list.replaceChildren(...state.log.slice().reverse().map(entry => h("li", { class: entry.tone }, entry.text)));
}

function renderLinkState() {
  const box = $("link-state");
  const items = [];
  if (!serverOnline) {
    items.push(h("span", { class: "lamp off" }, "Server nicht erreichbar"));
  } else if (app.screen === "battle" && app.match.state) {
    const live = app.match.state.mode === "live";
    items.push(h("span", { class: "lamp on" }, live ? "Roboter verbunden" : "Bildschirm-Modus"));
  } else if (app.mode === "live" && app.robots) {
    app.robots.forEach(robot => items.push(h("span", { class: `lamp ${robot.online ? "on" : "off"}` }, `Roboter ${robot.name}`)));
  }
  box.replaceChildren(...items);
}

/* ---------- Zeitleiste ---------- */

function renderTimeline() {
  const state = app.match.state;
  const box = $("timeline");
  const players = state.players;
  const base = Math.min(...players.map(player => player.time));
  const ghost = app.hover && app.hover.cost != null ? app.hover : null;
  const offsets = players.map(player => player.time - base);
  const ghostOffset = ghost ? players[ghost.slot].time - base + ghost.cost : 0;
  const span = Math.max(160, ...offsets, ghostOffset) + 24;
  const pos = offset => `${(offset / span) * 100}%`;

  const order = (a, b) => (a.time - b.time) || (b.speed - a.speed) || (a.slot - b.slot);
  const next = players.slice().sort(order)[0];
  let after = null;
  if (ghost) {
    const preview = players.map(player => ({ ...player, time: player.slot === ghost.slot ? player.time + ghost.cost : player.time }));
    after = preview.sort(order)[0];
  }
  const title = h("div", { class: "title" },
    h("span", {}, "Zeitleiste"),
    after ? h("span", {}, "Danach ist ", h("b", {}, after.name), " dran")
          : h("span", {}, state.phase === "finished" ? "Kampf vorbei" : ["Als Nächstes: ", h("b", {}, next.name)]));
  const track = h("div", { class: "tl-track" });
  players.forEach(player => {
    const char = app.chars[player.character];
    const marker = h("div", { class: `tl-marker p${player.slot}${player === next && state.phase === "playing" ? " next" : ""}`, title: `${player.name}: Zeit ${player.time}` }, artFor(char));
    marker.style.setProperty("--tone", char.tone);
    const close = players.length === 2 && Math.abs(offsets[0] - offsets[1]) < span * .09 && player.slot === 1;
    marker.style.left = `calc(${pos(offsets[player.slot])} + ${close ? 22 : 0}px)`;
    track.append(marker);
  });
  if (ghost) {
    const player = players[ghost.slot];
    const char = app.chars[player.character];
    const marker = h("div", { class: `tl-marker ghost p${player.slot}` }, artFor(char));
    marker.style.left = pos(ghostOffset);
    track.append(marker, h("span", { class: "tl-cost", style: `left:${pos(ghostOffset)}` }, `+${ghost.cost}`));
  }
  box.replaceChildren(title, track);
}

/* ---------- Handlungsspalte ---------- */

function renderPrompt(state) {
  const box = $("prompt");
  box.classList.remove("hidden");
  const prompt = state.prompt;
  if (state.phase === "finished") {
    box.replaceChildren(h("p", { class: "waiting" }, "Der Kampf ist entschieden."));
    return;
  }
  if (state.phase === "error") {
    box.replaceChildren(h("p", { class: "notice error" }, state.error));
    return;
  }
  if (!prompt) {
    box.replaceChildren(h("p", { class: "waiting" }, waitingText(state)));
    return;
  }
  if (!canAct(prompt.slot)) {
    const name = state.players[prompt.slot].name;
    box.replaceChildren(h("p", { class: "waiting" }, `${name} wählt am anderen Gerät …`));
    return;
  }
  box.style.setProperty("--pc", `var(--p${prompt.slot})`);
  const parts = prompt.kind === "destination" ? destinationPanel(state, prompt) : movePanel(state, prompt);
  box.replaceChildren(...parts.filter(Boolean));
}

function waitingText(state) {
  const moving = state.players.find(player => player.moving);
  if (moving) return state.mode === "live" ? `Roboter ${SEAT_SHORT[moving.slot]} fährt …` : `${moving.name} läuft …`;
  const active = state.players[state.active];
  if (active && active.control === "computer") return `${active.name} überlegt …`;
  return "Gleich geht es weiter …";
}

function stepBar(current) {
  return h("div", { class: "steps" },
    h("span", { class: "step" + (current === 0 ? " on" : "") }, "Laufen"),
    h("span", { class: "step" + (current === 1 ? " on" : "") }, "Fähigkeit"));
}

function destinationPanel(state, prompt) {
  const name = state.players[prompt.slot].name;
  return [
    stepBar(0),
    h("h2", {}, `${name}, wohin soll es gehen?`),
    h("p", { class: "hint" },
      `Bis zu ${prompt.movePoints} ${prompt.movePoints === 1 ? "Feld" : "Felder"} laufen, oder auf dem eigenen Feld bleiben. ` +
      "Die Zahl auf einem Feld zeigt, wie viele Fähigkeiten du von dort einsetzen kannst."),
    h("p", { class: "reach-info", id: "reach-info" }, TOUCH_ONLY ? "Tippe ein Feld an, um es anzusehen, und noch einmal, um dorthin zu laufen." : "Fahre über ein Feld, um zu sehen, was von dort geht."),
  ];
}

function setReachInfo(key) {
  const info = $("reach-info");
  const prompt = activePrompt();
  if (!info || !prompt || prompt.kind !== "destination") return;
  const entry = key && prompt.fields.find(item => item.field.join(",") === key);
  if (!entry) return;
  const where = fieldName(entry.field);
  const own = sameField(entry.field, prompt.own);
  const moves = entry.moves.map(id => app.info.moves[id].name);
  info.textContent = `${own ? `Auf ${where} bleiben` : `Nach ${where}`}: ` +
    (moves.length ? `von dort einsetzbar: ${moves.join(", ")}.` : "von dort ist kein Gegner in Reichweite.");
}

function patternCells(move) {
  const cells = [];
  for (let dy = -2; dy <= 2; dy++) {
    for (let dx = -2; dx <= 2; dx++) {
      const dist = Math.abs(dx) + Math.abs(dy);
      let hit = false;
      if (move.pattern === "melee") hit = dist === 1;
      else if (move.pattern === "line") hit = (dx === 0 || dy === 0) && dist > 0 && dist <= move.reach;
      else if (move.pattern === "area") hit = Math.max(Math.abs(dx), Math.abs(dy)) <= move.reach && dist > 0;
      cells.push(h("i", { class: dx === 0 && dy === 0 ? "me" : hit ? "hit" : "" }));
    }
  }
  return cells;
}

function describePattern(move) {
  if (move.pattern === "melee") return "Nahkampf: die 4 Nachbarfelder";
  if (move.pattern === "line") return `Gerade Linie bis ${move.reach} Felder weit`;
  if (move.pattern === "area") return `Umkreis ${move.reach}, auch diagonal`;
  return "Heilt dich selbst";
}

function movePanel(state, prompt) {
  const player = state.players[prompt.slot];
  const buttons = prompt.moves.map(entry => {
    const move = app.info.moves[entry.id];
    const armed = app.armed && app.armed.kind === "move" && app.armed.index === entry.index;
    const button = h("button", {
      type: "button", class: "move" + (armed ? " armed" : ""),
      onclick: () => onMoveClick(prompt, entry, button),
      onmouseenter: () => setHover({ fields: entry.fields, cost: entry.cost, slot: prompt.slot }),
      onmouseleave: () => setHover(null),
      onfocus: () => setHover({ fields: entry.fields, cost: entry.cost, slot: prompt.slot }),
      onblur: () => setHover(null),
    },
      h("span", { class: "mini", style: `--pc: var(--p${prompt.slot})` }, patternCells(move)),
      h("span", { class: "mn" }, `${MOVE_ICON[move.id] || ""} ${move.name}`,
        move.knockback ? h("span", { class: "tag" }, "Rückstoß") : null,
        move.heal ? h("span", { class: "tag heal" }, "heilt") : null),
      h("span", { class: "desc" }, describePattern(move)),
      h("span", { class: "pw" }, h("b", {}, move.power), move.heal ? "Heilung" : "Schaden", h("br"), `Zeit +${entry.cost}`));
    return button;
  });
  const waitArmed = app.armed && app.armed.kind === "move" && app.armed.index === prompt.wait.index;
  const waitButton = h("button", {
    type: "button", class: "move wait" + (waitArmed ? " armed" : ""),
    onclick: () => onMoveClick(prompt, prompt.wait, waitButton),
    onmouseenter: () => setHover({ fields: [], cost: prompt.wait.cost, slot: prompt.slot }),
    onmouseleave: () => setHover(null),
    onfocus: () => setHover({ fields: [], cost: prompt.wait.cost, slot: prompt.slot }),
    onblur: () => setHover(null),
  },
    h("span", { class: "mini" }, "⏳"),
    h("span", { class: "mn" }, "Warten"),
    h("span", { class: "desc" }, "Zug beenden, ohne anzugreifen"),
    h("span", { class: "pw" }, `Zeit +${prompt.wait.cost}`));
  return [
    stepBar(1),
    h("h2", {}, `${player.name}, was tust du?`),
    prompt.moves.length ? null : h("p", { class: "hint" }, "Von diesem Feld aus ist kein Gegner in Reichweite."),
    h("div", { class: "moves" }, buttons, waitButton),
  ];
}

function setHover(hover) {
  app.hover = hover;
  renderBoard();
  renderTimeline();
}

/* ---------- Klicks ---------- */

function cellKey(event) {
  const cell = event.target.closest(".cell");
  return cell ? `${cell.dataset.col},${cell.dataset.row}` : null;
}

function onCellHover(event) {
  const key = cellKey(event);
  if (key) setReachInfo(key);
}

async function onCellClick(event) {
  const prompt = activePrompt();
  const key = cellKey(event);
  if (!prompt || prompt.kind !== "destination" || !key) return;
  if (TOUCH_ONLY && !(app.armed && app.armed.kind === "field" && app.armed.key === key)) {
    app.armed = { kind: "field", key };
    setReachInfo(key);
    renderBoard();
    return;
  }
  app.armed = null;
  await send("/api/destination", { slot: prompt.slot, field: key.split(",").map(Number) });
}

async function onMoveClick(prompt, entry, button) {
  if (TOUCH_ONLY && !(app.armed && app.armed.kind === "move" && app.armed.index === entry.index)) {
    app.armed = { kind: "move", index: entry.index };
    setHover({ fields: entry.fields || [], cost: entry.cost, slot: prompt.slot });
    renderPrompt(app.match.state);
    return;
  }
  app.armed = null;
  button.disabled = true;
  await send("/api/move", { slot: prompt.slot, index: entry.index });
}

async function send(path, body) {
  try {
    await post(path, body);
    app.hover = null;
  } catch (error) {
    if (!error.message.startsWith("Gerade wird")) {  // sonst nur ein Doppelklick
      $("prompt").append(h("p", { class: "notice error", role: "alert" }, error.message));
    }
  }
}

/* ---------- Effekte zu Ereignissen ---------- */

async function runQueue() {
  if (app.playing) return;
  app.playing = true;
  while (app.queue.length) {
    const wait = playEvent(app.queue.shift());
    if (wait) await sleep(wait);
  }
  app.playing = false;
  maybeShowOverlay();
}

const centerX = col => T + col * (CW + T) + CW / 2;
const centerY = row => T + row * (CH + T) + CH / 2;

function playEvent(event) {
  if (!app.battle) return 0;
  const { floor } = app.battle;
  const players = app.match.state.players;
  const token = floor.tokens[event.slot];
  switch (event.type) {
    case "attack": {
      const move = app.info.moves[event.move];
      const from = players[event.slot].position;
      const to = players[event.target].position;
      flashZone(event.fields);
      if (move.pattern === "line") beam(floor, from, to);
      else if (move.pattern === "area") rings(floor, from, move.reach);
      if (move.id === "whirl") animate(token.mover, "spin", 900);
      else if (move.heal) animate(token.mover, "glow", 1000);
      else lunge(token, from, to);
      return 900;
    }
    case "hit": {
      const target = floor.tokens[event.slot];
      animate(target.mover, "shake", 600);
      animate(target.mover, "struck", 500);
      floater(target, `−${event.amount}`, "hit");
      if (event.wall) floater(target, `Wand −${event.wall}`, "wall");
      return 650;
    }
    case "heal":
      floater(token, `+${event.amount}`, "heal");
      return 500;
    default:
      return 0;
  }
}

function animate(el, name, duration) {
  el.classList.remove(name);
  void el.offsetWidth;
  el.classList.add(name);
  setTimeout(() => el.classList.remove(name), duration);
}

function lunge(token, from, to) {
  const dx = Math.sign(to[0] - from[0]);
  const dy = Math.sign(to[1] - from[1]);
  token.mover.style.setProperty("--dx", dx);
  token.mover.style.setProperty("--dy", dy);
  animate(token.mover, "lunge", 700);
}

function flashZone(fields) {
  const { floor } = app.battle;
  fields.forEach(([col, row]) => {
    const cell = floor.cells[row][col];
    cell.classList.remove("flash");
    void cell.offsetWidth;
    cell.classList.add("flash");
    setTimeout(() => cell.classList.remove("flash"), 950);
  });
}

function beam(floor, from, to) {
  const x1 = centerX(from[0]), y1 = centerY(from[1]);
  const x2 = centerX(to[0]), y2 = centerY(to[1]);
  const length = Math.hypot(x2 - x1, y2 - y1);
  const el = h("div", { class: "beam" });
  el.style.cssText = `left:${x1}cqw;top:${y1}cqw;width:${length}cqw;--angle:${Math.atan2(y2 - y1, x2 - x1)}rad`;
  floor.fx.append(el);
  setTimeout(() => el.remove(), 900);
}

function rings(floor, from, reach) {
  [0, 160].forEach(delay => {
    const el = h("div", { class: "ring" });
    el.style.cssText = `left:${centerX(from[0])}cqw;top:${centerY(from[1])}cqw;--grow:${3.2 * reach + 2};animation-delay:${delay}ms`;
    floor.fx.append(el);
    setTimeout(() => el.remove(), 1100 + delay);
  });
}

function floater(token, text, kind) {
  const el = h("span", { class: `floater ${kind}` }, text);
  token.floaters.append(el);
  setTimeout(() => el.remove(), 1300);
}

/* ---------- Ende des Kampfes ---------- */

function maybeShowOverlay() {
  const state = app.match.state;
  const overlay = $("overlay");
  if (!state || app.playing || app.queue.length || overlay.dataset.shown === state.phase) return;
  if (state.phase === "finished" || state.phase === "error") overlay.dataset.shown = state.phase;
  if (state.phase === "finished") {
    const winner = state.players[state.winner];
    const loser = state.players[1 - state.winner];
    const char = app.chars[winner.character];
    const big = h("div", { class: "big" }, artFor(char));
    big.style.setProperty("--tone", char.tone);
    overlay.replaceChildren(h("div", { class: "result", style: `--pc: var(--p${winner.slot})` },
      big,
      h("h2", { id: "overlay-title" }, `${winner.name} gewinnt`),
      h("p", {}, `${loser.name} wurde besiegt. ${winner.name} hat noch ${winner.hp} von ${winner.maxHp} HP.`),
      h("div", { class: "actions" },
        h("button", { type: "button", class: "btn primary", onclick: rematch }, "Revanche"),
        h("button", { type: "button", class: "btn", onclick: leaveToSetup }, "Neue Auswahl"))));
    setTimeout(() => {
      overlay.classList.remove("hidden");
      overlay.querySelector(".btn.primary")?.focus({ preventScroll: true });
    }, 900);
  } else if (state.phase === "error") {
    overlay.replaceChildren(h("div", { class: "result fail" },
      h("h2", { id: "overlay-title" }, "Der Kampf wurde abgebrochen"),
      h("p", {}, state.error),
      h("div", { class: "actions" },
        h("button", { type: "button", class: "btn primary", onclick: leaveToSetup }, "Zurück zur Auswahl"))));
    overlay.classList.remove("hidden");
  }
}

async function rematch() {
  if (!app.lastSetup) { leaveToSetup(); return; }
  try {
    const result = await post("/api/match", app.lastSetup);
    enterBattle(result.matchId);
  } catch (error) {
    leaveToSetup();
    showSetupError(error.message);
  }
}

async function leaveToSetup() {
  try { await post("/api/match/stop"); } catch (error) { /* egal: Server weg */ }
  $("overlay").classList.add("hidden");
  delete $("overlay").dataset.shown;
  backToSetup();
}

/* ---------- Start ---------- */

async function init() {
  $("device").addEventListener("change", event => {
    app.device = event.target.value;
    localStorage.setItem("device", app.device);
    app.armed = null;
    if (app.battle) renderAll();
  });
  $("leave").addEventListener("click", () => {
    const running = app.match.state && app.match.state.phase === "playing";
    if (!running || window.confirm("Den laufenden Kampf wirklich beenden?")) leaveToSetup();
  });
  try {
    app.info = await api("/api/setup");
  } catch (error) {
    $("setup-title").textContent = "Server nicht erreichbar";
    return;
  }
  app.info.characters.forEach(char => { app.chars[char.id] = char; });
  initSetup();
  watchForRunningMatch();
}

init();
