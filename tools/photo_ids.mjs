// The identifications saved from the site (photo_ids.enc.json). The password is read from FAMILY_TREE_PASSWORD.
//
//   node tools/photo_ids.mjs show                     print the saved identifications (never commit the output)
//   node tools/photo_ids.mjs merge <in.json> <out.json>  write them into photos[] of a plaintext data file
//   node tools/photo_ids.mjs init                     create an empty photo_ids.enc.json (refuses if it exists)
//
// The page applies the file on top of family_data, so merging is only needed for exports such as GEDCOM.
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { webcrypto as crypto } from "node:crypto";

const FILE = "photo_ids.enc.json";
const [mode, src, dst] = process.argv.slice(2);
const password = process.env.FAMILY_TREE_PASSWORD;
if (!password || !(mode === "show" || mode === "init" || (mode === "merge" && src && dst))) {
  console.error("usage: FAMILY_TREE_PASSWORD=... node tools/photo_ids.mjs show | init | merge <in.json> <out.json>");
  process.exit(1);
}
const un = (s) => new Uint8Array(Buffer.from(s, "base64"));
const b64 = (u) => Buffer.from(u).toString("base64");
const data = JSON.parse(readFileSync("family_data.enc.json", "utf8"));
const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(password.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
// Same key as the family data (same salt): a change of password or salt must re-encrypt this file too.
const key = await crypto.subtle.deriveKey({ name: "PBKDF2", salt: un(data.salt), iterations: data.iter, hash: "SHA-256" }, base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
const open = async (e) => JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: un(e.iv) }, key, un(e.ct))));

if (mode === "init") {
  if (existsSync(FILE)) throw new Error(FILE + " already exists");
  await open(data); // stops on a wrong password
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, new TextEncoder().encode(JSON.stringify({ faces: {} }))));
  writeFileSync(FILE, JSON.stringify({ v: 1, iv: b64(iv), ct: b64(ct) }) + "\n");
} else {
  const ids = await open(JSON.parse(readFileSync(FILE, "utf8")));
  if (mode === "show") console.log(JSON.stringify(ids, null, 2));
  else {
    const d = JSON.parse(readFileSync(src, "utf8"));
    let n = 0;
    for (const p of d.photos || [])
      for (const [i, e] of Object.entries(ids.faces[p.no] || {})) {
        const f = p.faces[i - 1];
        if (!f) throw new Error(`photo ${p.no} has no face ${i}`);
        for (const k of ["id", "name", "guess", "skip"]) delete f[k];
        Object.assign(f, e);
        n++;
      }
    for (const p of d.photos || []) {
      const e = (ids.photos || {})[p.no];
      if (!e) continue;
      if (e.when) {
        p.date = e.when;
        const y = /\d{4}/.exec(e.when);
        if (y) p.year = +y[0];
        else delete p.year;
      }
      if (e.where && e.where !== p.place) {
        p.place = e.where;
        delete p.town;
      }
      n++;
    }
    writeFileSync(dst, JSON.stringify(d, null, 2));
    console.log("identifications merged:", n);
  }
}
