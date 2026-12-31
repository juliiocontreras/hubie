import fs from "fs";
const b = JSON.parse(fs.readFileSync("data/backup/2026-12-30/suites.json", "utf8"));
const c = JSON.parse(fs.readFileSync("assets/catalog.json", "utf8"));
console.log("BACKUP suites:");
for (const s of b) console.log(" ", s.id, "|", s.nombre, "|", (s.tools || []).length, "tools");
console.log("\nCATALOG suites:");
for (const s of c.suites) console.log(" ", s.id, "|", s.name, "|", (s.tools || []).length, "tools");
const bt = new Set([...(JSON.parse(fs.readFileSync("data/backup/2026-12-30/tools.json", "utf8")) || []), ...(JSON.parse(fs.readFileSync("data/backup/2026-12-30/tools_extras.json", "utf8")) || [])].map((t) => t.id));
console.log("\nBACKUP tools extra (no en catalog):");
for (const id of [...bt].filter((x) => !c.tools.some((t) => t.id === x) && !c.extras.some((t) => t.id === x)).slice(0, 80)) {
  const all = [...(JSON.parse(fs.readFileSync("data/backup/2026-12-30/tools.json", "utf8")) || []), ...(JSON.parse(fs.readFileSync("data/backup/2026-12-30/tools_extras.json", "utf8")) || [])];
  const t = all.find((x) => x.id === id);
  console.log(" ", id, "|", t.nombre || t.name, "|", t.grupo || t.group || "");
}
console.log("\nCATALOG extras (E001-E006):");
for (const e of c.extras || []) console.log(" ", e.id, "|", e.name || e.nombre);