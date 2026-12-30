// Derrière le pigeonnier : le signal que l'antenne reçoit, canal par canal.
import { airtime } from './model.js';

const NAMES = ['868,1', '868,3', '868,5', '867,1', '867,3', '867,5', '867,7', '867,9'], INK = '#23301a', RED = '#c8321f', SHOWN_S = 13;

/** Les messages assez forts pour cette antenne, et la vitesse qui en montre une dizaine à l'écran. */
export function heardBy(run, mast, sf) {
  const events = run.events.filter(event => event.fates[mast] !== 'far').map(event => ({ time: event.time, channel: event.channel, ok: event.fates[mast] === 'ok', level: run.power[event.sender][mast] }));
  const span = Math.min(600, Math.max(SHOWN_S, 10 * 3600 / Math.max(events.length, 1), 0));
  return { events, span, speed: span / SHOWN_S, length: airtime(sf) };
}

export function createListener(canvas) {
  let signal = null, ports = 1, clock = 0, last = 0, request = 0, audio = null, next = 0;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  function sing({ channel, ok }) {
    const start = audio.currentTime, long = Math.min(1.4, Math.max(.14, signal.length)), sweeps = Math.max(3, Math.round(long / .13)), base = 380 * 2 ** (channel / 6);
    const tone = audio.createOscillator(), volume = audio.createGain();
    tone.type = ok ? 'sine' : 'sawtooth';
    for (let i = 0; i < sweeps; i++) { tone.frequency.setValueAtTime(base * (ok ? 1 : .93), start + i * long / sweeps); tone.frequency.exponentialRampToValueAtTime(base * 1.5, start + (i + .96) * long / sweeps); }
    volume.gain.setValueAtTime(0, start); volume.gain.linearRampToValueAtTime(ok ? .06 : .025, start + .01); volume.gain.setValueAtTime(ok ? .06 : .025, start + long - .02); volume.gain.linearRampToValueAtTime(0, start + long);
    tone.connect(volume).connect(audio.destination); tone.start(start); tone.stop(start + long);
  }

  function chirps(c, x, y, wide, high, { ok, level, time }) {
    const count = Math.max(3, Math.min(18, Math.round(wide / 10))), step = wide / count;
    c.strokeStyle = ok ? INK : RED; c.lineWidth = Math.max(1.6, Math.min(5.5, 1.6 + (level + 130) / 9)); c.beginPath();
    for (let i = 0; i < count; i++) {
      // Les premiers sifflements, tous pareils, annoncent le message ; les suivants, décalés, portent les données.
      const shift = i < count * .4 ? 0 : (time * 997 * (i + 1)) % .9;
      c.moveTo(x + i * step, y + high * (1 - shift)); c.lineTo(x + (i + 1 - shift) * step, y);
      if (shift) { c.moveTo(x + (i + 1 - shift) * step, y + high); c.lineTo(x + (i + 1) * step, y + high * (1 - shift)); }
    }
    c.stroke();
  }

  function frame(now) {
    const step = Math.min(.06, (now - last) / 1000 || 0); last = now;
    if (!calm.matches) clock = (clock + step * signal.speed) % 3600;
    if (next && signal.events[next - 1]?.time > clock) next = 0;
    while (signal.events[next]?.time < clock) { const event = signal.events[next++]; if (audio && clock - event.time < signal.speed * .3) sing(event); }
    const ratio = Math.min(2, devicePixelRatio), wide = canvas.clientWidth, high = canvas.clientHeight, c = canvas.getContext('2d');
    if (canvas.width !== Math.round(wide * ratio) || canvas.height !== Math.round(high * ratio)) { canvas.width = Math.round(wide * ratio); canvas.height = Math.round(high * ratio); }
    c.setTransform(ratio, 0, 0, ratio, 0, 0); c.clearRect(0, 0, wide, high);
    const edge = wide - 92, band = high / ports, tall = band * .72, scale = edge / signal.span;
    c.font = '700 17px Baloo, sans-serif'; c.textBaseline = 'middle';
    for (let k = 0; k < ports; k++) {
      c.strokeStyle = '#23301a40'; c.lineWidth = 1; c.beginPath(); for (let i = 0; i < 5; i++) { const y = (k + .14 + i * .18) * band; c.moveTo(0, y); c.lineTo(edge, y); } c.stroke();
      c.fillStyle = INK; c.fillText(`${NAMES[k]} MHz`, edge + 12, (k + .5) * band);
    }
    for (let k = next - 1; k >= 0 && signal.events[k].time > clock - signal.span - signal.length; k--) {
      const event = signal.events[k], x = edge - (clock - event.time) * scale, full = Math.max(18, signal.length * scale), y = event.channel * band + band * .14;
      c.save(); c.beginPath(); c.rect(x, y - 4, Math.min(full, edge - x), tall + 8); c.clip();
      if (!event.ok) { c.fillStyle = '#c8321f22'; c.fillRect(x, y, full, tall); }
      chirps(c, x, y, full, tall, event); c.restore();
    }
    c.fillStyle = INK; c.fillRect(edge, 0, 5, high);
    if (!calm.matches) request = requestAnimationFrame(frame);
  }

  return {
    open(nextSignal, count, from) { signal = nextSignal; ports = count; clock = Math.max(from, signal.span * .9) % 3600; next = signal.events.filter(event => event.time < clock).length; last = performance.now(); cancelAnimationFrame(request); request = requestAnimationFrame(frame); },
    close() { cancelAnimationFrame(request); audio?.close(); audio = null; },
    toggleSound() { if (audio) { audio.close(); audio = null; } else audio = new AudioContext(); return Boolean(audio); },
  };
}
