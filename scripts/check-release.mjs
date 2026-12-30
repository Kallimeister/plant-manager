// Checks before a release: valid version, changelog section, generated files up to date.
// "--notes" prints the changelog section of the version, used as release notes.
import { execSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const { version } = JSON.parse(read("custom_components/plant_manager/manifest.json"));
const base = version.replace(/b\d+$/, ""); // 2.1.0b1 is a beta of 2.1.0
const beta = version !== base;
const section = read("CHANGELOG.md").split(/^## /m).slice(1).find((s) => s.startsWith("["));
const problems = [];

if (!/^\d+\.\d+\.\d+$/.test(base)) problems.push(`manifest.json: ${version} is neither 1.2.3 nor 1.2.3b4`);
if (!section?.startsWith(`[${base}]`)) problems.push(`CHANGELOG.md: the first section has to be ${base}`);
else if (!beta && !/^\[[^\]]+\] - \d{4}-\d\d-\d\d$/m.test(section)) problems.push(`CHANGELOG.md: ${base} has no release date`);

if (process.argv.includes("--notes")) {
  if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
  const text = section.slice(section.indexOf("\n")).replace(/^\[[^\]]+\]: .*$/gm, "").trim();
  console.log((beta ? `> Beta of ${base} for testing. It is only offered if you switched on pre-releases for this repository.\n\n` : "") + text);
  process.exit(0);
}

const folders = ["custom_components/plant_manager/translations", "blueprints/automation/plant_manager"];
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
