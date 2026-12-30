// Les dessins : trois oiseaux, la campagne, les capteurs et les pigeonniers.
import { seeded } from './model.js';

const TAU = Math.PI * 2, INK = '#23301a';
const oval = (c, colour, x, y, rx, ry = rx, turn = 0) => { c.fillStyle = colour; c.beginPath(); c.ellipse(x, y, rx, ry, turn, 0, TAU); c.fill(); };
const poly = (c, colour, ...points) => { c.fillStyle = colour; c.beginPath(); points.forEach(([x, y]) => c.lineTo(x, y)); c.closePath(); c.fill(); };

/** Un oiseau vu du dessus, tourné vers `angle`. `beat` fait battre les ailes. */
export function drawBird(c, sf, x, y, angle, beat, size = 1) {
  const open = .55 + .45 * Math.sin(beat);
  const wings = (span, back, colour) => {
    c.fillStyle = colour;
    for (const side of [-1, 1]) { c.beginPath(); c.moveTo(6, 0); c.quadraticCurveTo(4, side * span * open * .6, -back, side * span * open); c.quadraticCurveTo(-5, side * span * open * .45, -7, 0); c.fill(); }
  };
  c.save(); c.translate(x, y); c.rotate(angle); c.scale(size, size);
  if (sf === 7) {
    wings(17, 12, '#1b2a5b'); poly(c, '#1b2a5b', [-6, 0], [-19, -6], [-12, 0], [-19, 6]); oval(c, '#1b2a5b', 0, 0, 9, 3.4); oval(c, '#d9482b', 7, 0, 2.6);
  } else if (sf === 9) {
    poly(c, '#c9d1da', [-7, 0], [-18, -6], [-18, 6]); wings(20, 7, '#fff'); wings(11, 5, '#9aa7b5'); oval(c, '#e9edf2', 0, 0, 11, 5); oval(c, '#4a5a6b', 10, 0, 4); poly(c, '#f08c1a', [13, -1.6], [18, 0], [13, 1.6]);
  } else {
    c.strokeStyle = '#d9361e'; c.lineWidth = 2; c.beginPath(); for (const side of [-2, 2]) { c.moveTo(-10, side); c.lineTo(-29, side); } c.stroke();
    wings(33, 13, '#111'); wings(24, 8, '#fff'); oval(c, '#fff', 0, 0, 14, 5.5); c.fillRect(10, -2, 13, 4); oval(c, '#fff', 24, 0, 4); poly(c, '#d9361e', [26, -2], [42, 0], [26, 2]);
  }
  c.restore();
}

const FIELDS = ['#8dbb4a', '#a8cc52', '#6fa23f', '#f0c63e', '#e6b033', '#c98f4a', '#b7d66a', '#7fb04b'];
/** Les champs et l'oued, dessinés une seule fois. Plus il y a d'obstacles, plus les parcelles sont petites et bâties. */
export function drawLand(c, width, height, env) {
  const random = seeded(4), built = { rural: 0, suburban: .06, urban: .55 }[env], grain = { rural: .62, suburban: 1, urban: .8 }[env];
  c.fillStyle = FIELDS[0]; c.fillRect(0, 0, width, height);
  c.save(); c.translate(width / 2, height / 2); c.rotate(-.14); const reach = Math.hypot(width, height) * .6;
  for (let y = -reach; y < reach;) {
    const deep = (58 + random() * 60) * grain;
    for (let x = -reach - random() * 90; x < reach;) {
      const wide = (80 + random() * 150) * grain, kind = random();
      c.save(); c.beginPath(); c.rect(x, y, wide, deep); c.clip();
      if (random() < built) {
        c.fillStyle = '#dccfae'; c.fillRect(x, y, wide, deep);
        for (let a = 5; a < wide; a += 27) for (let b = 5; b < deep; b += 25) { const tint = random(); c.fillStyle = '#0002'; c.fillRect(x + a + 3, y + b + 3, 20, 17); c.fillStyle = tint < .5 ? '#fff' : tint < .8 ? '#f3dcc0' : '#d98d63'; c.fillRect(x + a, y + b, 20, 17); }
      } else {
        c.fillStyle = FIELDS[Math.floor(random() * FIELDS.length)]; c.fillRect(x, y, wide, deep);
        if (kind < .45) { c.strokeStyle = '#0000001c'; c.lineWidth = 2; c.beginPath(); for (let a = -deep; a < wide; a += 9) { c.moveTo(x + a, y); c.lineTo(x + a + deep * .1, y + deep); } c.stroke(); }
        else if (kind < .62) for (let a = 12; a < wide; a += 20) for (let b = 12; b < deep; b += 20) { oval(c, '#0002', x + a + 3, y + b + 4, 7, 5); oval(c, '#4e7d34', x + a, y + b, 6.5); }
      }
      c.restore(); c.strokeStyle = '#5d7f35'; c.lineWidth = 2; c.strokeRect(x, y, wide, deep); x += wide;
    }
    y += deep;
  }
  c.restore(); c.lineCap = 'round';
  for (const [thick, colour] of [[30, '#dfe9b0'], [21, '#4aa3c7'], [5, '#8fd0e6']]) {
    c.strokeStyle = colour; c.lineWidth = thick; c.beginPath(); c.moveTo(-20, height * .78);
    c.bezierCurveTo(width * .25, height * .42, width * .34, height * 1.02, width * .62, height * .72); c.bezierCurveTo(width * .8, height * .52, width * .84, height * .2, width + 20, height * .26); c.stroke();
  }
}

/** Un capteur : maison, serre, vache ou puits. Un point rouge quand rien n'arrive jamais de lui. */
export function drawSensor(c, { x, y, kind, mute }, size, chosen) {
  c.save(); c.translate(x, y); c.scale(size, size);
  if (chosen) { c.strokeStyle = '#fff'; c.lineWidth = 5; c.beginPath(); c.arc(0, -6, 25, 0, TAU); c.stroke(); c.strokeStyle = INK; c.lineWidth = 2.5; c.stroke(); }
  oval(c, '#0003', 3, 3, 15, 6);
  if (kind === 0) { c.fillStyle = '#fff'; c.fillRect(-11, -14, 22, 16); c.fillStyle = '#d8cdb8'; c.fillRect(5, -14, 6, 16); c.fillStyle = '#c8321f'; c.fillRect(-13, -18, 26, 5); c.fillStyle = '#2b6cb0'; c.fillRect(-5, -7, 6, 9); }
  else if (kind === 1) { c.fillStyle = '#e8f6fb'; c.beginPath(); c.moveTo(-17, 2); c.quadraticCurveTo(-17, -15, 0, -15); c.quadraticCurveTo(17, -15, 17, 2); c.fill(); c.strokeStyle = '#7fb8cc'; c.lineWidth = 1.6; c.beginPath(); for (const a of [-9, 0, 9]) { c.moveTo(a, 2); c.lineTo(a, -13); } c.stroke(); }
  else if (kind === 2) { oval(c, '#fff', 0, -6, 12, 7); oval(c, '#3a2a20', -3, -8, 5, 3); c.fillRect(-8, -2, 3, 6); c.fillRect(5, -2, 3, 6); oval(c, '#3a2a20', 13, -9, 4.5); }
  else { c.fillStyle = '#8a5a34'; c.fillRect(-9, -6, 18, 9); oval(c, '#4aa3c7', 0, -6, 9, 3.5); c.strokeStyle = '#5b3a20'; c.lineWidth = 2.5; c.beginPath(); c.moveTo(-8, -5); c.lineTo(-8, -20); c.lineTo(8, -20); c.lineTo(8, -5); c.stroke(); }
  if (mute) { oval(c, '#fff', 13, -20, 6.5); oval(c, '#c8321f', 13, -20, 5); }
  c.restore();
}

/** Un pigeonnier, avec une porte par canal. */
export function drawLoft(c, { x, y }, ports) {
  c.save(); c.translate(x, y); oval(c, '#0003', 5, 3, 27, 9);
  c.fillStyle = '#fff8e8'; c.beginPath(); c.moveTo(-19, 2); c.lineTo(-15, -50); c.lineTo(15, -50); c.lineTo(19, 2); c.quadraticCurveTo(0, 9, -19, 2); c.fill();
  poly(c, '#e3d5b4', [10, 4], [8, -50], [15, -50], [19, 2]); poly(c, '#c8321f', [-24, -48], [0, -76], [24, -48]);
  const rows = { 1: [1], 3: [1, 2], 8: [3, 2, 3] }[ports]; c.fillStyle = INK;
  rows.forEach((count, row) => { for (let i = 0; i < count; i++) { const a = -2 + (i - (count - 1) / 2) * 9, b = (ports === 8 ? -39 : -36) + row * 13; c.beginPath(); c.arc(a, b, 3.4, Math.PI, 0); c.rect(a - 3.4, b, 6.8, 3); c.fill(); } });
  c.restore();
}

/** L'arrivée : un cercle vert si le message est reçu, des plumes si deux oiseaux se bousculent. */
export function drawPuff(c, { x, y, ok }, age) {
  c.globalAlpha = 1 - age;
  if (ok) { c.strokeStyle = '#1f7a2e'; c.lineWidth = 4; c.beginPath(); c.arc(x, y, 12 + age * 22, 0, TAU); c.stroke(); }
  else for (let i = 0; i < 9; i++) { const turn = i * TAU / 9 + .3, far = 8 + age * 40; oval(c, i % 2 ? '#fff' : '#e08a00', x + Math.cos(turn) * far, y + Math.sin(turn) * far + age * age * 24, 7, 2.8, turn + age * 3); }
  c.globalAlpha = 1;
}
