const I18N = {
  it: {
    app_title: "vidOZapper",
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

    step3_title: "Durata e montaggio",
    step3_hint: "Qui decidi quanto dura il video e come vengono scelte e montate le scene.",
    label_duration: "Quanto deve durare",
    unit_minutes: "minuti",
    label_min_sec: "Durata minima di una scena",
    min_sec_hint: "In secondi. Vale per ogni pezzo preso dai video.",
    label_max_sec: "Durata massima di una scena",
    max_sec_hint: "In secondi. Deve essere almeno quanto il minimo.",
    label_black_gap: "Stacco nero tra le scene",
    black_gap_hint: "Secondi di nero o statico. 0 = nessuno stacco.",
    label_gap_static_volume: "Volume dello statico",
    gap_static_volume_hint: "Da 0 a 1, usato solo con lo statico attivo.",
    label_seed: "Stesso risultato ogni volta",
    seed_hint: "Lascia vuoto per un montaggio casuale. Lo stesso numero ripete lo stesso montaggio.",
    label_direction: "Direzione",
    direction_forward: "Scendi nel tunnel",
    direction_backward: "Risali verso l'uscita",
    label_exact_target: "Durata esatta",
    exact_target_hint: "Taglia l'ultima scena per arrivare al minuto preciso.",
    label_unique_sources: "Usa ogni video una volta",
    unique_sources_hint: "Prima di ripetere una sorgente, le usa tutte.",
    label_gap_static: "Statico TV negli stacchi",
    gap_static_hint: "Sostituisce il nero con la neve televisiva.",
    chips_label: "Scorciatoie durata:",

    step4_title: "Qualità e audio",
    step4_hint: "Più qualità significa un video più nitido, ma anche più tempo per crearlo.",
    label_width: "Larghezza (pixel)",
    label_height: "Altezza (pixel)",
    label_fps: "Fotogrammi al secondo",
    label_crf: "Nitidezza H.264 (CRF)",
    crf_hint: "Più basso = più nitido e più pesante. 18–23 è un buon intervallo.",
    label_preset: "Velocità di codifica",
    preset_hint: "Più lento = file più piccolo a parità di qualità.",
    label_audio_bitrate: "Qualità audio",
    label_audio: "Includi l'audio",
    audio_hint: "Mescola i suoni originali dei video.",

    tube_title: "Controlli del tunnel",
    tube_hint: "Ogni valore cambia un aspetto preciso del tunnel. I default sono già equilibrati.",
    tube_speed: "Velocità di caduta",
    tube_speed_hint: "Raggi del tubo al secondo.",
    tube_band: "Altezza degli anelli",
    tube_band_hint: "In raggi del tubo.",
    tube_gap: "Spazio tra gli anelli",
    tube_gap_hint: "Frazione dell'altezza dell'anello.",
    tube_fov: "Campo visivo",
    tube_fov_hint: "Gradi verticali: più alto = più campo visivo.",
    tube_copies: "Copie attorno al tubo",
    tube_copies_hint: "2 crea un tubo specchiato senza cuciture.",
    tube_tilt: "Inclinazione camera",
    tube_tilt_hint: "Gradi su/giù. 0 = sempre dritta.",
    tube_turn: "Rotazione camera",
    tube_turn_hint: "Gradi a destra/sinistra.",
    tube_spin: "Rollio continuo",
    tube_spin_hint: "Gradi al secondo. Negativo gira dall'altro lato.",
    tube_roll_wobble: "Oscillazione del rollio",
    tube_roll_wobble_hint: "Gradi di oscillazione lenta.",
    tube_fog: "Nebbia",
    tube_fog_hint: "Distanza in raggi: più alta = tunnel più limpido.",
    tube_static: "Statico in fondo",
    tube_static_hint: "Distanza in raggi. 0 = nessuno statico.",
    tube_audio_window: "Sovrapposizione audio",
    tube_audio_window_hint: "Secondi di dissolvenza tra i suoni.",
    tube_texture: "Dimensione texture",
    tube_texture_hint: "Larghezza in pixel delle immagini sugli anelli.",

    glitch_title: "Controlli dello scioglimento",
    glitch_hint: "Qui puoi regolare con precisione come si deforma il movimento delle immagini.",
    radial: "Spinta radiale",
    radial_hint: "Pixel per fotogramma: velocità dello zoom.",
    drift: "Spinta in avanti",
    drift_hint: "Riempie il centro del pozzo.",
    glitch_mix: "Intensità glitch",
    glitch_mix_hint: "0 = movimento originale, 1 = effetto pieno.",
    center_x: "Punto di fuga X",
    center_hint: "0 = sinistra, 0,5 = centro, 1 = destra.",
    center_y: "Punto di fuga Y",
    center_y_hint: "0 = alto, 0,5 = centro, 1 = basso.",
    carry: "Movimento originale",
    carry_hint: "0 = solo effetto, 2 = molto movimento originale.",
    drag: "Scia temporale",
    drag_hint: "Quanto resta il movimento dei frame precedenti.",
    drag_decay: "Decadimento scia",
    drag_decay_hint: "Quanto in fretta la scia svanisce.",
    power: "Curva di profondità",
    power_hint: "Sopra 1 concentra la spinta sui bordi.",
    wobble: "Oscillazione punto di fuga",
    wobble_hint: "0 = fermo, 1 = molto oscillante.",
    wobble_speed: "Velocità oscillazione",
    wobble_speed_hint: "Radianti per fotogramma.",
    max_mv: "Limite di movimento",
    max_mv_hint: "Pixel massimi di spostamento per sicurezza.",
    reset_every: "Azzera scia ogni N frame",
    reset_every_hint: "0 = mai.",
    codec: "Formato intermedio",
    codec_hint: "Formato usato prima dell'esportazione finale.",
    qscale: "Qualità intermedia",
    qscale_hint: "1 = migliore, 31 = peggiore.",
    allow_p_intra: "Scene più leggibili",
    allow_p_intra_hint: "Consente blocchi intra nei P-frame: meno datamosh.",

    morph_title: "Controlli della caduta morbida",
    morph_hint: "Dissolvenze e zoom: qui puoi dosarli esattamente.",
    crossfade: "Durata dissolvenza",
    crossfade_hint: "Secondi. 0 = taglio netto.",
    zoom: "Zoom massimo",
    zoom_hint: "1 = nessuno zoom, 4 = molto zoom.",

    extras_summary: "Altri controlli",
    extras_hint: "Opzionali: durate progressive, percorsi degli strumenti e opzioni di debug.",
    label_min_sec_inizio: "Scena iniziale: minimo (s)",
    label_max_sec_inizio: "Scena iniziale: massimo (s)",
    label_min_sec_fine: "Scena finale: minimo (s)",
    label_max_sec_fine: "Scena finale: massimo (s)",
    ramp_hint: "Se compili queste durate, le scene cambiano gradualmente dall'inizio alla fine.",
    label_ffglitch_dir: "Cartella FFglitch",
    label_ffmpeg: "Percorso ffmpeg",
    label_ffprobe: "Percorso ffprobe",
    label_temp_dir: "Cartella temporanea",
    label_no_download: "Non scaricare FFglitch",
    no_download_hint: "Usa solo i binari già presenti.",
    label_keep_temp: "Tieni i file temporanei",
    keep_temp_hint: "Non cancellare i passaggi intermedi.",
    label_allow_keyframes: "Accetta più keyframe",
    allow_keyframes_hint: "Meno datamosh, transizioni più pulite.",
    label_verbose: "Mostra i comandi",
    verbose_hint: "Scrive nel log i comandi eseguiti.",
    label_preview: "Solo prova",
    preview_hint: "Controlla i file senza creare il video.",

    legend_title: "Legenda",
    legend_hint: "Cosa significano davvero i controlli, senza parole tecniche.",
    legend_input: "Cartella dei video",
    legend_input_desc: "La cartella sul tuo computer dove hai messo i filmati di partenza.",
    legend_effect: "Effetto",
    legend_effect_desc: "Cosa succede alle immagini: tunnel, dissolvenza o scioglimento.",
    legend_duration: "Durata",
    legend_duration_desc: "Quanto sarà lungo il video finale, espresso in minuti.",
    legend_scene: "Scene",
    legend_scene_desc: "Quanto durano i pezzi presi dai video e come vengono montati.",
    legend_quality: "Qualità",
    legend_quality_desc: "Risoluzione, nitidezza e velocità di codifica del file finale.",
    legend_audio: "Audio",
    legend_audio_desc: "Prende i suoni originali e li mescola insieme al video.",
    legend_specific: "Controlli specifici",
    legend_specific_desc: "Ogni effetto mostra i suoi parametri: velocità, camera, geometria, deformazione.",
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

    footer_note: "vidOZapper è un progetto locale: niente account, niente upload, niente cloud.",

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
    bad_direction: "Direzione non riconosciuta.",
    bad_seed: "Il numero per ripetere il montaggio deve essere un numero intero.",
    bad_value: "Controllo non valido: {detail}",
    bad_resolution: "Larghezza e altezza devono essere numeri pari.",
    bad_fps: "FPS non valido: scegli 25 o 30.",
    check_segments: "La durata minima di una scena non può superare la massima.",
    check_ramp: "Nelle durate progressive il minimo non può superare il massimo.",
    already_running: "C'è già un video in produzione. Fermalo prima di avviarne un altro.",
    start_failed: "Non è stato possibile avviare il render.",
  },
  en: {
    app_title: "vidOZapper",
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

    step3_title: "Length and edit",
    step3_hint: "Decide how long the video is and how the scenes are picked and assembled.",
    label_duration: "How long should it be",
    unit_minutes: "minutes",
    label_min_sec: "Shortest scene",
    min_sec_hint: "In seconds. Applies to every clip taken from the sources.",
    label_max_sec: "Longest scene",
    max_sec_hint: "In seconds. It must be at least the minimum.",
    label_black_gap: "Black gap between scenes",
    black_gap_hint: "Seconds of black or static. 0 = no gap.",
    label_gap_static_volume: "Static volume",
    gap_static_volume_hint: "From 0 to 1, only used when static is on.",
    label_seed: "Repeat the same result",
    seed_hint: "Leave empty for a random edit. The same number repeats the same edit.",
    label_direction: "Direction",
    direction_forward: "Fall into the tunnel",
    direction_backward: "Climb back out",
    label_exact_target: "Exact length",
    exact_target_hint: "Trims the last scene to hit the exact minute.",
    label_unique_sources: "Use every video once",
    unique_sources_hint: "Uses all sources before repeating one.",
    label_gap_static: "TV static in the gaps",
    gap_static_hint: "Replaces black with TV snow.",
    chips_label: "Length shortcuts:",

    step4_title: "Quality and sound",
    step4_hint: "Higher quality means a sharper video, but it takes longer to create.",
    label_width: "Width (pixels)",
    label_height: "Height (pixels)",
    label_fps: "Frames per second",
    label_crf: "H.264 sharpness (CRF)",
    crf_hint: "Lower = sharper and heavier. 18–23 is a good range.",
    label_preset: "Encoding speed",
    preset_hint: "Slower = smaller file at the same quality.",
    label_audio_bitrate: "Audio quality",
    label_audio: "Include sound",
    audio_hint: "Mixes the original sounds from the clips.",

    tube_title: "Tunnel controls",
    tube_hint: "Every value changes one precise part of the tunnel. The defaults are already balanced.",
    tube_speed: "Fall speed",
    tube_speed_hint: "Tunnel radii per second.",
    tube_band: "Ring height",
    tube_band_hint: "In tunnel radii.",
    tube_gap: "Space between rings",
    tube_gap_hint: "Fraction of the ring height.",
    tube_fov: "Field of view",
    tube_fov_hint: "Vertical degrees: higher = wider view.",
    tube_copies: "Copies around the tunnel",
    tube_copies_hint: "2 creates a mirrored, seamless tunnel.",
    tube_tilt: "Camera tilt",
    tube_tilt_hint: "Degrees up/down. 0 = always straight.",
    tube_turn: "Camera turn",
    tube_turn_hint: "Degrees left/right.",
    tube_spin: "Continuous roll",
    tube_spin_hint: "Degrees per second. Negative spins the other way.",
    tube_roll_wobble: "Roll wobble",
    tube_roll_wobble_hint: "Degrees of slow wobble.",
    tube_fog: "Fog",
    tube_fog_hint: "Distance in radii: higher = clearer tunnel.",
    tube_static: "Static at the end",
    tube_static_hint: "Distance in radii. 0 = no static.",
    tube_audio_window: "Audio crossfade",
    tube_audio_window_hint: "Seconds of overlap between sounds.",
    tube_texture: "Texture size",
    tube_texture_hint: "Pixel width of the images on the rings.",

    glitch_title: "Meltdown controls",
    glitch_hint: "Fine-tune how the movement in the image is deformed.",
    radial: "Radial push",
    radial_hint: "Pixels per frame: zoom speed.",
    drift: "Forward push",
    drift_hint: "Fills the center of the well.",
    glitch_mix: "Glitch amount",
    glitch_mix_hint: "0 = original movement, 1 = full effect.",
    center_x: "Vanishing point X",
    center_hint: "0 = left, 0.5 = center, 1 = right.",
    center_y: "Vanishing point Y",
    center_y_hint: "0 = top, 0.5 = center, 1 = bottom.",
    carry: "Original movement",
    carry_hint: "0 = effect only, 2 = lots of original movement.",
    drag: "Temporal trail",
    drag_hint: "How much motion remains from previous frames.",
    drag_decay: "Trail decay",
    drag_decay_hint: "How quickly the trail fades.",
    power: "Depth curve",
    power_hint: "Above 1 pushes the effect toward the edges.",
    wobble: "Vanishing point wobble",
    wobble_hint: "0 = still, 1 = very wobbly.",
    wobble_speed: "Wobble speed",
    wobble_speed_hint: "Radians per frame.",
    max_mv: "Movement limit",
    max_mv_hint: "Maximum pixel shift, for safety.",
    reset_every: "Reset trail every N frames",
    reset_every_hint: "0 = never.",
    codec: "Intermediate format",
    codec_hint: "Format used before the final export.",
    qscale: "Intermediate quality",
    qscale_hint: "1 = best, 31 = worst.",
    allow_p_intra: "More readable scenes",
    allow_p_intra_hint: "Allows intra blocks in P-frames: less datamosh.",

    morph_title: "Soft fall controls",
    morph_hint: "Dissolves and zoom: dose them exactly here.",
    crossfade: "Dissolve length",
    crossfade_hint: "Seconds. 0 = hard cut.",
    zoom: "Maximum zoom",
    zoom_hint: "1 = no zoom, 4 = lots of zoom.",

    extras_summary: "More controls",
    extras_hint: "Optional: progressive durations, tool paths and debug options.",
    label_min_sec_inizio: "Opening scene: minimum (s)",
    label_max_sec_inizio: "Opening scene: maximum (s)",
    label_min_sec_fine: "Final scene: minimum (s)",
    label_max_sec_fine: "Final scene: maximum (s)",
    ramp_hint: "If you fill these in, scene lengths change gradually from start to end.",
    label_ffglitch_dir: "FFglitch folder",
    label_ffmpeg: "ffmpeg path",
    label_ffprobe: "ffprobe path",
    label_temp_dir: "Temporary folder",
    label_no_download: "Do not download FFglitch",
    no_download_hint: "Use only the binaries already present.",
    label_keep_temp: "Keep temporary files",
    keep_temp_hint: "Do not delete intermediate steps.",
    label_allow_keyframes: "Allow more keyframes",
    allow_keyframes_hint: "Less datamosh, cleaner transitions.",
    label_verbose: "Show the commands",
    verbose_hint: "Writes the executed commands to the log.",
    label_preview: "Dry run only",
    preview_hint: "Check the files without creating the video.",

    legend_title: "Legend",
    legend_hint: "What the controls actually mean, without the technical words.",
    legend_input: "Video folder",
    legend_input_desc: "The folder on your computer where the source clips live.",
    legend_effect: "Look",
    legend_effect_desc: "What happens to the image: tunnel, dissolve or meltdown.",
    legend_duration: "Length",
    legend_duration_desc: "How long the final video will be, in minutes.",
    legend_scene: "Scenes",
    legend_scene_desc: "How long the pieces taken from the videos are and how they are assembled.",
    legend_quality: "Quality",
    legend_quality_desc: "Resolution, sharpness and encoding speed of the final file.",
    legend_audio: "Sound",
    legend_audio_desc: "Takes the original audio and mixes it with the video.",
    legend_specific: "Specific controls",
    legend_specific_desc: "Each effect shows its own parameters: speed, camera, geometry, deformation.",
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

    footer_note: "vidOZapper is a local project: no account, no upload, no cloud.",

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
    bad_direction: "Unknown direction.",
    bad_seed: "The repeat number must be a whole number.",
    bad_value: "Invalid control: {detail}",
    bad_resolution: "Width and height must be even numbers.",
    bad_fps: "Invalid FPS: choose 25 or 30.",
    check_segments: "The shortest scene cannot be longer than the longest scene.",
    check_ramp: "In the progressive durations the minimum cannot exceed the maximum.",
    already_running: "A video is already being made. Stop it before starting another one.",
    start_failed: "Could not start the render.",
  },
};

const ERROR_KEYS = new Set([
  "missing_input", "input_missing", "missing_output", "output_is_dir",
  "output_parent_missing", "bad_effect", "bad_duration", "bad_direction",
  "bad_seed", "bad_value", "bad_resolution", "bad_fps", "check_segments",
  "check_ramp", "already_running", "start_failed",
]);

const OUTPUT_NAMES = {
  tube: "vidOZapper_tube.mp4",
  morph: "vidOZapper_morph.mp4",
  glitch: "vidOZapper_glitch.mp4",
};

const form = document.getElementById("form");
const logEl = document.getElementById("log");
const statusEl = document.getElementById("status");
const alertsEl = document.getElementById("alerts");
const go = document.getElementById("start");
const stop = document.getElementById("stop");
const durationEl = document.getElementById("duration_min");
const outputEl = form.elements.namedItem("output");

let lang = localStorage.getItem("vidOZapper_lang");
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
  localStorage.setItem("vidOZapper_lang", lang);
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
    if (el.type === "checkbox") {
      data[el.name] = el.checked;
    } else if (el.type === "radio") {
      if (el.checked) data[el.name] = el.value;
    } else {
      data[el.name] = el.value.trim();
    }
  }
  return data;
}

function numberField(name) {
  const el = form.elements.namedItem(name);
  return el ? Number(el.value) : 0;
}

function validateForm() {
  if (numberField("min_sec") > numberField("max_sec")) {
    return {key: "check_segments"};
  }
  const pairs = [
    ["min_sec_inizio", "max_sec_inizio"],
    ["min_sec_fine", "max_sec_fine"],
  ];
  for (const [minName, maxName] of pairs) {
    const minEl = form.elements.namedItem(minName);
    const maxEl = form.elements.namedItem(maxName);
    if (minEl.value.trim() && maxEl.value.trim()
        && Number(minEl.value) > Number(maxEl.value)) {
      return {key: "check_ramp"};
    }
  }
  if (numberField("width") % 2 !== 0 || numberField("height") % 2 !== 0) {
    return {key: "bad_resolution"};
  }
  return null;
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
    outputEl.value = OUTPUT_NAMES[effect] || "vidOZapper.mp4";
  }
}

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if (!form.reportValidity()) return;

  const invalid = validateForm();
  if (invalid) {
    addProblem(invalid.key);
    return;
  }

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
