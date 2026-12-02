#!/usr/bin/env node
/**
 * scripts/atlas/prerender.mjs — render every redesigned page to real HTML.
 *
 * Each page is a <main data-atlas-page="NAME" data-root="../"> whose view lives in
 * docs/js/atlas-*.js. This script runs those same views against the current
 * generated data under docs/ and writes the markup between
 *   <!-- gaia:atlas-start --> and <!-- gaia:atlas-end -->
 * so each build ships complete pages; the browser then hydrates them in place.
 *
 * Usage:
 *   node scripts/atlas/prerender.mjs            write
 *   node scripts/atlas/prerender.mjs --check    exit 1 if a page is stale
 *   node scripts/atlas/prerender.mjs --docs DIR [--only SUB] [--data DIR] [--graph FILE] [--named-index FILE]
 *                                               render a docs tree elsewhere, reading data from DIR;
 *                                               --graph and --named-index override the individual inputs
 *
 * Called by scripts/build_docs.py (step "atlas-pages"). It reads only local files:
 * the page's fetch is mapped onto the docs tree and anything else is refused.
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const check = args.includes('--check');
const docsFlag = args.indexOf('--docs');
const docs = path.resolve(docsFlag >= 0 ? args[docsFlag + 1] : path.join(here, '..', '..', 'docs'));
// Data may live in a different tree than the pages (the profile generator renders
// into a scratch directory but reads the committed graph and API files).
const dataFlag = args.indexOf('--data');
const dataRoot = path.resolve(dataFlag >= 0 ? args[dataFlag + 1] : docs);

// --graph FILE stands in for graph/gaia.json. The profile generator runs before the build
// copies the assembled graph into docs/graph/, so it reads the assembled file itself
// (registry/gaia.json) rather than the copy a previous build left behind.
const graphFlag = args.indexOf('--graph');
const graphFile = graphFlag >= 0 ? path.resolve(args[graphFlag + 1]) : '';
const namedFlag = args.indexOf('--named-index');
const namedFile = namedFlag >= 0 ? path.resolve(args[namedFlag + 1]) : '';

// --only DIR renders just that subtree of the docs tree (the profile generator uses it).
const onlyFlag = args.indexOf('--only');
const walkRoot = onlyFlag >= 0 ? path.join(docs, args[onlyFlag + 1]) : docs;

const START = '<!-- gaia:atlas-start -->';
const END = '<!-- gaia:atlas-end -->';
const SKIP = new Set(['og', 'assets', 'api', 'badges', 'archive', 'node_modules']);

function walk(dir, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!SKIP.has(entry.name)) walk(path.join(dir, entry.name), out);
    } else if (entry.name.endsWith('.html')) {
      out.push(path.join(dir, entry.name));
    }
  }
  return out;
}

const jsonCache = new Map();
function readData(relative) {
  const clean = relative.split('?')[0].replace(/^(\.\.\/)+/, '').replace(/^\//, '');
  if (/^[a-z]+:/i.test(clean) || clean.includes('..')) throw new Error('prerender refuses non-local data: ' + relative);
  if (!jsonCache.has(clean)) {
    const override = clean === 'graph/gaia.json' ? graphFile : clean === 'graph/named/index.json' ? namedFile : '';
    const file = override || path.join(dataRoot, clean);
    jsonCache.set(clean, fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : null);
  }
  return jsonCache.get(clean);
}

function fakeFetch(resource) {
  let body;
  try { body = readData(String(resource)); } catch (error) { return Promise.reject(error); }
  return Promise.resolve({
    ok: body !== null,
    status: body === null ? 404 : 200,
    json: () => Promise.resolve(JSON.parse(body)),
    text: () => Promise.resolve(body),
  });
}

const scriptCache = new Map();
function loadScript(name) {
  if (!scriptCache.has(name)) {
    const file = path.join(docs, 'js', name);
    const source = fs.existsSync(file) ? file : path.join(here, '..', '..', 'docs', 'js', name);
    scriptCache.set(name, new vm.Script(fs.readFileSync(source, 'utf8'), { filename: source }));
  }
  return scriptCache.get(name);
}

async function renderPage(file) {
  const text = fs.readFileSync(file, 'utf8');
  const main = text.match(/<main\b[^>]*\bdata-atlas-page="([^"]+)"[^>]*>/);
  if (!main) return null;
  const tag = main[0];
  const root = (tag.match(/\bdata-root="([^"]*)"/) || [, ''])[1];
  const arg = (tag.match(/\bdata-atlas-arg="([^"]*)"/) || [, ''])[1];
  const names = [...text.matchAll(/<script\b[^>]*\bsrc="[^"]*\/?js\/((?:atlas-[\w-]+|evidence-provenance|tm-config)\.js)[^"]*"/g)].map((m) => m[1]);
  const sandbox = { console, fetch: fakeFetch, URL, Promise, Math, JSON, Date, GAIA_ATLAS_ARG: arg };
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  for (const name of names) loadScript(name).runInContext(context);
  if (!sandbox.GaiaAtlas) throw new Error('atlas-core.js is not loaded by ' + file);

  const out = await sandbox.GaiaAtlas.renderStatic(main[1], root);
  const slots = typeof out === 'string' ? { '': out } : out;
  let next = text;
  for (const [name, markup] of Object.entries(slots)) {
    const start = name ? START.replace(' -->', ':' + name + ' -->') : START;
    const end = name ? END.replace(' -->', ':' + name + ' -->') : END;
    if (!next.includes(start) || !next.includes(end)) throw new Error('missing atlas markers ' + start + ' in ' + file);
    next = next.slice(0, next.indexOf(start) + start.length) + '\n' + markup.trim() + '\n' + next.slice(next.indexOf(end));
  }
  // The registry snapshot date, for the page's own "live data did not load" fallback.
  const stamped = tag.replace(/\s+data-snapshot="[^"]*"/, '').replace(/>$/, ' data-snapshot="' + (await snapshotDate()) + '">');
  next = next.replace(tag, stamped);
  return { changed: next !== text, next };
}

let snapshot = null;
/** Newest named-skill update in the registry, as the pages themselves compute it. */
function snapshotDate() {
  if (!snapshot) {
    const sandbox = { console, fetch: fakeFetch, URL, Promise, Math, JSON, Date };
    sandbox.window = sandbox;
    loadScript('atlas-core.js').runInContext(vm.createContext(sandbox));
    snapshot = sandbox.GaiaAtlas.registry().then((registry) => String(registry.counts.snapshot || '').slice(0, 10));
  }
  return snapshot;
}

let stale = 0;
let pages = 0;
for (const file of walk(walkRoot, []).sort()) {
  let result;
  try {
    result = await renderPage(file);
  } catch (error) {
    console.error('atlas prerender failed for ' + path.relative(docs, file) + ': ' + (error && error.stack || error));
    process.exit(2);
  }
  if (!result) continue;
  pages += 1;
  if (!result.changed) continue;
  stale += 1;
  if (check) console.log('diff docs/' + path.relative(docs, file).split(path.sep).join('/') + ' (atlas prerender)');
  else fs.writeFileSync(file, result.next);
}
if (!check) console.log('atlas prerender: ' + pages + ' page(s), ' + stale + ' updated');
process.exit(check && stale ? 1 : 0);
