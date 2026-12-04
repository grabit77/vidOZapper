const I18N = {
  it: {
    app_title: "zapping pozzo",
    app_tagline: "Trasforma una cartella di video in un unico viaggio allucinato.",

    status_idle: "in attesa",
    status_running: "in esecuzione",
    status_done: "completato",
    status_error: "fallito",
    status_stopped: "interrotto",
    status_stopping: "interruzione…",
    status_unreachable: "server non raggiungibile",

    step1_title: "Scegli i video",
    step1_hint: "Indica la cartella che contiene i filmati e dove vuoi salvare il risultato.",
    label_input: "Cartella con i video",
    input_placeholder: "es. C:\\video\\sorgenti",
    label_output: "Dove salvare il video",
    output_hint: "Il file verrà creato in questa posizione. Se esiste già, verrà sostituito.",

    step2_title: "Scegli l'effetto",
    step2_hint: "Non serve sapere come funziona: scegli solo la sensazione che vuoi ottenere.",
    effect_group_aria: "Effetto",
    effect_tube: "Tunnel di video",
    effect_tube_desc: "I filmati diventano le pareti di un tunnel e la camera ci cade dentro.",
    effect_morph: "Caduta morbida",
    effect_morph_desc: "Le scene si sciolgono l'una nell'altra con dissolvenze e zoom puliti.",
    effect_glitch: "Scioglimento",
    effect_glitch_desc: "I canali si deformano e colano uno dentro l'altro, effetto datamosh.",

    step3_title: "Durata e ritmo",
    step3_hint: "Scegli quanto deve durare il video e quanto veloce deve scorrere.",
    label_duration: "Quanto deve durare",
    unit_minutes: "minuti",
    label_pace: "Ritmo",
    pace_slow: "Lento e ipnotico",
    pace_normal: "Equilibrato",
    pace_fast: "Veloce e caotico",
    chips_label: "Scorciatoie:",

    step4_title: "Qualità e audio",
    step4_hint: "Più qualità significa un video più nitido, ma anche più tempo per crearlo.",
    label_quality: "Qualità",
    quality_draft: "Bozza veloce (640p)",
    quality_normal: "Buona (720p)",
    quality_high: "Alta (1080p, più lenta)",
    label_audio: "Includi l'audio",
    audio_hint: "Mescola i suoni originali dei video.",

    extras_summary: "Impostazioni extra",
    extras_hint: "Sono opzionali: se non tocchi niente, il programma sceglie valori sensati.",
    label_direction: "Direzione",
    direction_forward: "Scendi nel tunnel",
    direction_backward: "Risali verso l'uscita",
    label_seed: "Stesso risultato ogni volta",
    seed_hint: "Lascia vuoto per un montaggio casuale. Lo stesso numero ripete lo stesso montaggio.",
    label_motion: "Movimento della camera",
    motion_calm: "Tranquillo",
    motion_normal: "Equilibrato",
    motion_lively: "Molto movimentato",
    label_depth: "Profondità del tunnel",
    depth_short: "Corto",
    depth_normal: "Normale",
    depth_deep: "Profondo",
    label_strength: "Forza dello scioglimento",
    strength_light: "Leggero",
    strength_normal: "Normale",
    strength_strong: "Estremo",
    label_zoom: "Quanto zoom",
    zoom_soft: "Poco",
    zoom_normal: "Normale",
    zoom_strong: "Molto",
    label_preview: "Solo prova",
    preview_hint: "Controlla che i file siano leggibili senza creare il video.",

    legend_title: "Legenda",
    legend_hint: "Cosa significano davvero i controlli, senza parole tecniche.",
    legend_input: "Cartella dei video",
    legend_input_desc: "La cartella sul tuo computer dove hai messo i filmati di partenza.",
    legend_effect: "Effetto",
    legend_effect_desc: "Cosa succede alle immagini: tunnel, dissolvenza o scioglimento.",
    legend_duration: "Durata",
    legend_duration_desc: "Quanto sarà lungo il video finale, espresso in minuti.",
    legend_pace: "Ritmo",
    legend_pace_desc: "Quanto in fretta cambiano le scene e quanto veloce scorre la caduta.",
    legend_quality: "Qualità",
    legend_quality_desc: "Più alta = immagini più nitide, ma il computer ci mette più tempo.",
    legend_audio: "Audio",
    legend_audio_desc: "Prende i suoni originali e li mescola insieme al video.",
    legend_direction: "Direzione",
    legend_direction_desc: "Scendere nel tunnel oppure risalire verso l'uscita.",
    legend_seed: "Stesso risultato",
    legend_seed_desc: "Un numero qualsiasi ripete sempre lo stesso montaggio. Vuoto = casuale.",
    legend_preview: "Solo prova",
    legend_preview_desc: "Controlla i file e i comandi senza creare nessun video.",
    legend_local: "Tutto in locale",
    legend_local_desc: "I video non vengono caricati online: il browser parla solo con questo computer.",

    actions_start: "Crea il video",
    actions_stop: "Ferma",
    actions_hint: "Il video viene creato sul computer. Puoi seguire l'avanzamento nel pannello a destra.",

    log_title: "Attività",
    log_hint: "Qui vedi cosa sta facendo il programma. I messaggi tecnici possono restare in italiano.",

    footer_note: "zapping_pozzo è un progetto locale: niente account, niente upload, niente cloud.",

    problem_server: "Server non raggiungibile",
    problem_server_detail: "Il pannello web non risponde. Rilancia python web.py e ricarica la pagina.",
    problem_start: "Avvio rifiutato",
    problem_error: "Il render ha segnalato un errore",
    problem_disk: "Disco pieno",
    problem_memory: "Memoria insufficiente",
    problem_render: "Render fallito",
    problem_render_exit: "Il processo è uscito con codice {detail}.",
    problem_stopped: "Render interrotto",

    missing_input: "Scegli la cartella con i video.",
    input_missing: "Questa cartella non esiste o non è accessibile: {detail}",
    missing_output: "Indica dove salvare il video.",
    output_is_dir: "Il percorso del video è una cartella, non un file.",
    output_parent_missing: "La cartella di destinazione non esiste: {detail}",
    bad_effect: "Effetto non riconosciuto.",
    bad_duration: "La durata deve essere un numero maggiore di zero.",
    bad_pace: "Ritmo non riconosciuto.",
    bad_quality: "Qualità non riconosciuta.",
    bad_direction: "Direzione non riconosciuta.",
    bad_seed: "Il numero per ripetere il montaggio deve essere un numero intero.",
    bad_motion: "Movimento della camera non riconosciuto.",
    bad_depth: "Profondità del tunnel non riconosciuta.",
    bad_strength: "Forza dello scioglimento non riconosciuta.",
    bad_zoom: "Quantità di zoom non riconosciuta.",
    already_running: "C'è già un video in produzione. Fermalo prima di avviarne un altro.",
    start_failed: "Non è stato possibile avviare il render.",
  },
  en: {
    app_title: "zapping pozzo",
    app_tagline: "Turn a folder of videos into one long, hallucinated trip.",

    status_idle: "ready",
    status_running: "rendering",
    status_done: "done",
    status_error: "failed",
    status_stopped: "stopped",
    status_stopping: "stopping…",
    status_unreachable: "server unreachable",

    step1_title: "Pick your videos",
    step1_hint: "Choose the folder that holds your clips and where the result should be saved.",
    label_input: "Folder with your videos",
    input_placeholder: "e.g. C:\\video\\source",
    label_output: "Where to save the video",
    output_hint: "The file is created here. If it already exists, it will be replaced.",

    step2_title: "Pick a look",
    step2_hint: "You do not need to know how it works: just choose the feeling you want.",
    effect_group_aria: "Effect",
    effect_tube: "Video tunnel",
    effect_tube_desc: "Your clips become the walls of a tunnel and the camera falls through it.",
    effect_morph: "Soft fall",
    effect_morph_desc: "Scenes melt into each other with clean dissolves and a slow zoom.",
    effect_glitch: "Meltdown",
    effect_glitch_desc: "Channels warp and drip into each other, like a datamosh dream.",

    step3_title: "Length and pace",
    step3_hint: "Choose how long the video should be and how fast it should move.",
    label_duration: "How long should it be",
    unit_minutes: "minutes",
    label_pace: "Pace",
    pace_slow: "Slow and hypnotic",
    pace_normal: "Balanced",
    pace_fast: "Fast and chaotic",
    chips_label: "Shortcuts:",

    step4_title: "Quality and sound",
    step4_hint: "Higher quality means a sharper video, but it takes longer to create.",
    label_quality: "Quality",
    quality_draft: "Fast draft (640p)",
    quality_normal: "Good (720p)",
    quality_high: "High (1080p, slower)",
    label_audio: "Include sound",
    audio_hint: "Mixes the original sounds from the clips.",

    extras_summary: "Extra settings",
    extras_hint: "They are optional: leave everything alone and the program picks sensible values.",
    label_direction: "Direction",
    direction_forward: "Fall into the tunnel",
    direction_backward: "Climb back out",
    label_seed: "Repeat the same result",
    seed_hint: "Leave empty for a random edit. The same number repeats the same edit.",
    label_motion: "Camera movement",
    motion_calm: "Calm",
    motion_normal: "Balanced",
    motion_lively: "Very lively",
    label_depth: "Tunnel depth",
    depth_short: "Short",
    depth_normal: "Normal",
    depth_deep: "Deep",
    label_strength: "Melt strength",
    strength_light: "Light",
    strength_normal: "Normal",
    strength_strong: "Extreme",
    label_zoom: "How much zoom",
    zoom_soft: "A little",
    zoom_normal: "Normal",
    zoom_strong: "A lot",
    label_preview: "Dry run only",
    preview_hint: "Check that the files are readable without creating the video.",

    legend_title: "Legend",
    legend_hint: "What the controls actually mean, without the technical words.",
    legend_input: "Video folder",
    legend_input_desc: "The folder on your computer where the source clips live.",
    legend_effect: "Look",
    legend_effect_desc: "What happens to the image: tunnel, dissolve or meltdown.",
    legend_duration: "Length",
    legend_duration_desc: "How long the final video will be, in minutes.",
    legend_pace: "Pace",
    legend_pace_desc: "How quickly scenes change and how fast the fall feels.",
    legend_quality: "Quality",
    legend_quality_desc: "Higher means sharper images, but the computer needs more time.",
    legend_audio: "Sound",
    legend_audio_desc: "Takes the original audio and mixes it with the video.",
    legend_direction: "Direction",
    legend_direction_desc: "Fall into the tunnel or climb back toward the exit.",
    legend_seed: "Repeat result",
    legend_seed_desc: "Any number repeats the same edit. Empty = random.",
    legend_preview: "Dry run",
    legend_preview_desc: "Checks files and commands without creating any video.",
    legend_local: "All local",
    legend_local_desc: "Videos are never uploaded: the browser only talks to this computer.",

    actions_start: "Create the video",
    actions_stop: "Stop",
    actions_hint: "The video is created on this computer. Follow the progress in the panel on the right.",

    log_title: "Activity",
    log_hint: "See what the program is doing. Technical messages may stay in Italian.",

    footer_note: "zapping_pozzo is a local project: no account, no upload, no cloud.",

    problem_server: "Server unreachable",
    problem_server_detail: "The web panel is not responding. Run python web.py again and reload the page.",
    problem_start: "Start refused",
    problem_error: "The render reported an error",
    problem_disk: "Disk full",
    problem_memory: "Not enough memory",
    problem_render: "Render failed",
    problem_render_exit: "The process exited with code {detail}.",
    problem_stopped: "Render stopped",

    missing_input: "Choose the folder with your videos.",
    input_missing: "That folder does not exist or is not accessible: {detail}",
    missing_output: "Choose where to save the video.",
    output_is_dir: "The output path is a folder, not a file.",
    output_parent_missing: "The destination folder does not exist: {detail}",
    bad_effect: "Unknown effect.",
    bad_duration: "Duration must be a number greater than zero.",
    bad_pace: "Unknown pace.",
    bad_quality: "Unknown quality.",
    bad_direction: "Unknown direction.",
    bad_seed: "The repeat number must be a whole number.",
    bad_motion: "Unknown camera movement.",
    bad_depth: "Unknown tunnel depth.",
    bad_strength: "Unknown melt strength.",
    bad_zoom: "Unknown zoom amount.",
    already_running: "A video is already being made. Stop it before starting another one.",
    start_failed: "Could not start the render.",
  },
};

const ERROR_KEYS = new Set([
  "missing_input", "input_missing", "missing_output", "output_is_dir",
  "output_parent_missing", "bad_effect", "bad_duration", "bad_pace",
  "bad_quality", "bad_direction", "bad_seed", "bad_motion", "bad_depth",
  "bad_strength", "bad_zoom", "already_running", "start_failed",
]);

const OUTPUT_NAMES = {
  tube: "zapping_pozzo_tube.mp4",
  morph: "zapping_pozzo_morph.mp4",
  glitch: "zapping_pozzo_glitch.mp4",
};

const form = document.getElementById("form");
const logEl = document.getElementById("log");
const statusEl = document.getElementById("status");
const alertsEl = document.getElementById("alerts");
const go = document.getElementById("start");
const stop = document.getElementById("stop");
const durationEl = document.getElementById("duration_min");
const outputEl = form.elements.namedItem("output");

let lang = localStorage.getItem("zapping_pozzo_lang");
if (lang !== "it" && lang !== "en") {
  lang = (navigator.language || "it").toLowerCase().startsWith("en") ? "en" : "it";
}

let state = {kind: "idle", exit: null};
let seen = 0;
let problems = [];
let stopRequested = false;
let alertedExit = null;
let autoOutput = true;

function t(key, vars) {
  let text = (I18N[lang] && I18N[lang][key]) || I18N.it[key] || key;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.replaceAll("{" + name + "}", String(value));
    }
  }
  return text;
}

function applyLang(next) {
  lang = next;
  localStorage.setItem("zapping_pozzo_lang", lang);
  document.documentElement.lang = lang;
  document.title = t("app_title");

  for (const el of document.querySelectorAll("[data-i18n]")) {
    el.textContent = t(el.dataset.i18n);
  }
  for (const el of document.querySelectorAll("[data-i18n-placeholder]")) {
    el.placeholder = t(el.dataset.i18nPlaceholder);
  }
  for (const el of document.querySelectorAll("[data-i18n-aria]")) {
    el.setAttribute("aria-label", t(el.dataset.i18nAria));
  }

  for (const btn of document.querySelectorAll("[data-lang]")) {
    const active = btn.dataset.lang === lang;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-pressed", String(active));
  }

  renderStatus();
  renderProblems();
}

function renderStatus() {
  statusEl.textContent = t("status_" + state.kind);
  statusEl.dataset.state = state.kind;
}

function renderProblems() {
  alertsEl.replaceChildren();
  for (let i = 0; i < problems.length; i += 1) {
    const problem = problems[i];
    const box = document.createElement("div");
    box.className = "alert";

    const text = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = t(problem.key);
    text.append(strong);
    if (problem.detail) {
      text.append(document.createElement("br"), document.createTextNode(problem.detail));
    }

    const close = document.createElement("button");
    close.type = "button";
    close.setAttribute("aria-label", lang === "it" ? "chiudi" : "close");
    close.textContent = "×";
    close.addEventListener("click", () => {
      problems = problems.filter((_, index) => index !== i);
      renderProblems();
    });

    box.append(text, close);
    alertsEl.prepend(box);
  }
}

function addProblem(key, detail) {
  if (!problems.some((item) => item.key === key && item.detail === detail)) {
    problems.push({key, detail: detail || ""});
    if (problems.length > 4) problems.shift();
  }
  renderProblems();
}

function explainLine(line) {
  if (/No space left on device/i.test(line)) return {key: "problem_disk"};
  if (/MemoryError|cannot allocate memory/i.test(line)) return {key: "problem_memory"};
  if (/\[errore\]|Traceback|FileNotFoundError|PermissionError|RuntimeError|OSError|ModuleNotFoundError|Error:/i.test(line)) {
    return {key: "problem_error", detail: line.trim().slice(0, 500)};
  }
  return null;
}

function payload() {
  const data = {};
  for (const el of form.elements) {
    if (!el.name || el.disabled) continue;
    if (el.type === "checkbox") data[el.name] = el.checked;
    else data[el.name] = el.value.trim();
  }
  return data;
}

function syncEffect() {
  const checked = form.querySelector('input[name="effect"]:checked');
  const effect = checked ? checked.value : "tube";

  for (const card of document.querySelectorAll("[data-effect-card]")) {
    const input = card.querySelector("input");
    card.classList.toggle("is-selected", Boolean(input && input.checked));
  }
  for (const block of document.querySelectorAll("[data-effect-block]")) {
    block.classList.toggle("is-hidden", block.dataset.effectBlock !== effect);
  }
  if (autoOutput) {
    outputEl.value = OUTPUT_NAMES[effect] || "zapping_pozzo.mp4";
  }
}

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if (!form.reportValidity()) return;

  go.disabled = true;
  stop.disabled = true;
  stopRequested = false;
  setState("running");
  let res;
  try {
    res = await fetch("/start", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload()),
    });
  } catch (err) {
    addProblem("problem_server", t("problem_server_detail"));
    setState("unreachable");
    go.disabled = false;
    return;
  }

  let body = {};
  try {
    body = await res.json();
  } catch (err) {
    body = {error: "start_failed"};
  }

  if (!res.ok) {
    const key = body.error || "start_failed";
    if (ERROR_KEYS.has(key)) {
      addProblem("problem_start", t(key, {detail: body.detail || ""}));
    } else {
      addProblem("problem_start", body.detail || String(key));
    }
    setState("idle");
    go.disabled = false;
    return;
  }

  seen = 0;
  alertedExit = null;
  stopRequested = false;
  problems = [];
  renderProblems();
  logEl.textContent = "";
  setState("running");
  go.disabled = true;
  stop.disabled = false;
});

stop.addEventListener("click", async () => {
  if (stop.disabled) return;
  stopRequested = true;
  setState("stopping");
  try {
    await fetch("/stop", {method: "POST"});
  } catch (err) {
    addProblem("problem_server", t("problem_server_detail"));
    setState("unreachable");
  }
});

for (const input of document.querySelectorAll('input[name="effect"]')) {
  input.addEventListener("change", syncEffect);
}

for (const button of document.querySelectorAll("[data-min]")) {
  button.addEventListener("click", () => {
    durationEl.value = button.dataset.min;
    durationEl.dispatchEvent(new Event("input", {bubbles: true}));
  });
}

outputEl.addEventListener("input", () => {
  autoOutput = false;
});

for (const button of document.querySelectorAll("[data-lang]")) {
  button.addEventListener("click", () => applyLang(button.dataset.lang));
}

function setState(kind, exit = null) {
  state = {kind, exit};
  renderStatus();
}

async function poll() {
  let body;
  try {
    const res = await fetch("/status?from=" + seen);
    body = await res.json();
  } catch (err) {
    setState("unreachable");
    setTimeout(poll, 1200);
    return;
  }

  if (body.lines && body.lines.length) {
    logEl.textContent += body.lines.join("\n") + "\n";
    logEl.scrollTop = logEl.scrollHeight;
    seen = body.next;
    for (const line of body.lines) {
      const hit = explainLine(line);
      if (hit) addProblem(hit.key, hit.detail);
    }
  }

  go.disabled = Boolean(body.running);
  stop.disabled = !body.running || stopRequested;

  if (body.running) {
    setState(stopRequested ? "stopping" : "running");
  } else if (body.exit === null) {
    if (stopRequested) {
      stopRequested = false;
      setState("stopped");
    } else {
      setState("idle");
    }
  } else if (body.exit !== 0) {
    if (stopRequested) {
      stopRequested = false;
      setState("stopped");
    } else {
      setState("error");
      const token = String(body.exit) + ":" + seen;
      if (alertedExit !== token) {
        alertedExit = token;
        addProblem("problem_render", t("problem_render_exit", {detail: body.exit}));
      }
    }
  } else {
    stopRequested = false;
    setState("done");
  }

  setTimeout(poll, 800);
}

window.addEventListener("beforeunload", (ev) => {
  if (state.kind === "running" || state.kind === "stopping") {
    ev.preventDefault();
    ev.returnValue = "";
  }
});

applyLang(lang);
syncEffect();
poll();
