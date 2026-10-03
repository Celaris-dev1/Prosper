// Customisation knobs. A template ships `config.json`; the page may override any knob with ?knob=value, and the
// pack manifest (pack.json -> knobs) declares the allowed names, types and ranges. Unknown or invalid values are
// ignored (with a console warning), never trusted.
import { store } from './util.js';

export function defineKnobs(defaults, schema = {}) {
  const out = { ...defaults };
  let query = {};
  try { query = Object.fromEntries(new URLSearchParams(location.search)); } catch { /* not in a page */ }
  const saved = store.get('prosper.knobs.' + (defaults.id || 'game'), {}) || {};
  for (const [name, def] of Object.entries(defaults)) {
    for (const src of [saved, query]) {
      if (!(name in src)) continue;
      const v = coerce(src[name], def, schema[name]);
      if (v === undefined) console.warn(`[config] ignored ${name}=${src[name]}`);
      else out[name] = v;
    }
  }
  return Object.freeze(out);
}

function coerce(raw, def, rule = {}) {
  let v = raw;
  if (typeof def === 'number') {
    v = Number(raw);
    if (!Number.isFinite(v)) return undefined;
    if (rule.min !== undefined && v < rule.min) return undefined;
    if (rule.max !== undefined && v > rule.max) return undefined;
    if (rule.int && !Number.isInteger(v)) return undefined;
  } else if (typeof def === 'boolean') {
    if (raw === true || raw === 'true' || raw === '1') v = true;
    else if (raw === false || raw === 'false' || raw === '0') v = false;
    else return undefined;
  } else {
    v = String(raw);
    if (rule.choices && !rule.choices.includes(v)) return undefined;
    if (/^#?[0-9a-f]{3,8}$/i.test(String(def)) && !/^#[0-9a-f]{3,8}$/i.test(v)) return undefined;   // colours stay colours
    if (v.length > 64) return undefined;
  }
  return v;
}

// Difficulty presets every template understands; `scale('enemyHealth')` etc. keep balance in one place.
export const DIFFICULTY = {
  easy: { enemyHealth: 0.7, enemyDamage: 0.6, enemySpeed: 0.85, spawn: 0.8, score: 0.8 },
  normal: { enemyHealth: 1, enemyDamage: 1, enemySpeed: 1, spawn: 1, score: 1 },
  hard: { enemyHealth: 1.4, enemyDamage: 1.4, enemySpeed: 1.15, spawn: 1.3, score: 1.3 },
};
export const difficulty = (cfg) => DIFFICULTY[cfg.difficulty] || DIFFICULTY.normal;
