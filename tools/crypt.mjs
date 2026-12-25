// Encrypt / decrypt the password-protected family tree data and its scanned documents.
// The password is read from the env var FAMILY_TREE_PASSWORD, never from the command line or a repo file.
//
//   node tools/crypt.mjs build   family_data.json "<Drive research folder>"
//       Encrypts every document listed in people[].documents[].file (images and PDFs) into docs/<hash>.bin,
//       adds enc/mime to each document entry, then writes family_data.enc.json. Removes docs no longer used.
//       Also encrypts people[].photos[] (portraits: full view + small thumbnail for the tree cards)
//       and photos[] (shared gallery photos, linked to several people).
//       Reuses the salt of the existing family_data.enc.json when the password matches, so unchanged
//       documents are not rewritten (no git churn).
//   node tools/crypt.mjs encrypt family_data.json family_data.enc.json   (data only, fresh salt)
//   node tools/crypt.mjs decrypt family_data.enc.json family_data.json
//
// PDFs are turned into page images (pdftoppm, from poppler-utils) so they show on every phone and browser.
// Format must match family_tree.html: PBKDF2-SHA256 -> AES-256-GCM. Document files are iv(12 bytes) || ciphertext.
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, unlinkSync } from "node:fs";
import { join, extname } from "node:path";
import { execFileSync } from "node:child_process";
import { tmpdir } from "node:os";
import { mkdtempSync, rmSync } from "node:fs";
import { webcrypto as crypto, createHash } from "node:crypto";

const ITER = 310000;
const ENC_DATA = "family_data.enc.json";
const DOCS_DIR = "docs";
const MIME = { ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp", ".pdf": "application/pdf" };

const [mode, a1, a2] = process.argv.slice(2);
const password = process.env.FAMILY_TREE_PASSWORD;
if (!["encrypt", "decrypt", "build"].includes(mode) || !a1 || !a2 || !password) {
  console.error("usage: FAMILY_TREE_PASSWORD=... node tools/crypt.mjs build <family_data.json> <drive-folder> | encrypt <in> <out> | decrypt <in> <out>");
  process.exit(1);
}
const b64 = (u8) => Buffer.from(u8).toString("base64");
const unb64 = (s) => new Uint8Array(Buffer.from(s, "base64"));

async function deriveKey(salt, iter) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(password.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", salt, iterations: iter, hash: "SHA-256" }, base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}
async function encryptBytes(key, bytes) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  return { iv, ct: new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, bytes)) };
}
async function writeData(key, salt, text, out) {
  const { iv, ct } = await encryptBytes(key, new TextEncoder().encode(text));
  writeFileSync(out, JSON.stringify({ v: 1, kdf: "PBKDF2-SHA256", iter: ITER, salt: b64(salt), iv: b64(iv), ct: b64(ct) }) + "\n");
}
// Content type by magic bytes first (some Drive files have no extension), then by extension.
function sniff(buf, name) {
  if (buf[0] === 0xff && buf[1] === 0xd8) return "image/jpeg";
  if (buf[0] === 0x89 && buf[1] === 0x50) return "image/png";
  if (buf.slice(0, 4).toString() === "%PDF") return "application/pdf";
  return MIME[extname(name).toLowerCase()] || null;
}

if (mode === "encrypt") {
  const text = readFileSync(a1, "utf8"); JSON.parse(text);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  await writeData(await deriveKey(salt, ITER), salt, text, a2);
  console.log("encrypted ->", a2);
} else if (mode === "decrypt") {
  const env = JSON.parse(readFileSync(a1, "utf8"));
  const key = await deriveKey(unb64(env.salt), env.iter);
  const pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(env.iv) }, key, unb64(env.ct))
    .catch(() => { console.error("wrong password or corrupted file"); process.exit(2); });
  writeFileSync(a2, new TextDecoder().decode(pt));
  console.log("decrypted ->", a2);
} else {
  const data = JSON.parse(readFileSync(a1, "utf8"));
  // Reuse the current salt if the password still opens the published file.
  let salt = null;
  if (existsSync(ENC_DATA)) {
    const env = JSON.parse(readFileSync(ENC_DATA, "utf8"));
    const k = await deriveKey(unb64(env.salt), env.iter);
    const ok = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(env.iv) }, k, unb64(env.ct)).then(() => true, () => false);
    if (ok && env.iter === ITER) salt = unb64(env.salt);
  }
  const saltChanged = !salt;
  if (!salt) salt = crypto.getRandomValues(new Uint8Array(16));
  const key = await deriveKey(salt, ITER);
  mkdirSync(DOCS_DIR, { recursive: true });
  const used = new Set(), missing = [], skipped = [];
  let written = 0;
  for (const p of data.people) for (const d of p.documents || []) {
    delete d.enc; delete d.mime; delete d.pages;
    if (!d.file) continue;
    if (/\.html?$/i.test(d.file)) { skipped.push(d.file); continue; } // web pages stay in Drive only
    const src = join(a2, d.file);
    if (!existsSync(src)) { missing.push(d.file); continue; }
    const buf = readFileSync(src);
    const mime = sniff(buf, d.file);
    if (!mime) { skipped.push(d.file); continue; }          // e.g. .html pages stay in Drive only
    const hash = createHash("sha256").update(buf).digest("hex").slice(0, 20);
    async function store(name, getBytes) {
      const out = join(DOCS_DIR, name);
      if (saltChanged || !existsSync(out)) {
        const { iv, ct } = await encryptBytes(key, getBytes());
        writeFileSync(out, Buffer.concat([Buffer.from(iv), Buffer.from(ct)]));
        written++;
      }
      used.add(name);
      return DOCS_DIR + "/" + name;
    }
    if (mime === "application/pdf") {
      const pagesInfo = execFileSync("pdfinfo", [src]).toString().match(/Pages:\s+(\d+)/);
      const n = pagesInfo ? +pagesInfo[1] : 0;
      const names = Array.from({ length: n }, (_, i) => `${hash}-p${String(i + 1).padStart(3, "0")}.bin`);
      let tmp = null;
      if (saltChanged || names.some((nm) => !existsSync(join(DOCS_DIR, nm)))) {
        tmp = mkdtempSync(join(tmpdir(), "pdfpages-"));
        execFileSync("pdftoppm", ["-jpeg", "-jpegopt", "quality=80", "-r", "110", src, join(tmp, "p")]);
      }
      const files = tmp ? readdirSync(tmp).filter((f) => f.endsWith(".jpg")).sort() : [];
      d.pages = [];
      for (let i = 0; i < n; i++) d.pages.push(await store(names[i], () => readFileSync(join(tmp, files[i]))));
      if (tmp) rmSync(tmp, { recursive: true, force: true });
      d.mime = "image/jpeg";
    } else {
      d.enc = await store(hash + ".bin", () => buf);
      d.mime = mime;
    }
  }
  // Portrait photos: people[].photos[] = { file, caption?, crop?: [x,y,w,h], face?: [cx,cy,size] } (fractions of the
  // original image). Each photo is stored twice: a full view (cropped, at most 1600px) and a small square thumbnail
  // (around `face`, or the top-centre of the photo) for the tree cards. Both are re-encoded with ImageMagick.
  // Shared gallery photos: photos[] = { file, title, crop?, faces: [{ x, y, id | guess }], ... }. Their thumbnail is the whole picture.
  const shared = new Set(data.photos || []);
  for (const ph of [...data.people.flatMap((p) => p.photos || []), ...shared]) {
    delete ph.enc; delete ph.thumb; delete ph.mime;
    if (!ph.file) continue;
    const src = join(a2, ph.file);
    if (!existsSync(src)) { missing.push(ph.file); continue; }
    const buf = readFileSync(src);
    if (!sniff(buf, ph.file)) { skipped.push(ph.file); continue; }
    const geo = execFileSync("identify", ["-format", "%w %h", src + "[0]"]).toString().trim().split(" ").map(Number);
    const [W, H] = geo;
    const box = (x, y, w, h) => `${Math.round(w)}x${Math.round(h)}+${Math.round(x)}+${Math.round(y)}`;
    const c = ph.crop || [0, 0, 1, 1];
    const full = ["-auto-orient", "-crop", box(c[0] * W, c[1] * H, c[2] * W, c[3] * H), "+repage", "-resize", "1600x1600>", "-quality", "85"];
    const side = Math.min(W, H, (ph.face ? ph.face[2] : 1) * W);
    const fx = ph.face ? ph.face[0] * W : W / 2, fy = ph.face ? ph.face[1] * H : side / 2;
    const tx = Math.max(0, Math.min(W - side, fx - side / 2)), ty = Math.max(0, Math.min(H - side, fy - side / 2));
    const thumb = shared.has(ph)
      ? [...full.slice(0, 4), "-resize", "520x420>", "-quality", "80"]
      : ["-auto-orient", "-crop", box(tx, ty, side, side), "+repage", "-resize", "240x240", "-quality", "82"];
    const hash = (args) => createHash("sha256").update(buf).update(JSON.stringify(args)).digest("hex").slice(0, 20);
    const store = async (args) => {
      const name = hash(args) + ".bin", out = join(DOCS_DIR, name);
      if (saltChanged || !existsSync(out)) {
        const jpg = execFileSync("convert", [src + "[0]", ...args, "-strip", "jpg:-"], { maxBuffer: 64 << 20 });
        const { iv, ct } = await encryptBytes(key, jpg);
        writeFileSync(out, Buffer.concat([Buffer.from(iv), Buffer.from(ct)]));
        written++;
      }
      used.add(name);
      return DOCS_DIR + "/" + name;
    };
    ph.enc = await store(full);
    ph.thumb = await store(thumb);
    ph.mime = "image/jpeg";
  }
  for (const f of readdirSync(DOCS_DIR)) if (f.endsWith(".bin") && !used.has(f)) unlinkSync(join(DOCS_DIR, f));
  await writeData(key, salt, JSON.stringify(data, null, 2), ENC_DATA);
  console.log(`data -> ${ENC_DATA}; documents: ${used.size} files (${written} newly encrypted)${saltChanged ? " [new salt]" : ""}`);
  if (skipped.length) console.log("not viewable in the tree (kept as text only):", skipped.join(", "));
  if (missing.length) { console.error("MISSING in Drive folder:", missing.join(", ")); process.exitCode = 3; }
}
