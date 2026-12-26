/*! quiz-difficulty, MIT, Kentaro Vadney */
"use strict";
var QuizDifficulty = (() => {
  var __defProp = Object.defineProperty;
  var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
  var __getOwnPropNames = Object.getOwnPropertyNames;
  var __hasOwnProp = Object.prototype.hasOwnProperty;
  var __export = (target, all) => {
    for (var name in all)
      __defProp(target, name, { get: all[name], enumerable: true });
  };
  var __copyProps = (to, from, except, desc) => {
    if (from && typeof from === "object" || typeof from === "function") {
      for (let key of __getOwnPropNames(from))
        if (!__hasOwnProp.call(to, key) && key !== except)
          __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
    }
    return to;
  };
  var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

  // src/index.ts
  var index_exports = {};
  __export(index_exports, {
    buildOptions: () => buildOptions,
    defaultRingSeed: () => defaultRingSeed,
    hashString: () => hashString,
    layeredPool: () => layeredPool,
    mulberry32: () => mulberry32,
    optionsFor: () => optionsFor,
    pickAcrossRings: () => pickAcrossRings,
    pickDistractors: () => pickDistractors,
    ringsBeyond: () => ringsBeyond,
    ringsWithin: () => ringsWithin,
    seededShuffle: () => seededShuffle
  });

  // src/rng.ts
  function hashString(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }
  function mulberry32(seed) {
    let a = seed;
    return () => {
      a |= 0;
      a = a + 1831565813 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function seededShuffle(arr, seed) {
    const rand = mulberry32(hashString(seed));
    const out = arr.slice();
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1));
      const a = out[i];
      const b = out[j];
      out[i] = b;
      out[j] = a;
    }
    return out;
  }
  function pickDistractors(pool, answer, n, seed) {
    const candidates = [...new Set(pool)].filter((p) => p !== answer);
    return seededShuffle(candidates, seed).slice(0, n);
  }

  // src/pools.ts
  function takenBy(answer, distinctBy) {
    const texts = /* @__PURE__ */ new Set();
    const keys = /* @__PURE__ */ new Set();
    const keysOf = (c) => {
      if (!distinctBy) return [];
      const k = distinctBy(c);
      return typeof k === "string" ? [k] : k;
    };
    const free = (c) => !!c && !texts.has(c) && !keysOf(c).some((k) => keys.has(k));
    const take = (c) => {
      texts.add(c);
      for (const k of keysOf(c)) keys.add(k);
    };
    take(answer);
    return { free, take };
  }
  var defaultRingSeed = (seed, i) => `${seed}:ring${i}`;
  function pickAcrossRings(chain, answer, n, seed, seedForRing = defaultRingSeed, distinctBy) {
    const chosen = [];
    const taken = takenBy(answer, distinctBy);
    for (let i = 0; i < chain.length && chosen.length < n; i++) {
      const build = chain[i];
      const pool = [...new Set(build())].filter(taken.free);
      for (const candidate of seededShuffle(pool, seedForRing(seed, i))) {
        if (chosen.length >= n) break;
        if (!taken.free(candidate)) continue;
        chosen.push(candidate);
        taken.take(candidate);
      }
    }
    return chosen;
  }
  function layeredPool(chain, answer, n) {
    let widest = [];
    for (const build of chain) {
      const pool = [...new Set(build())].filter((s) => s && s !== answer);
      if (pool.length > widest.length) widest = pool;
      if (pool.length >= n) return pool;
    }
    return widest;
  }
  function ringsWithin(items, label, distance, radii) {
    const rings = radii.map(
      (r) => () => items.filter((i) => distance(i) <= r).map(label)
    );
    rings.push(() => items.map(label));
    return rings;
  }
  function ringsBeyond(items, label, distance, radii) {
    const rings = radii.map(
      (r) => () => items.filter((i) => distance(i) > r).map(label)
    );
    rings.push(() => items.map(label));
    return rings;
  }

  // src/tiers.ts
  function buildOptions({ answer, seed, tiers, seedForRing, distinctBy }) {
    const distractors = {};
    const borrowed = [];
    const everything = [];
    for (const tier of tiers) {
      distractors[tier.name] = pickAcrossRings(
        tier.rings,
        answer,
        tier.wrongOptions,
        `${seed}:${tier.name}`,
        seedForRing,
        distinctBy
      );
      for (const ring of tier.rings) everything.push(...ring());
    }
    const unique = (list, start = []) => {
      const taken = takenBy(answer, distinctBy);
      const out = [];
      for (const c of [...start, ...list]) {
        if (!taken.free(c)) continue;
        taken.take(c);
        out.push(c);
      }
      return out;
    };
    const supply = [...new Set(everything)].filter((s) => s && s !== answer);
    const most = unique(supply).length;
    let floor = [];
    for (const tier of tiers) {
      const current = distractors[tier.name];
      const want = Math.max(floor.length, Math.min(tier.wrongOptions, most));
      if (current.length < want) {
        const pool = distinctBy ? supply.length : want;
        const topUp = pickDistractors(supply, answer, pool, `${seed}:${tier.name}:borrow`);
        let filled = unique(topUp, current).slice(0, want);
        if (filled.length < floor.length) filled = floor.slice();
        distractors[tier.name] = filled;
        borrowed.push(tier.name);
      }
      const now = distractors[tier.name];
      if (now.length > floor.length) floor = now;
    }
    return { distractors, borrowed };
  }
  function optionsFor(sets, tier, answer, seed) {
    var _a;
    const wrong = (_a = sets.distractors[tier]) != null ? _a : [];
    return seededShuffle([answer, ...wrong], `${seed}:${tier}:order`);
  }
  return __toCommonJS(index_exports);
})();
