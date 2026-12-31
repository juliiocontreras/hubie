import fs from "fs";
const c = JSON.parse(fs.readFileSync("assets/catalog.json", "utf8"));
for (const id of ["C001", "C002", "C004", "C005", "T013", "C008", "C010"]) {
  const t = c.tools.find((x) => x.id === id);
  console.log("=== " + id + " ===");
  console.log(JSON.stringify(t, null, 1));
}