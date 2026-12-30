// Checks before a release: valid version, changelog section, generated files up to date.
// "--notes" prints the changelog section of the version, used as release notes.
import { execSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const manifest = JSON.parse(read("custom_components/plant_manager/manifest.json"));
const { version } = manifest;
const base = version.replace(/b\d+$/, ""); // 2.1.0b1 is a beta of 2.1.0
const beta = version !== base;
const sections = read("CHANGELOG.md").replace(/^\[[^\]]+\]: .*$/gm, "").split(/^## /m).slice(1).filter((s) => s.startsWith("["));
const [section] = sections;
const notes = process.argv.includes("--notes");
const entries = (s) => s.split("\n").filter((line) => line.startsWith("- ")).map((line) => line.trim());
const problems = [];

// Home Assistant (hassfest) wants domain and name first, then alphabetical order
const keys = Object.keys(manifest);
if (keys.join() !== ["domain", "name", ...keys.slice(2).sort()].join()) problems.push("manifest.json: keys are not sorted");
if (!/^\d+\.\d+\.\d+$/.test(base)) problems.push(`manifest.json: ${version} is neither 1.2.3 nor 1.2.3b4`);
if (!section?.startsWith(`[${version}]`)) problems.push(`CHANGELOG.md: the first section has to be ${version}`);
else {
  if ((notes || !beta) && !/^\[[^\]]+\] - \d{4}-\d\d-\d\d$/m.test(section)) problems.push(`CHANGELOG.md: ${version} has no release date`);
  if (!entries(section).length) problems.push(`CHANGELOG.md: ${version} lists no changes`);
  // A beta only lists what is new. A stable release combines its betas, so entries may repeat there.
  const older = new Set(sections.slice(1).flatMap(entries));
  if (beta) for (const entry of entries(section)) if (older.has(entry)) problems.push(`CHANGELOG.md: ${version} repeats an older entry: ${entry.slice(0, 60)}`);
}

if (notes) {
  if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
  const text = section.slice(section.indexOf("\n")).trim();
  const previous = sections.map((s) => s.slice(1, s.indexOf("]"))).slice(1).find((v) => beta || !v.includes("b"));
  const intro = [beta && `Beta of ${base} for testing.`, previous && `Changes since ${previous}:`].filter(Boolean).join(" ");
  console.log((intro ? `> ${intro}\n\n` : "") + text);
  process.exit(0);
}

const folders = ["custom_components/plant_manager/translations", "custom_components/plant_manager/blueprints",
  "blueprints/automation/plant_manager"];
const snapshot = () => Object.fromEntries(["custom_components/plant_manager/www/plant-manager-card.js",
  ...folders.flatMap((d) => readdirSync(new URL(`../${d}`, import.meta.url)).map((f) => `${d}/${f}`))]
  .map((f) => [f, read(f)]));
const before = snapshot();
execSync("node scripts/build.mjs", { cwd: new URL("..", import.meta.url), stdio: "ignore" });
const after = snapshot();
for (const file of new Set([...Object.keys(before), ...Object.keys(after)])) {
  if (before[file] !== after[file]) problems.push(`${file}: was not up to date, rebuilt now`);
}
JSON.parse(read("hacs.json"));

if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log(`Release ${version}: version, changelog and generated files are fine.`);
