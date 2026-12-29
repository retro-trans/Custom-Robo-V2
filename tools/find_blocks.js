// Locate every LZSS block in the ROM without decoding it (length check only).
// Usage: node tools/find_blocks.js <rom> <out.json> [startHex]
// A block is accepted when its payload ends exactly at comp_size and yields decomp_size bytes.
const { Worker, isMainThread, workerData, parentPort } = require('worker_threads');
const fs = require('fs');

const popLiterals = new Uint8Array(256);
for (let i = 0; i < 256; i++) popLiterals[i] = (i & 1) + popLiterals[i >> 1];

function valid(r, o) {
  const c = r.readUInt32BE(o + 4), d = r.readUInt32BE(o + 8);
  if (c <= 8 || c > 0x100000 || d <= (c >> 1) || d >= c * 9 || o + 8 + c > r.length) return null;
  let p = o + 12, n = 0;
  const end = o + 8 + c;
  while (p < end) {
    let f = r[p++];
    for (let b = 0; b < 8; b++, f >>= 1) {
      if (p >= end) break;
      if (f & 1) { p++; n++; }
      else { if (p + 1 >= end) return null; n += (r[p + 1] & 15) + 3; p += 2; }
      if (n > d) return null;
    }
  }
  return n === d ? [o, r.readUInt32BE(o), c, d] : null;
}

if (isMainThread) {
  const [rom, out, start] = process.argv.slice(2);
  const size = fs.statSync(rom).size, lo = parseInt(start || '14b420', 16);
  const N = 4, step = Math.ceil((size - lo) / N / 4) * 4;
  const jobs = [];
  for (let k = 0; k < N; k++) jobs.push(new Promise((ok, bad) => {
    const w = new Worker(__filename, { workerData: { rom, a: lo + k * step, b: Math.min(size - 12, lo + (k + 1) * step) } });
    w.on('message', ok); w.on('error', bad);
  }));
  Promise.all(jobs).then(parts => {
    const res = [];
    let end = 0;
    for (const x of parts.flat()) if (x[0] >= end) { res.push(x); end = x[0] + 8 + x[2]; }
    fs.writeFileSync(out, JSON.stringify(res));
    console.log(`${res.length} blocks, ${res.reduce((s, x) => s + x[3], 0)} bytes decompressed`);
  });
} else {
  const r = fs.readFileSync(workerData.rom), res = [];
  for (let o = workerData.a; o < workerData.b; o += 4) {
    const v = valid(r, o);
    if (v) { res.push(v); o = (o + 8 + v[2] + 3 & ~3) - 4; }
  }
  parentPort.postMessage(res);
}
