// Checks that both READMEs explain every setting of the user interface.
// "Setting" = every label in languages.json that a user can fill in, switch or click.
import { existsSync, readFileSync } from "node:fs";

const url = (p) => new URL(`../${p}`, import.meta.url);
const read = (p) => readFileSync(url(p), "utf8");
const languages = JSON.parse(read("languages.json"));

// Texts that are no settings of their own
const CARD_SKIP = /^(hdr_|color_)|^(pic_(help|hint|uploading|failed|no_preview)|title|plant|base_entity_hint|hub_help|area_help|no_plants|all_hidden|new_version|reload|watered|water_.*|no_data_since|reason_.*|why_.*|light_tip.*|light_as_help)$/;
// The limits of "add_species" are 16 similar fields, the READMEs describe them together
const STEP_SKIP = new Set(["add_species"]);

function labels({ card, integration, blueprint, limits }) {
  const steps = [integration.config, integration.config_subentries.plant, integration.options]
    .flatMap((flow) => Object.entries(flow.step).filter(([name]) => !STEP_SKIP.has(name)).map(([, step]) => step));
  const inputs = [...read("src/blueprint.yaml").matchAll(/^\s+(?:name|label): \[\[(\w+)\]\]/gm)]
    .map((m) => m[1]).flatMap((key) => key in blueprint ? key : key.split("_")).filter((key) => key !== "name" && !key.startsWith("s_"));
  return [
    ...Object.entries(card).filter(([key]) => !CARD_SKIP.test(key)).map(([, text]) => text),
    ...steps.flatMap((step) => [...Object.values(step.data ?? {}), ...Object.values(step.menu_options ?? {})]),
    ...Object.values(integration.selector ?? {}).flatMap((s) => Object.values(s.options)),
    ...Object.values(integration.services ?? {}).flatMap((s) => [s.name, ...Object.values(s.fields).map((f) => f.name)]),
    limits.section,
    ...inputs.map((key) => blueprint[key]),
  ];
}
// "+ Add plant" -> "add plant", "Name (optional)" -> "name", "Or an action, e.g. …" -> "or an action"
const core = (text) => text.replace(/\s*\(.*\)|^\+\s*|\s*…$|, (z\. B\.|e\.g\.) .*$/g, "").toLowerCase();

const problems = [];
for (const [lang, block] of Object.entries(languages)) {
  const file = lang === "en" ? "README.md" : `README.${lang}.md`;
  if (!existsSync(url(file))) continue; // further languages do not need their own instructions
  const text = read(file);
  const bold = [...text.matchAll(/\*\*(.+?)\*\*/g)].map((m) => core(m[1].replace(/:$/, "")));
  for (const label of new Set(labels(block))) {
    if (!bold.includes(core(label))) problems.push(`${file}: does not explain "${label}"`);
  }
  // YAML options of the card, attributes of the sensors
  const card = [...read("src/pm-card-base.js").matchAll(/cfg\?\.(\w+)/g)].map((m) => m[1]);
  for (const key of new Set(card)) {
    if (!text.includes(`\`${key}\``)) problems.push(`${file}: does not explain the card option ${key}`);
  }
}
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log("Both READMEs explain every setting.");
