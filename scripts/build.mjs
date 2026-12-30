// Builds everything that is generated:
//  - custom_components/plant_manager/www/plant-manager-card.js    (card bundle, served by the integration)
//  - custom_components/plant_manager/translations/*.json (from languages.json)
//  - blueprints/automation/plant_manager/*.yaml          (from src/blueprint.yaml and languages.json, for the import by hand)
//  - custom_components/plant_manager/blueprints/*.yaml   (the same, the integration puts them into Home Assistant)
import { build } from "esbuild";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { parse } from "yaml";

const root = new URL("../", import.meta.url);
const languages = JSON.parse(readFileSync(new URL("languages.json", root), "utf8"));
const { version } = JSON.parse(readFileSync(new URL("custom_components/plant_manager/manifest.json", root), "utf8"));
const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

// Texts missing in a language fall back to English.
function withFallback(base, own) {
  if (!isObject(base)) return own ?? base;
  return Object.fromEntries(Object.keys(base).map((k) => [k, withFallback(base[k], own?.[k])]));
}
function unknownKeys(base, own, path) {
  if (!isObject(own)) return [];
  return Object.keys(own).flatMap((k) =>
    k in (base ?? {}) ? unknownKeys(base[k], own[k], `${path}.${k}`) : [`${path}.${k}`]);
}

// Placeholders have to be the same in every language, otherwise Home Assistant shows an error instead of the text.
function wrongPlaceholders(base, own, path) {
  if (isObject(base)) return Object.keys(base).flatMap((k) => wrongPlaceholders(base[k], own?.[k], `${path}.${k}`));
  const names = (text) => [...new Set(text.match(/\{\w+\}/g) ?? [])].sort().join();
  return own === undefined || names(own) === names(base) ? [] : [path];
}
// "also": further codes that show the same texts, for example "pt" for "pt-BR"
const codes = new Set(Object.entries(languages).flatMap(([lang, { also = [] }]) => [lang, ...also]));

const out = new URL("custom_components/plant_manager/translations/", root);
mkdirSync(out, { recursive: true });
for (const file of readdirSync(out)) {
  if (file.endsWith(".json") && !codes.has(file.slice(0, -5))) rmSync(new URL(file, out));
}
const blueprint = readFileSync(new URL("src/blueprint.yaml", root), "utf8").replace(/^#.*\n/, "");
const blueprints = new URL("blueprints/automation/plant_manager/", root);
mkdirSync(blueprints, { recursive: true });
for (const file of readdirSync(blueprints)) {
  const lang = file.match(/^plant_notifications_(.+)\.yaml$/)?.[1];
  if (lang && !languages[lang]) rmSync(new URL(file, blueprints));
}
const shipped = new URL("custom_components/plant_manager/blueprints/", root);
mkdirSync(shipped, { recursive: true });
for (const file of readdirSync(shipped)) if (!codes.has(file.slice(0, -5))) rmSync(new URL(file, shipped));

// Same calculation as checksum() in custom_components/plant_manager/blueprint.py. A changed file no longer matches
// its own checksum, so the integration leaves it alone.
const canonical = (v) => Array.isArray(v) ? `[${v.map(canonical)}]` : isObject(v)
  ? `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${canonical(v[k])}`)}}` : JSON.stringify(v);
function checksum(yaml) {
  const data = parse(yaml, { version: "1.1", customTags: [{ tag: "!input", resolve: (name) => ({ "!input": name }) }] });
  delete data.blueprint.source_url;
  delete data.variables.blueprint_checksum;
  return createHash("sha256").update(canonical(data)).digest("hex").slice(0, 16);
}
for (const [lang, block] of Object.entries(languages)) {
  const typos = unknownKeys({ also: [], ...languages.en }, block, lang);
  if (typos.length) throw new Error(`languages.json: unknown keys: ${typos.join(", ")}`);
  const wrong = wrongPlaceholders(languages.en, block, lang);
  if (wrong.length) throw new Error(`languages.json: other placeholders than in English: ${wrong.join(", ")}`);
  const texts = withFallback(languages.en.integration, block.integration);
  // The same limits can be set for a species and for a single plant, so their labels are only written once
  const { section, section_hint, fields } = withFallback(languages.en.limits, block.limits);
  Object.assign(texts.options.step.add_species.data, fields);
  for (const { plant } of [texts.config.step, texts.config_subentries.plant.step]) {
    plant.sections = { own_limits: { name: section, description: section_hint, data: fields } };
  }
  // The first setup uses the same import and the same access to Open Plantbook as the options
  const { config: { step: first, error }, options } = texts;
  const { settings, import_database, import_done } = options.step;
  first.start.menu_options = { import_database: import_database.title, ...first.start.menu_options };
  first.import_database = { ...import_database, ...first.import_database };
  first.import_done = import_done;
  const { plantbook_client_id, plantbook_client_secret } = settings.data;
  first.plantbook_access.data = { plantbook_client_id, plantbook_client_secret };
  error.database_invalid = options.error.database_invalid;
  for (const code of [lang, ...(block.also ?? [])]) {
    writeFileSync(new URL(`${code}.json`, out), JSON.stringify(texts, null, 2) + "\n");
  }

  const words = withFallback(languages.en.blueprint, block.blueprint);
  // "Moisture: too low", one entry for each value and direction
  for (const value of ["moisture", "conductivity", "temperature", "illuminance", "battery"]) {
    for (const side of ["low", "high"]) {
      words[`${value}_${side}`] = `${words[value]}: ${words[side][0].toLowerCase()}${words[side].slice(1)}`;
    }
  }
  const yaml = blueprint.replace(/\[\[(\w+)\]\]/g, (_, key) => {
    if (key === "LANG") return lang;
    if (!(key in words)) throw new Error(`src/blueprint.yaml: no text for ${key}`);
    return JSON.stringify(words[key]);
  });
  const file = `# Generated by "npm run build" from src/blueprint.yaml and languages.json, do not edit.\n${
    yaml.replace("{{CHECKSUM}}", checksum(yaml))}`;
  writeFileSync(new URL(`plant_notifications_${lang}.yaml`, blueprints), file);
  for (const code of [lang, ...(block.also ?? [])]) writeFileSync(new URL(`${code}.yaml`, shipped), file);
}

await build({
  absWorkingDir: new URL(".", root).pathname,
  entryPoints: ["src/index.js"],
  outfile: "custom_components/plant_manager/www/plant-manager-card.js",
  bundle: true,
  format: "esm",
  charset: "utf8",
  define: { __VERSION__: JSON.stringify(version) },
  target: "es2021",
  banner: { js: `// Plant Manager Card ${version} – generated by "npm run build", do not edit. Source: src/ and languages.json` },
});
console.log(`Built ${version}, languages: ${Object.keys(languages).join(", ")}`);
