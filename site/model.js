// Le modèle radio et réseau, identique à lpwan/*.py. tests/site.test.mjs compare les deux.
export const SENSITIVITY = { 7: -123, 8: -126, 9: -129, 10: -132, 11: -133, 12: -136 };
export const SHADOWING_DB = 6, CAPTURE_DB = 6, DUTY_CYCLE = .01, TX_DBM = 14;
const FREQ = 868, HIGH = 30, LOW = 1.5, FRAME_BYTES = 20, BANDWIDTH = 125000;

const symbol = sf => 2 ** sf / BANDWIDTH;
export function airtime(sf) {
  const slow = sf >= 11 ? 1 : 0, blocks = Math.ceil((8 * FRAME_BYTES - 4 * sf + 44) / (4 * (sf - 2 * slow)));
  return (8 + 4.25 + 8 + Math.max(0, blocks) * 5) * symbol(sf);
}

const logF = Math.log10(FREQ), logH = Math.log10(HIGH), node = (1.1 * logF - .7) * LOW - (1.56 * logF - .8);
const CLEARER = { urban: 0, suburban: 2 * Math.log10(FREQ / 28) ** 2 + 5.4, rural: 4.78 * logF ** 2 - 18.33 * logF + 40.94 };
/** Okumura-Hata, en dB. */
export const pathLoss = (km, env = 'suburban') => 69.55 + 26.16 * logF - 13.82 * logH - node + (44.9 - 6.55 * logH) * Math.log10(Math.max(km, .001)) - CLEARER[env];

const SERIES = [-1.26551223, 1.00002368, .37409196, .09678418, -.18628806, .27886807, -1.13520398, 1.48851587, -.82215223, .17087277];
function normalTail(z) {
  const x = z / Math.SQRT2, t = 1 / (1 + Math.abs(x) / 2), tail = t * Math.exp(-x * x + SERIES.reduce((sum, c, i) => sum + c * t ** i, 0)) / 2;
  return x >= 0 ? tail : 1 - tail;
}
/** Chance d'être entendu à cette distance, malgré les obstacles. */
export const heard = (km, sf, env) => normalTail((SENSITIVITY[sf] - TX_DBM + pathLoss(km, env)) / SHADOWING_DB);
export function range(sf, env, target = .9) {
  let low = .001, high = 200;
  for (let i = 0; i < 60; i++) { const middle = (low + high) / 2; if (heard(middle, sf, env) >= target) low = middle; else high = middle; }
  return low;
}

export const mostPerHour = sf => Math.floor(DUTY_CYCLE * 3600 / airtime(sf));
export const allowedPerHour = (sf, wanted) => Math.min(wanted, DUTY_CYCLE * 3600 / airtime(sf));

/** Durée de vie de deux piles AA, pour la radio seule. Hypothèses : voir lpwan/energy.py. */
export function batteryYears(sf, perDay) {
  const listen = 8 * (symbol(sf) + symbol(12)), send = airtime(sf);
  const perYear = (perDay * (44 * send + 11.5 * listen) + .0015 * (86400 - perDay * (send + listen))) * 365 / 3600 + .03 * 2500;
  return Math.min(2500 / perYear, 10);
}

export function seeded(seed) {
  return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
export const gauss = random => Math.sqrt(-2 * Math.log(1 - random())) * Math.cos(2 * Math.PI * random());

/** Le sort de chaque message à chaque antenne. Les messages sont rangés par heure ; power[capteur][antenne] est en dBm. */
export function settle(events, power, sf) {
  const limit = SENSITIVITY[sf], air = airtime(sf);
  return events.map((event, k) => {
    const rivals = [], meet = other => { if (other.channel === event.channel && other.sender !== event.sender) rivals.push(other.sender); };
    for (let j = k - 1; j >= 0 && event.time - events[j].time < air; j--) meet(events[j]);
    for (let j = k + 1; j < events.length && events[j].time - event.time < air; j++) meet(events[j]);
    return power[event.sender].map((mine, mast) => (mine < limit ? 'far' : rivals.every(r => power[r][mast] < limit || mine >= power[r][mast] + CAPTURE_DB) ? 'ok' : 'hit'));
  });
}

/** Une heure de réseau. Capteurs et antennes en km ; `shade` est l'effet des obstacles, propre à chaque trajet. */
export function hour(nodes, masts, { sf, perHour, channels, env }, seed = 5) {
  const random = seeded(seed), gap = 3600 / allowedPerHour(sf, perHour), events = [];
  const power = nodes.map(n => masts.map((m, j) => TX_DBM - pathLoss(Math.hypot(n.x - m.x, n.y - m.y), env) + SHADOWING_DB * n.shade[j]));
  nodes.forEach((_, sender) => { for (let time = -Math.log(1 - random()) * gap; time < 3600; time -= Math.log(1 - random()) * gap) events.push({ time, sender, channel: Math.floor(random() * channels) }); });
  events.sort((a, b) => a.time - b.time);
  const count = { ok: 0, far: 0, hit: 0 }, perNode = nodes.map(() => ({ ok: 0, far: 0, hit: 0 }));
  settle(events, power, sf).forEach((fates, k) => {
    const event = events[k], levels = power[event.sender];
    event.fates = fates; event.fate = fates.includes('ok') ? 'ok' : fates.includes('hit') ? 'hit' : 'far';
    // L'oiseau vole vers l'antenne qui l'a reçu, sinon vers celle qui l'entend le mieux.
    event.mast = levels.reduce((best, level, j) => ((fates[j] === 'ok') === (fates[best] === 'ok') ? level > levels[best] : fates[j] === 'ok') ? j : best, 0);
    count[event.fate]++; perNode[event.sender][event.fate]++;
  });
  return { events, power, count, perNode, total: events.length };
}
