// RS256 signing with the browser crypto the Workers runtime provides. The licence private key is a PKCS#8 PEM kept as a Worker secret.

const enc = new TextEncoder();
const dec = new TextDecoder();

export function b64url(data) {
  const bytes = typeof data === 'string' ? enc.encode(data) : new Uint8Array(data);
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export function b64urlDecode(s) {
  s = String(s).replace(/-/g, '+').replace(/_/g, '/');
  while (s.length % 4) s += '=';
  const bin = atob(s);
  return Uint8Array.from(bin, (c) => c.charCodeAt(0));
}

export async function sha256hex(text) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(text)));
  return [...d].map((b) => b.toString(16).padStart(2, '0')).join('');
}

function pemToDer(pem) {
  const body = String(pem).replace(/\\n/g, '\n').replace(/-----[A-Z ]+-----/g, '').replace(/\s+/g, '');
  return Uint8Array.from(atob(body), (c) => c.charCodeAt(0));
}

// "BEGIN RSA PRIVATE KEY" (PKCS#1) -> PKCS#8, because WebCrypto only reads PKCS#8
function pkcs1ToPkcs8(pkcs1) {
  const len = (n) => (n < 128 ? [n] : n < 256 ? [0x81, n] : [0x82, n >> 8, n & 255]);
  const algo = [0x30, 0x0d, 0x06, 0x09, 0x2a, 0x86, 0x48, 0x86, 0xf7, 0x0d, 0x01, 0x01, 0x01, 0x05, 0x00];
  const octet = [0x04, ...len(pkcs1.length)];
  const inner = [0x02, 0x01, 0x00, ...algo, ...octet];
  const total = inner.length + pkcs1.length;
  return Uint8Array.from([0x30, ...len(total), ...inner, ...pkcs1]);
}

let cache = { pem: null, key: null };
async function privateKey(pem) {
  if (!pem) throw new Error('LICENSE_PRIVATE_KEY is not set');
  if (cache.pem === pem) return cache.key;
  let der = pemToDer(pem);
  if (/BEGIN RSA PRIVATE KEY/.test(String(pem).replace(/\\n/g, '\n'))) der = pkcs1ToPkcs8(der);
  const key = await crypto.subtle.importKey('pkcs8', der, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['sign']);
  cache = { pem, key };
  return key;
}

export async function signRs256(signingInput, pem) {
  const key = await privateKey(pem);
  return b64url(await crypto.subtle.sign('RSASSA-PKCS1-v1_5', key, enc.encode(signingInput)));
}

export async function makeToken(claims, pem) {
  const head = b64url(JSON.stringify({ alg: 'RS256', typ: 'JWT' }));
  const body = b64url(JSON.stringify(claims));
  const input = `${head}.${body}`;
  return `${input}.${await signRs256(input, pem)}`;
}

// RSA PKCS#1 v1.5 signatures are deterministic, so "did I sign this token?" is "does signing it again give the same signature?"
export async function readToken(token, pem) {
  const parts = String(token || '').split('.');
  if (parts.length !== 3) return null;
  try {
    if ((await signRs256(`${parts[0]}.${parts[1]}`, pem)) !== parts[2]) return null;
    return JSON.parse(dec.decode(b64urlDecode(parts[1])));
  } catch {
    return null;
  }
}
