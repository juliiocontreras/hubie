import fs from "fs";
import path from "path";
import crypto from "crypto";

const root = process.cwd();
const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), "utf8"));
const rows = (d) => Array.isArray(d) ? d : (d.items || d.data || d.entries || d.records || d.suites || d.tools || []);
const ids = (rs) => new Set(rs.filter((r) => r && r.id).map((r) => r.id));
const sha = (p) => crypto.createHash("sha256").update(fs.readFileSync(path.join(root, p))).digest("hex").slice(0, 16);

const day = "data/backup/2026-12-30";
const suites = rows(read(day + "/suites.json"));
const tools = rows(read(day + "/tools.json"));
const extras = rows(read(day + "/tools_extras.json"));
const toolIds = new Set([...ids(tools), ...ids(extras)]);
const missing = [];
for (const s of suites) for (const t of (s.tools || [])) if (!toolIds.has(t)) missing.push([s.id, t]);
console.log("backup 30/12: suites", suites.length, "tools", tools.length, "extras", extras.length, "refs_faltantes", missing.length);
console.log("sample suite keys:", Object.keys(suites[0] || {}));
console.log("sample tool keys:", Object.keys(tools[0] || {}));

const cat = read("assets/catalog.json");
const catSuites = new Set((cat.suites || []).map((s) => s.id));
const catTools = new Set([...(cat.tools || []), ...(cat.extras || [])].map((t) => t.id));
console.log("catalog v3: suites", catSuites.size, "tools", catTools.size);
console.log("backup suites no en catalog:", [...new Set(suites.map((s) => s.id))].filter((x) => !catSuites.has(x)));
console.log("backup tools no en catalog:", [...toolIds].filter((x) => !catTools.has(x)).slice(0, 30));
console.log("catalog tools no en backup:", [...catTools].filter((x) => !toolIds.has(x)).slice(0, 30));

console.log("\nhashes:");
for (const p of ["madre/app.html", "worker/public/madre/app.html", "app/index.html", "worker/public/app/index.html", "assets/catalog.json", "worker/public/assets/catalog.json"]) {
  console.log(p, sha(p));
}
console.log("iguales madre:", sha("madre/app.html") === sha("worker/public/madre/app.html"));
console.log("iguales app:", sha("app/index.html") === sha("worker/public/app/index.html"));

let jsonTotal = 0, jsonBad = 0;
function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p);
    else if (e.name.endsWith(".json")) { jsonTotal++; try { read(p.replace(/\\/g, "/")); } catch { jsonBad++; console.log("JSON INVALIDO", p); } }
  }
}
walk("data/backup");
console.log("\nJSON data/backup:", jsonTotal, "invalidos:", jsonBad);