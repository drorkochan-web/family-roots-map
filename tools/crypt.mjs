// Encrypt / decrypt family_data.json for the password-protected family tree.
// Usage (password is read from the env var, never from the command line or a file in the repo):
//   FAMILY_TREE_PASSWORD='...' node tools/crypt.mjs encrypt family_data.json family_data.enc.json
//   FAMILY_TREE_PASSWORD='...' node tools/crypt.mjs decrypt family_data.enc.json family_data.json
// Format must match decryptData() in family_tree.html: PBKDF2-SHA256 -> AES-256-GCM.
import { readFileSync, writeFileSync } from "node:fs";
import { webcrypto as crypto } from "node:crypto";

const ITER = 310000;
const [mode, input, output] = process.argv.slice(2);
const password = process.env.FAMILY_TREE_PASSWORD;
if (!["encrypt", "decrypt"].includes(mode) || !input || !output || !password) {
  console.error("usage: FAMILY_TREE_PASSWORD=... node tools/crypt.mjs encrypt|decrypt <in> <out>");
  process.exit(1);
}
const b64 = (u8) => Buffer.from(u8).toString("base64");
const unb64 = (s) => new Uint8Array(Buffer.from(s, "base64"));

async function deriveKey(salt, iter) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(password.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", salt, iterations: iter, hash: "SHA-256" }, base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}

if (mode === "encrypt") {
  const text = readFileSync(input, "utf8");
  JSON.parse(text); // refuse to encrypt broken JSON
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await deriveKey(salt, ITER);
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, new TextEncoder().encode(text)));
  writeFileSync(output, JSON.stringify({ v: 1, kdf: "PBKDF2-SHA256", iter: ITER, salt: b64(salt), iv: b64(iv), ct: b64(ct) }) + "\n");
  console.log("encrypted ->", output);
} else {
  const env = JSON.parse(readFileSync(input, "utf8"));
  const key = await deriveKey(unb64(env.salt), env.iter);
  const pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(env.iv) }, key, unb64(env.ct))
    .catch(() => { console.error("wrong password or corrupted file"); process.exit(2); });
  writeFileSync(output, new TextDecoder().decode(pt));
  console.log("decrypted ->", output);
}
