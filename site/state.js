// Les réglages de la scène, et l'adresse qui permet de la partager.
export const RATES = [1, 6, 20, 60, 120], PORTS = [1, 3, 8], BIRDS = [7, 9, 12], MOST_MASTS = 5;
export const COUNT = { min: 20, max: 240, step: 10 };
/** Largeur de la campagne affichée : la portée change beaucoup avec les obstacles. */
export const WIDTH_KM = { rural: 50, suburban: 16, urban: 9 };
export const DEFAULTS = () => ({ sf: 9, rate: 6, count: 120, ports: 3, env: 'suburban', masts: [{ u: .5, v: .5 }] });

export function readAddress(hash) {
  const given = new URLSearchParams(hash.replace('#', '')), scene = DEFAULTS();
  const pick = (name, allowed) => { const value = Number(given.get(name)); if (given.has(name) && allowed.includes(value)) scene[name] = value; };
  pick('sf', BIRDS); pick('rate', RATES); pick('ports', PORTS);
  const count = Number(given.get('count'));
  if (count >= COUNT.min && count <= COUNT.max) scene.count = Math.round(count / COUNT.step) * COUNT.step;
  if (given.get('env') in WIDTH_KM) scene.env = given.get('env');
  const masts = (given.get('nids') ?? '').split(',').map(pair => pair.match(/^(\d{1,3})-(\d{1,3})$/)).filter(pair => pair && +pair[1] <= 100 && +pair[2] <= 100).map(([, u, v]) => ({ u: u / 100, v: v / 100 }));
  if (masts.length) scene.masts = masts.slice(0, MOST_MASTS);
  return scene;
}
export const writeAddress = ({ sf, rate, count, ports, env, masts }) => `#sf=${sf}&rate=${rate}&count=${count}&ports=${ports}&env=${env}&nids=${masts.map(({ u, v }) => `${Math.round(u * 100)}-${Math.round(v * 100)}`).join(',')}`;

/** Trois parts entières dont la somme fait 100. */
export function percents(count) {
  const total = count.ok + count.far + count.hit || 1, parts = Object.entries(count).map(([name, n]) => ({ name, exact: 100 * n / total }));
  const left = 100 - parts.reduce((sum, part) => sum + Math.floor(part.exact), 0);
  parts.sort((a, b) => b.exact % 1 - a.exact % 1);
  return Object.fromEntries(parts.map((part, i) => [part.name, Math.floor(part.exact) + (i < left ? 1 : 0)]));
}
