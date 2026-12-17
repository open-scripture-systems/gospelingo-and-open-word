// The progress store for the optional Sign in with YouVersion (frontends/yv/sync.js).
//
// One record per YouVersion user, keyed by the id_token's `yvp_id` (YouVersion's stable user id; `sub` holds the same value): the reader's own progress and settings from local
// storage (sync.js SYNC_KEYS), never Bible text, never a name or email (the sign-in asks for the openid scope only).
// Every request carries the reader's id_token; it is checked here the same way as in the browser (RS256 against the
// published JWKS, issuer, audience = the app key, expiry). GET reads the record, PUT replaces it, DELETE removes it.
//
// Store: Cloudflare D1, free tier 5 million rows read, 100,000 rows written a day and 5 GB in all; Workers free tier
// 100,000 requests a day (developers.cloudflare.com d1/platform/pricing and workers/platform/pricing, read
// 2026-12-16). D1 rather than KV because KV's free tier allows 1,000 writes a day, and sync.js writes once per page
// hide with a change. One row per reader, so a save is one row written and a load one row read.
// Environment: APP_KEY (the YouVersion app key, set with `wrangler secret put APP_KEY`, never committed) and the D1
// binding DB with the table from schema.sql. See wrangler.toml.example.

const ISSUER = 'https://api.youversion.com/auth/token';
const JWKS_URL = 'https://api.youversion.com/.well-known/jwks.json';
const ORIGINS = ['https://open-scripture-systems.github.io'];
const MAX_BYTES = 200000;
// The local storage keys sync.js saves (its SYNC_KEYS); anything else is refused, so the store holds only what the
// sign-in page lists as saved.
const KEYS = ['ows-learn', 'ows-lang', 'ows-text', 'ww-state', 'reader-opts', 'reader-at', 'pw-psg', 'pc-psg'];

let jwks = null, jwksAt = 0;

function b64urlBytes(s) {
  s = s.replace(/-/g, '+').replace(/_/g, '/'); while (s.length % 4) s += '=';
  const bin = atob(s), out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
const json = (b) => JSON.parse(new TextDecoder().decode(b64urlBytes(b)));

async function keys() {
  if (!jwks || Date.now() - jwksAt > 3600e3) {
    const r = await fetch(JWKS_URL, { cf: { cacheTtl: 3600 } });
    if (!r.ok) throw new Error('jwks');
    jwks = (await r.json()).keys || []; jwksAt = Date.now();
  }
  return jwks;
}

export async function verify(jwt, appKey) {
  const parts = (jwt || '').split('.');
  if (parts.length !== 3) throw new Error('token');
  const head = json(parts[0]), claims = json(parts[1]);
  if (head.alg !== 'RS256') throw new Error('alg');
  const jwk = (await keys()).find((k) => k.kid === head.kid);
  if (!jwk) throw new Error('kid');
  const key = await crypto.subtle.importKey('jwk', { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: 'RS256', ext: true },
    { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const good = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64urlBytes(parts[2]), new TextEncoder().encode(parts[0] + '.' + parts[1]));
  const aud = [].concat(claims.aud || []);
  if (!good) throw new Error('signature');
  if (claims.iss !== ISSUER) throw new Error('issuer');
  if (!aud.includes(appKey)) throw new Error('audience');
  if (!(claims.exp > Date.now() / 1000 - 60)) throw new Error('expired');
  if (!(claims.yvp_id || claims.sub)) throw new Error('sub');
  return claims;
}

function cors(req) {
  const o = req.headers.get('Origin');
  return {
    'Access-Control-Allow-Origin': ORIGINS.includes(o) ? o : ORIGINS[0],
    'Access-Control-Allow-Methods': 'GET, PUT, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Authorization, Content-Type',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin',
  };
}

export default {
  async fetch(req, env) {
    const h = cors(req), url = new URL(req.url);
    const say = (status, body) => new Response(body === undefined ? null : JSON.stringify(body), { status, headers: { ...h, 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: h });
    if (url.pathname !== '/v1/state') return say(404, { error: 'not found' });
    let claims;
    try { claims = await verify((req.headers.get('Authorization') || '').replace(/^Bearer /, ''), env.APP_KEY); }
    catch (e) { return say(401, { error: 'sign in again' }); }
    const id = String(claims.yvp_id || claims.sub);
    if (req.method === 'GET') {
      const row = await env.DB.prepare('SELECT body FROM state WHERE id = ?').bind(id).first();
      return row ? new Response(row.body, { headers: { ...h, 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } }) : say(404, { error: 'none' });
    }
    if (req.method === 'PUT') {
      const body = await req.text();
      if (body.length > MAX_BYTES) return say(413, { error: 'too large' });
      let data; try { data = JSON.parse(body); } catch (e) { return say(400, { error: 'json' }); }
      if (!data || typeof data.keys !== 'object') return say(400, { error: 'keys' });
      for (const [k, v] of Object.entries(data.keys)) {
        if (typeof v !== 'string') return say(400, { error: 'strings only' });
        if (!KEYS.includes(k)) return say(400, { error: 'unknown key' });  // only what the sign-in page lists as saved
      }
      await env.DB.prepare('INSERT INTO state (id, body, at) VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET body = excluded.body, at = excluded.at')
        .bind(id, JSON.stringify({ v: 1, keys: data.keys, at: new Date().toISOString() }), Date.now()).run();
      return say(204);
    }
    if (req.method === 'DELETE') { await env.DB.prepare('DELETE FROM state WHERE id = ?').bind(id).run(); return say(204); }
    return say(405, { error: 'method' });
  },
};
