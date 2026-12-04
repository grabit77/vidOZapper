// zapping_pozzo.js -- script per FFglitch / ffedit
//
// Trasforma i motion vector FORWARD di ogni frame in un flusso radiale
// che parte dal centro (punto di fuga) e spinge i macroblocchi verso
// l'esterno. Su una catena continua di P-frame (nessun I-frame), il
// risultato da' la sensazione di cadere/avanzare dentro un tunnel.
//
// ATTENZIONE: il parser `-sp` di ffedit 0.10.x accetta SOLO numeri interi
// (niente decimali). Per questo il programma Python passa i valori float
// moltiplicati per 100/1000 e qui li si riporta alla scala reale.
//
// Parametri (tutti interi, opzionali):
//   radial_x100        spinta radiale in px/frame * 100      (default 900 = 9.0)
//   drift_x100         spinta in avanti * 100               (default 250 = 2.5)
//   mix_x100           percentuale di glitch sui MV * 100   (default 100 = 100%)
//                      0 = MV originali intatti, 100 = effetto pieno
//   direction          1 = avanti, -1 = indietro            (default 1)
//   center_x_pct       punto di fuga X, 0..100              (default 50)
//   center_y_pct       punto di fuga Y, 0..100              (default 50)
//   carry_x100         quantita' di MV originale * 100      (default 20 = 0.20)
//   drag_x100          scia temporale * 100                 (default 45 = 0.45)
//   drag_decay_x100    decadimento scia * 100               (default 82 = 0.82)
//   power_x100         curva di profondita' * 100           (default 100 = 1.00)
//   wobble_x100        oscillazione centro * 100            (default 0)
//   wobble_speed_x1000 velocita' oscillazione * 1000        (default 50 = 0.05)
//   max_mv             clamp di sicurezza (int)             (default 48)
//   reset_every        reset scia ogni N frame, 0 = mai      (default 0)

var cfg = {
  radial: 9.0,
  drift: 2.5,
  mix: 1.0,
  direction: 1,
  center_x: 0.5,
  center_y: 0.5,
  carry: 0.20,
  drag: 0.45,
  drag_decay: 0.82,
  power: 1.0,
  wobble: 0.0,
  wobble_speed: 0.05,
  max_mv: 48,
  reset_every: 0,
};

var frame_num = 0;
var acc = null;
var acc_w = 0;
var acc_h = 0;

function clamp(v, lo, hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

function n(v, fallback) {
  var x = Number(v);
  return isFinite(x) ? x : fallback;
}

function scaled(params, key, div, fallback) {
  if (params && Object.prototype.hasOwnProperty.call(params, key))
    return n(params[key], fallback) / div;
  return fallback;
}

export function setup(args) {
  args.features = ["mv"];
  var p = args.params || {};

  cfg.radial       = scaled(p, "radial_x100",       100,  cfg.radial);
  cfg.drift        = scaled(p, "drift_x100",        100,  cfg.drift);
  cfg.mix          = scaled(p, "mix_x100",          100,  cfg.mix);
  cfg.direction    = n(p.direction, cfg.direction);
  cfg.center_x     = scaled(p, "center_x_pct",      100,  cfg.center_x);
  cfg.center_y     = scaled(p, "center_y_pct",      100,  cfg.center_y);
  cfg.carry        = scaled(p, "carry_x100",        100,  cfg.carry);
  cfg.drag         = scaled(p, "drag_x100",         100,  cfg.drag);
  cfg.drag_decay   = scaled(p, "drag_decay_x100",   100,  cfg.drag_decay);
  cfg.power        = scaled(p, "power_x100",        100,  cfg.power);
  cfg.wobble       = scaled(p, "wobble_x100",       100,  cfg.wobble);
  cfg.wobble_speed = scaled(p, "wobble_speed_x1000",1000, cfg.wobble_speed);
  cfg.max_mv       = n(p.max_mv, cfg.max_mv);
  cfg.reset_every  = n(p.reset_every, cfg.reset_every);

  if (cfg.direction >= 0) cfg.direction = 1; else cfg.direction = -1;
  if (cfg.power <= 0) cfg.power = 1.0;
  if (cfg.reset_every < 0) cfg.reset_every = 0;
  cfg.mix = clamp(cfg.mix, 0, 1);

  print("[zapping_pozzo] radial=" + cfg.radial +
        " drift=" + cfg.drift +
        " mix=" + cfg.mix +
        " direction=" + cfg.direction +
        " center=" + cfg.center_x + "," + cfg.center_y +
        " carry=" + cfg.carry + " drag=" + cfg.drag);
}

export function glitch_frame(frame, stream) {
  var fwd_mvs = frame.mv?.forward;
  if (!fwd_mvs) {
    frame_num++;
    return;
  }

  var w = fwd_mvs.width;
  var h = fwd_mvs.height;
  if (!w || !h) {
    frame_num++;
    return;
  }

  frame.mv.overflow = "truncate";

  if (cfg.reset_every > 0 && frame_num > 0 && (frame_num % cfg.reset_every) === 0)
    acc = null;

  if (!acc || acc_w !== w || acc_h !== h) {
    acc = new MV2DArray(w, h);
    acc_w = w;
    acc_h = h;
  }

  var wob = cfg.wobble;
  var phase = frame_num * cfg.wobble_speed;
  var cx = (cfg.center_x + wob * Math.sin(phase)) * (w - 1);
  var cy = (cfg.center_y + wob * Math.sin(phase * 0.73 + 1.7)) * (h - 1);

  // raggio di normalizzazione (meta' diagonale della griglia di macroblocchi)
  var denom = Math.sqrt((w * 0.5) * (w * 0.5) + (h * 0.5) * (h * 0.5)) || 1;

  var drag = clamp(cfg.drag, 0, 0.98);
  var carry = clamp(cfg.carry, 0, 2.0);
  var dir = cfg.direction;

  fwd_mvs.forEach(function (mv, y, x) {
    // macroblocco intra: non ha un motion vector da deformare
    if (!mv) return;

    var dx = x - cx;
    var dy = y - cy;
    var dist = Math.sqrt(dx * dx + dy * dy);
    var inv = dist > 0.0001 ? 1 / dist : 0;

    var edge = dist / denom;
    var k = Math.pow(clamp(edge, 0, 2), cfg.power);

    // spinta radiale verso l'esterno + drift in avanti (piu' forte al centro)
    var radial_part = cfg.radial * k;
    var drift_part = cfg.drift * (1 - clamp(edge, 0, 1));
    var tx = (dx * inv) * (radial_part + drift_part);
    var ty = (dy * inv) * (radial_part + drift_part);

    // motion vector originale del blocco
    var orig_x = mv[0];
    var orig_y = mv[1];

    // trascinamento dei MV reali
    var ox = orig_x * carry;
    var oy = orig_y * carry;

    // scia temporale
    var ax = acc[y][x][0] * drag;
    var ay = acc[y][x][1] * drag;

    // effetto pieno: radiale + trascinamento + scia
    var full_x = tx * dir + ox + ax;
    var full_y = ty * dir + oy + ay;

    // mix: 0 = MV originali intatti, 1 = effetto pieno
    var vx = orig_x + (full_x - orig_x) * cfg.mix;
    var vy = orig_y + (full_y - orig_y) * cfg.mix;

    vx = clamp(vx, -cfg.max_mv, cfg.max_mv);
    vy = clamp(vy, -cfg.max_mv, cfg.max_mv);

    mv[0] = Math.round(vx);
    mv[1] = Math.round(vy);

    acc[y][x][0] = vx * (1 - cfg.drag_decay) + acc[y][x][0] * cfg.drag_decay;
    acc[y][x][1] = vy * (1 - cfg.drag_decay) + acc[y][x][1] * cfg.drag_decay;
  });

  frame_num++;
}
