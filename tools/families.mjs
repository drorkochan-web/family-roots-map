// A switch for each family that joined the tree: open (on the site) or closed (kept out of it).
//
//   node tools/families.mjs status       <families.json>
//   node tools/families.mjs open  <key>  <families.json> <family_data.json>
//   node tools/families.mjs close <key>  <families.json> <family_data.json>
//
// family_data.json is always exactly what gets published. A closed family is not in it at all: its people wait in
// families.json, which is private like family_data.json and must never be committed. While a family is closed, the
// only people of it in the tree are those who also belong to an open one (they married into it), under that family's
// color. "open" moves the rest in, "close" moves them back out. After either, encrypt and publish as usual.
//
// families.json: {
//   families: { <key>: { open, label, branch: { label, color }, joins: [ids of the people who connect it], people: [] } },
//   relationships: [ ... those that wait for a person who is not in the tree now ]
// }
import { readFileSync, writeFileSync, renameSync } from "node:fs";

const [mode, ...args] = process.argv.slice(2);
const fail = (m) => {
  console.error(m);
  process.exit(1);
};
const read = (f) => JSON.parse(readFileSync(f, "utf8"));
const write = (f, o) => {
  writeFileSync(f + ".tmp", JSON.stringify(o, null, 2) + "\n");
  renameSync(f + ".tmp", f);
};

if (mode === "status" && args.length === 1) {
  for (const [k, f] of Object.entries(read(args[0]).families))
    console.log(`${f.open ? "open  " : "closed"} ${k} (${f.label}), waiting: ${f.people.length}, connected by: ${f.joins.join(", ")}`);
} else if ((mode === "open" || mode === "close") && args.length === 3) {
  const [key, famFile, dataFile] = args;
  const all = read(famFile), data = read(dataFile), f = all.families[key];
  if (!f) fail("no such family: " + key);
  if (f.open === (mode === "open")) fail(`${key} is already ${f.open ? "open" : "closed"}`);
  (mode === "open" ? open : close)(key, f, all, data);
  f.open = mode === "open";
  settle(all, data);
  write(dataFile, data);
  write(famFile, all);
  console.log(`${key} is now ${f.open ? "open" : "closed"}; in the tree: ${data.people.length} people. Encrypt and publish to make it live.`);
} else fail("usage: node tools/families.mjs status <families.json> | open|close <key> <families.json> <family_data.json>");

function open(key, f, all, data) {
  data.meta.branches[key] = f.branch;
  data.meta.families[key] = { label: f.label, branches: [key] };
  data.people.push(...f.people);
  f.people = [];
  for (const id of f.joins) {
    const p = data.people.find((x) => x.id === id) || fail("missing connecting person: " + id);
    p.branch = key;
  }
}

function close(key, f, all, data) {
  const own = data.people.filter((p) => p.branch === key);
  const byId = Object.fromEntries(data.people.map((p) => [p.id, p]));
  // someone who married into another family stays, as one of that family
  const stays = new Map();
  for (const p of own)
    for (const r of data.relationships) {
      if (r.type !== "marriage" || (r.from !== p.id && r.to !== p.id)) continue;
      const other = byId[r.from === p.id ? r.to : r.from];
      if (other.branch !== key) stays.set(p.id, other.branch);
    }
  const gone = new Set(own.filter((p) => !stays.has(p.id)).map((p) => p.id));
  const left = JSON.stringify([data.life, data.photos]);
  for (const id of gone) if (left.includes(`"${id}"`)) fail(`${id} is in the life events or the photos; take it out of there first`);
  for (const [id, b] of stays) byId[id].branch = b;
  f.joins = [...stays.keys()];
  f.people = own.filter((p) => gone.has(p.id));
  data.people = data.people.filter((p) => !gone.has(p.id));
  delete data.meta.branches[key];
  delete data.meta.families[key];
}

// a relationship is in the tree only while both its people are
function settle(all, data) {
  const here = new Set(data.people.map((p) => p.id));
  if (here.size !== data.people.length) fail("the same person is twice in the tree");
  const every = [...data.relationships, ...all.relationships], ok = (r) => here.has(r.from) && here.has(r.to);
  data.relationships = every.filter(ok);
  all.relationships = every.filter((r) => !ok(r));
}
