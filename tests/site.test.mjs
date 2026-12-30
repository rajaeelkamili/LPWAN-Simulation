import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import * as model from '../site/model.js';
import { DEFAULTS, percents, readAddress, writeAddress } from '../site/state.js';

const reference = JSON.parse(readFileSync(new URL('./reference.json', import.meta.url), 'utf8'));
const close = (a, b, gap = 1e-9) => assert.ok(Math.abs(a - b) <= gap, `${a} au lieu de ${b}`);

test('le site calcule comme Python', () => {
  for (const [env, losses] of Object.entries(reference.loss_db)) losses.forEach((loss, i) => close(model.pathLoss(reference.km[i], env), loss));
  for (const [sf, mode] of Object.entries(reference.modes)) {
    close(model.airtime(+sf), mode.airtime_s);
    assert.equal(model.mostPerHour(+sf), mode.per_hour);
    [1, 24, 144, 1440].forEach((count, i) => close(model.batteryYears(+sf, count), mode.battery[i]));
    for (const env of Object.keys(mode.heard)) {
      mode.heard[env].forEach((chance, i) => close(model.heard(reference.km[i], +sf, env), chance));
      close(model.range(+sf, env), mode.range_km[env], 1e-6);
    }
  }
});

test('chaque message a le même sort qu’en Python', () => {
  for (const { sf, times, senders, channels, power, fate } of reference.experiments) {
    const fates = model.settle(times.map((time, i) => ({ time, sender: senders[i], channel: channels[i] })), power, sf);
    assert.deepEqual(fates, fate);
    assert.equal(new Set(fate.flat()).size, 3, 'l’expérience doit montrer les trois sorts');
  }
});

const random = model.seeded(1), shade = () => Array.from({ length: 5 }, () => model.gauss(random));
const nodes = Array.from({ length: 200 }, () => ({ x: random() * 10, y: random() * 10, shade: shade() }));
const settings = { sf: 9, perHour: 20, channels: 3, env: 'suburban' }, centre = [{ x: 5, y: 5 }];

test('une heure de réseau tient ses comptes', () => {
  const run = model.hour(nodes, [...centre, { x: 1, y: 1 }], settings);
  assert.equal(run.count.ok + run.count.far + run.count.hit, run.total);
  close(run.total / 4000, 1, .05);
  for (const event of run.events) if (event.fate === 'ok') assert.equal(event.fates[event.mast], 'ok');
  assert.deepEqual(model.hour(nodes, centre, settings).count, model.hour(nodes, centre, settings).count);
});

test('la limite de temps d’antenne est respectée', () => {
  close(model.hour(nodes, centre, { ...settings, sf: 12, perHour: 120 }).total / 200 / 27.3, 1, .05);
});

test('plus de portes ou de pigeonniers aident', () => {
  const share = (masts, extra) => { const run = model.hour(nodes, masts, { ...settings, ...extra }); return run.count.ok / run.total; };
  assert.ok(share(centre, { sf: 12, channels: 8 }) > share(centre, { sf: 12, channels: 1 }) + .1);
  assert.ok(share([...centre, { x: 1, y: 1 }, { x: 9, y: 9 }], {}) > share(centre, {}));
});

test('les trois parts font toujours 100', () => {
  for (const count of [{ ok: 1, far: 1, hit: 1 }, { ok: 995, far: 4, hit: 1 }, { ok: 0, far: 7, hit: 0 }, { ok: 333, far: 333, hit: 334 }]) {
    const parts = percents(count);
    assert.equal(parts.ok + parts.far + parts.hit, 100);
  }
});

test('l’adresse garde la scène, et une adresse abîmée ne casse rien', () => {
  const scene = { sf: 12, rate: 60, count: 200, ports: 8, env: 'rural', masts: [{ u: .25, v: .5 }, { u: .8, v: .1 }] };
  assert.deepEqual(readAddress(writeAddress(scene)), scene);
  for (const bad of ['', '#', '#sf=99&rate=x&count=-4&ports=2&env=lune&nids=a-b,300-5', '#nids=1-1,2-2,3-3,4-4,5-5,6-6,7-7']) {
    const read = readAddress(bad);
    assert.ok([7, 9, 12].includes(read.sf) && read.masts.length >= 1 && read.masts.length <= 5 && Object.keys(read).length === 6);
  }
  assert.deepEqual(readAddress(''), DEFAULTS());
});
