import fs from "fs";
const c = JSON.parse(fs.readFileSync("assets/catalog.json", "utf8"));
console.log("suites:", c.suites.length);
for (const s of c.suites) console.log(" ", s.id, "|", s.name || s.title || "");
console.log("\ntools:", (c.tools || []).length);
for (const t of c.tools || []) console.log(" ", t.id, "|", t.name || t.title || "");
console.log("\nextras:", (c.extras || []).length);