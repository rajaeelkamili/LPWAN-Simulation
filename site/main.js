import { drawBird, drawLand, drawLoft, drawPuff, drawSensor } from './draw.js';
import { createListener, heardBy } from './listen.js';
import { batteryYears, gauss, hour, mostPerHour, range, seeded } from './model.js';
import { BIRDS, COUNT, MOST_MASTS, percents, RATES, readAddress, WIDTH_KM, writeAddress } from './state.js';

const $ = id => document.getElementById(id), calm = matchMedia('(prefers-reduced-motion: reduce)');
const NAMES = { 7: ['Hirondelle', 'vite, tout près', .9], 9: ['Pigeon', 'équilibré', 1.7], 12: ['Cigogne', 'lente, très loin', 3.4] };
const FRESH = [{ u: .17, v: .3 }, { u: .84, v: .72 }, { u: .18, v: .82 }, { u: .82, v: .2 }, { u: .5, v: .5 }];
const KINDS = ['Cette maison', 'Cette serre', 'Cette vache', 'Ce puits'], MOST_FLYING = 45, EDGE = 34;
const number = (value, digits = 1) => value.toLocaleString('fr-FR', { maximumFractionDigits: digits });
const plural = (n, word) => `${n} ${word}${n > 1 ? 's' : ''}`;

const random = seeded(11);
const EVERYONE = Array.from({ length: COUNT.max }, () => ({ u: random(), v: random(), kind: Math.floor(random() * 4), shade: Array.from({ length: MOST_MASTS }, () => gauss(random)) }));
let scene = readAddress(location.hash), size = { w: 0, h: 0 }, land = null, sensors = [], run = null;
let clock = 0, next = 0, flying = [], puffs = [], paused = calm.matches, last = 0, request = 0, chosen = null;
const listener = createListener($('score'));

const kmPerPixel = () => WIDTH_KM[scene.env] / Math.max(size.w, 760);
const place = ({ u, v }) => ({ x: EDGE + u * (size.w - 2 * EDGE), y: EDGE + v * (size.h - EDGE - 20) });

/* ---- Le calcul ---- */
function compute() {
  const km = kmPerPixel(), masts = scene.masts.map(place), inKm = ({ x, y }) => ({ x: x * km, y: y * km });
  sensors = EVERYONE.slice(0, scene.count).map(one => ({ ...one, ...place(one) }));
  run = hour(sensors.map(one => ({ ...inKm(one), shade: one.shade })), masts.map(inKm), { sf: scene.sf, perHour: scene.rate, channels: scene.ports, env: scene.env });
  sensors.forEach((one, i) => { const { ok, far, hit } = run.perNode[i]; one.mute = far > 0 && ok + hit === 0; });
  clock = paused ? 1800 : 0; next = run.events.filter(event => event.time < clock).length; flying = []; puffs = [];
  if (chosen !== null && chosen >= sensors.length) chosen = null;
  write(); layLofts(); draw(0);
  history.replaceState(null, '', writeAddress(scene));
}

function advice(parts, limit) {
  const mute = sensors.filter(one => one.mute).length;
  if (scene.rate > limit) return `La loi limite le temps d’antenne : avec cet oiseau, chaque capteur envoie ${limit} messages par heure au plus, au lieu de ${scene.rate}.`;
  if (parts.ok >= 95) return 'Presque tout passe. Essayez avec plus de messages.';
  if (parts.far >= parts.hit) return `${mute ? `${plural(mute, 'capteur')} trop loin pour être entendu${mute > 1 ? 's' : ''}. ` : 'Beaucoup de capteurs sont en limite de portée. '}${scene.sf < 12 ? 'Déplacez un pigeonnier, ou changez d’oiseau.' : 'Déplacez un pigeonnier, ou ajoutez-en un.'}`;
  return `Les oiseaux se bousculent à l’entrée. ${scene.ports < 8 ? 'Ajoutez des portes, ou prenez' : 'Envoyez moins de messages, ou prenez'} un oiseau plus rapide.`;
}

function write() {
  const parts = percents(run.count), limit = mostPerHour(scene.sf), years = batteryYears(scene.sf, 24 * Math.min(scene.rate, limit));
  $('result').innerHTML = `<b>${parts.ok}</b> message${parts.ok > 1 ? 's' : ''} sur 100 ${parts.ok > 1 ? 'arrivent' : 'arrive'}`;
  $('advice').textContent = advice(parts, limit);
  $('tally').innerHTML = [['--ok', parts.ok, 'arrivé'], ['--red', parts.far, 'trop loin'], ['--hit', parts.hit, 'bousculé']].map(([dot, n, word]) => `<li style="--dot:var(${dot})">${word === 'trop loin' ? `${n} ${word}` : plural(n, word)}</li>`).join('');
  $('rate-text').textContent = `${plural(scene.rate, 'message')}/heure`; $('count-text').textContent = `${scene.count} capteurs`;
  $('rate').setAttribute('aria-valuetext', `${plural(scene.rate, 'message')} par heure`);
  $('battery').textContent = `Avec cet oiseau, la radio d’un capteur tient ${years >= 10 ? '10 ans ou plus' : `environ ${number(years)} an${years >= 2 ? 's' : ''}`} sur deux piles AA.`;
  $('add').disabled = scene.masts.length >= MOST_MASTS; $('remove').disabled = scene.masts.length < 2;
  const width = 1 / kmPerPixel(), step = [1, 2, 5, 10].find(km => km * width >= 60) ?? 10;
  $('scale').style.width = `${step * width}px`; $('scale').textContent = `${step} km`;
  tell();
}

function tell() {
  $('note').hidden = chosen === null;
  if (chosen === null) return;
  const one = sensors[chosen], { ok, far, hit } = run.perNode[chosen], total = ok + far + hit, away = Math.min(...scene.masts.map(place).map(m => Math.hypot(m.x - one.x, m.y - one.y))) * kmPerPixel();
  $('note').textContent = `${KINDS[one.kind]}, à ${number(away)} km du pigeonnier : ${total ? `${plural(ok, 'message')} sur ${total} ${ok > 1 ? 'arrivent' : 'arrive'} dans l’heure` : 'aucun message envoyé dans l’heure'}.`;
}

/* ---- Le dessin ---- */
function draw(dt) {
  const canvas = $('scene'), ratio = Math.min(2, devicePixelRatio), c = canvas.getContext('2d'), small = size.w < 760, masts = scene.masts.map(place);
  c.setTransform(ratio, 0, 0, ratio, 0, 0); c.drawImage(land, 0, 0, size.w, size.h);
  const reach = range(scene.sf, scene.env) / kmPerPixel();
  for (const mast of masts) { c.beginPath(); c.arc(mast.x, mast.y, reach, 0, Math.PI * 2); c.fillStyle = '#ffffff2e'; c.fill(); c.strokeStyle = '#fff'; c.lineWidth = 3; c.lineCap = 'round'; c.setLineDash([3, 11]); c.stroke(); c.setLineDash([]); }
  const things = [...sensors.map((one, i) => ({ y: one.y, paint: () => drawSensor(c, one, small ? .68 : 1, i === chosen) })), ...masts.map(mast => ({ y: mast.y, paint: () => drawLoft(c, mast, scene.ports) }))];
  things.sort((a, b) => a.y - b.y).forEach(thing => thing.paint());

  clock += dt * 60;     // une seconde à l'écran vaut une minute simulée
  if (clock > 3600) { clock = 0; next = 0; }
  while (run.events[next]?.time < clock) { const event = run.events[next++]; if (flying.length < MOST_FLYING) flying.push({ event, age: 0, beat: Math.random() * 6 }); }
  const [, , seconds] = NAMES[scene.sf], tempo = { 7: 21, 9: 12, 12: 6.5 }[scene.sf], scale = small ? .62 : 1;
  flying = flying.filter(bird => {
    const from = sensors[bird.event.sender], to = masts[bird.event.mast], lost = bird.event.fate === 'far', end = lost ? .62 : 1;
    bird.age += dt / seconds; bird.beat += dt * tempo;
    const at = Math.min(bird.age, end), dx = to.x - from.x, dy = to.y - 34 - (from.y - 12), arc = -Math.min(46, Math.hypot(dx, dy) * .2);
    const x = from.x + dx * at, y = from.y - 12 + dy * at + Math.sin(at * Math.PI) * arc, angle = Math.atan2(dy + Math.cos(at * Math.PI) * arc * Math.PI, dx);
    if (bird.age <= end) { drawBird(c, scene.sf, x, y, angle, bird.beat, scale); return true; }
    if (!lost) { puffs.push({ x: to.x, y: to.y - 34, ok: bird.event.fate === 'ok', age: 0 }); return false; }
    const fall = (bird.age - end) / .35;
    if (fall >= 1) return false;
    c.globalAlpha = 1 - fall; drawBird(c, scene.sf, x, y + fall * 26, angle + fall * 2, bird.beat, scale * (1 - fall * .3)); c.globalAlpha = 1;
    return true;
  });
  puffs = puffs.filter(puff => { puff.age += dt * 1.5; if (puff.age >= 1) return false; drawPuff(c, puff, puff.age); return true; });
}
function frame(now) { const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; draw(dt); if (!paused && !$('listen').open) request = requestAnimationFrame(frame); }
function play() { cancelAnimationFrame(request); last = performance.now(); if (!paused) request = requestAnimationFrame(frame); $('pause').textContent = paused ? 'Faire voler' : 'Pause'; }

function fit() {
  const box = $('land').getBoundingClientRect(), ratio = Math.min(2, devicePixelRatio), canvas = $('scene');
  if (!box.width || !box.height) return;
  size = { w: box.width, h: box.height };
  land = document.createElement('canvas');
  for (const one of [canvas, land]) { one.width = Math.round(size.w * ratio); one.height = Math.round(size.h * ratio); }
  const c = land.getContext('2d'); c.scale(ratio, ratio); drawLand(c, size.w, size.h, scene.env);
  compute(); play();
}

/* ---- Les pigeonniers : à la souris, au doigt ou au clavier ---- */
function layLofts() {
  const box = $('lofts');
  while (box.children.length > scene.masts.length) box.lastChild.remove();
  while (box.children.length < scene.masts.length) box.append(loftButton(box.children.length));
  scene.masts.forEach((mast, i) => { const { x, y } = place(mast); Object.assign(box.children[i].style, { left: `${x}px`, top: `${y}px` }); box.children[i].classList.toggle('low', y < 130); });
}
function loftButton(index) {
  const button = document.createElement('button'); let grip = null, moved = false;
  button.type = 'button'; button.innerHTML = '<span>Écouter</span>';
  button.setAttribute('aria-label', `Pigeonnier ${index + 1}. Entrée pour écouter, flèches pour déplacer.`);
  const clamp = value => Math.max(0, Math.min(1, value));
  const move = (u, v) => { scene.masts[index] = { u: clamp(u), v: clamp(v) }; layLofts(); };
  button.onpointerdown = event => { const { x, y } = place(scene.masts[index]); grip = { x: event.clientX - x, y: event.clientY - y, fromX: event.clientX, fromY: event.clientY }; moved = false; button.setPointerCapture(event.pointerId); };
  button.onpointermove = event => {
    if (!grip || (!moved && Math.hypot(event.clientX - grip.fromX, event.clientY - grip.fromY) < 5)) return;
    moved = true; move((event.clientX - grip.x - EDGE) / (size.w - 2 * EDGE), (event.clientY - grip.y - EDGE) / (size.h - EDGE - 20));
    if (paused) draw(0);
  };
  button.onpointerup = button.onpointercancel = () => { grip = null; if (moved) compute(); };
  button.onclick = () => { if (moved) moved = false; else listen(index); };
  button.onkeydown = event => {
    const [du, dv] = { ArrowLeft: [-.03, 0], ArrowRight: [.03, 0], ArrowUp: [0, -.05], ArrowDown: [0, .05] }[event.key] ?? [];
    if (du === undefined) return;
    event.preventDefault(); moved = false; const { u, v } = scene.masts[index]; move(u + du, v + dv); compute();
  };
  return button;
}

function listen(index) {
  const signal = heardBy(run, index, scene.sf), lost = signal.events.filter(event => !event.ok).length;
  $('listen-title').textContent = `Ce qu’entend le pigeonnier ${index + 1}`;
  $('listen-text').textContent = `Un message LoRa est un sifflement qui monte, plusieurs fois de suite. Ici, ${plural(signal.events.length, 'message')} assez fort${signal.events.length > 1 ? 's' : ''} en une heure, dont ${lost} brouillé${lost > 1 ? 's' : ''}. ${signal.speed > 1.1 ? `Le temps passe ${number(signal.speed, 0)} fois plus vite.` : 'C’est le temps réel.'}`;
  $('score').setAttribute('aria-label', $('listen-text').textContent);
  $('sound').textContent = 'Écouter'; $('sound').setAttribute('aria-pressed', 'false');
  $('listen').showModal(); listener.open(signal, scene.ports, clock);
}
$('listen').addEventListener('close', () => { listener.close(); play(); });
$('close').onclick = () => $('listen').close();
$('sound').onclick = () => { const on = listener.toggleSound(); $('sound').textContent = on ? 'Couper le son' : 'Écouter'; $('sound').setAttribute('aria-pressed', on); };

/* ---- Les réglages ---- */
$('birds').insertAdjacentHTML('beforeend', BIRDS.map(sf => `<label><input type="radio" name="sf" value="${sf}"><canvas width="104" height="80"></canvas><span>${NAMES[sf][0]}<small>SF${sf}, ${NAMES[sf][1]}</small></span></label>`).join(''));
$('birds').querySelectorAll('canvas').forEach((canvas, i) => drawBird(canvas.getContext('2d'), BIRDS[i], i === 2 ? 42 : 52, 40, 0, 1.2, i === 2 ? 1.05 : 1.5));
Object.assign($('count'), COUNT);
function showSettings() {
  $('birds').querySelector(`[value="${scene.sf}"]`).checked = true;
  $('rate').value = RATES.indexOf(scene.rate); $('count').value = scene.count; $('ports').value = scene.ports; $('env').value = scene.env;
}
$('controls').addEventListener('submit', event => event.preventDefault());
$('controls').addEventListener('input', ({ target }) => {
  if (target.name === 'sf') scene.sf = +target.value;
  if (target.id === 'rate') scene.rate = RATES[+target.value];
  if (target.id === 'count' || target.id === 'ports') scene[target.id] = +target.value;
  if (target.id === 'env') { scene.env = target.value; fit(); } else compute();
});
$('add').onclick = () => {
  // La première place libre, assez loin des autres pigeonniers.
  const free = FRESH.reduce((best, spot) => { const gap = Math.min(...scene.masts.map(m => Math.hypot(m.u - spot.u, m.v - spot.v))); return gap > best.gap ? { spot, gap } : best; }, { gap: -1 }).spot;
  scene.masts.push({ ...free }); compute();
};
$('remove').onclick = () => { scene.masts.pop(); compute(); };
$('pause').onclick = () => { paused = !paused; play(); };
$('scene').onclick = event => {
  const near = sensors.map((one, i) => ({ i, far: Math.hypot(one.x - event.offsetX, one.y - 6 - event.offsetY) })).sort((a, b) => a.far - b.far)[0];
  chosen = near?.far < 26 ? near.i : null; tell(); if (paused) draw(0);
};
document.addEventListener('keydown', event => { if (event.key === 'Escape') { document.querySelector('details').open = false; chosen = null; tell(); } });
document.addEventListener('pointerdown', event => { const more = document.querySelector('details'); if (more.open && !more.contains(event.target)) more.open = false; });
addEventListener('hashchange', () => { scene = readAddress(location.hash); showSettings(); fit(); });
calm.addEventListener('change', () => { paused = calm.matches; play(); });
showSettings();
new ResizeObserver(fit).observe($('land'));
