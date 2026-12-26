// Which published skill is this one? Only two things prove it, and both must be
// taken at the revision of the canon being drawn: the same SKILL.md bytes, or the
// same published route. A name proves nothing; it can only be offered as "possibly".

import { byText } from "./hash.js";
import { withoutEndSlashes } from "./text.js";
import type { CanonNamed, CanonSnapshot, IdentityPins, PlausibleCandidate, VerifiedMatch } from "./types.js";

export type IdentityClaim = {
  sha256?: string | undefined;
  sourceUrl?: string | undefined;
  repoUrl?: string | undefined;
  ref?: string | undefined;
  subpath?: string | undefined;
};

export type Verdict =
  | VerifiedMatch
  /** Proven to be this published skill, which has no capability to sit on yet. */
  | { kind: "unclassified"; namedId: string }
  | null;

export type CanonMatcher = {
  /** False when the pins describe another revision: then nothing can be verified. */
  readonly pinsMatch: boolean;
  verify(claim: IdentityClaim): Verdict;
  propose(skill: { rawName: string; description?: string | undefined; pluginName?: string | undefined }): PlausibleCandidate[];
};

const MAX_CANDIDATES = 5;
/** The threshold and word rule of `gaia scan` (src/gaia_cli/scanner.py). */
const OVERLAP = 0.15;
const STOPWORDS = new Set(
  ("and are for from that the was were with this you your skill gaia use when user asks can will run based " +
    "new all any each has have its not but also").split(" "),
);

export function canonMatcher(canon: CanonSnapshot, pins: IdentityPins): CanonMatcher {
  const pinsMatch = pins.revision === canon.revision;
  const named = new Map(canon.named.map((n) => [n.id, n]));
  const generics = new Set(canon.generics.map((g) => g.id));
  const byHash = new Map<string, string[]>();
  const byRoute = new Map<string, string[]>();
  if (pinsMatch) {
    for (const [id, pin] of Object.entries(pins.skills)) {
      if (!named.has(id)) continue;
      if (pin.skillSha256) push(byHash, pin.skillSha256, id);
      const route = pin.sourceUrl === null ? undefined : routeOfUrl(pin.sourceUrl);
      if (route) push(byRoute, route, id);
    }
  }
  const words = canon.generics.map((g) => ({ id: g.id, words: wordSet(`${g.id} ${g.name} ${g.description ?? ""}`) }));

  // Two published skills with one route or one hash: neither is proven.
  const only = (ids: string[] | undefined): CanonNamed | undefined => (ids?.length === 1 ? named.get(ids[0]!) : undefined);

  return {
    pinsMatch,
    verify(claim) {
      const same = claim.sha256 === undefined ? undefined : only(byHash.get(claim.sha256));
      const routed = same ? undefined : routesOf(claim).map((r) => only(byRoute.get(r))).find((n) => n !== undefined);
      const found = same ?? routed;
      if (!found) return null;
      if (found.genericRef === null || !generics.has(found.genericRef)) return { kind: "unclassified", namedId: found.id };
      const pinned = pins.skills[found.id]?.skillSha256;
      return {
        kind: "verified",
        namedId: found.id,
        genericRef: found.genericRef,
        treeRevision: canon.revision,
        basis: same ? "content-pin" : "source-route",
        // A hash that agreed would have matched above, unless two skills share it.
        content: same ? "same" : pinned && claim.sha256 ? (pinned === claim.sha256 ? "same" : "differs") : "unknown",
      };
    },
    propose({ rawName, description, pluginName }) {
      const out = new Map<string, PlausibleCandidate>();
      const add = (genericRef: string, basis: PlausibleCandidate["basis"], namedId?: string): void => {
        const key = `${genericRef}|${namedId ?? ""}`;
        if (!out.has(key)) out.set(key, { genericRef, ...(namedId ? { namedId } : {}), basis });
      };
      const byName = (text: string, basis: "name" | "plugin-name"): void => {
        const wanted = plain(text);
        if (wanted === "") return;
        for (const n of canon.named) {
          if (n.genericRef !== null && generics.has(n.genericRef) && (plain(n.id.split("/").pop()!) === wanted || plain(n.name) === wanted)) {
            add(n.genericRef, basis, n.id);
          }
        }
        for (const g of canon.generics) if (plain(g.id) === wanted || plain(g.name) === wanted) add(g.id, basis);
      };
      byName(rawName, "name");
      if (pluginName !== undefined) byName(pluginName, "plugin-name");
      if (out.size === 0) {
        const mine = wordSet(`${rawName} ${description ?? ""}`);
        const scored = words
          .map((g) => ({ id: g.id, score: mine.size === 0 ? 0 : [...mine].filter((w) => g.words.has(w)).length / mine.size }))
          .filter((g) => g.score >= OVERLAP)
          .sort((a, b) => b.score - a.score || byText(a.id, b.id));
        for (const g of scored) add(g.id, "word-overlap");
      }
      return [...out.values()].slice(0, MAX_CANDIDATES);
    },
  };
}

function routesOf(claim: IdentityClaim): string[] {
  const out: string[] = [];
  const direct = claim.sourceUrl === undefined ? undefined : routeOfUrl(claim.sourceUrl);
  if (direct) out.push(direct);
  if (claim.repoUrl !== undefined && claim.ref !== undefined && claim.subpath !== undefined) {
    const repo = /^https:\/\/github\.com\/([^/]+\/[^/]+?)(?:\.git)?\/?$/i.exec(claim.repoUrl);
    if (repo) out.push(route(repo[1]!, `${claim.ref}/${claim.subpath}`));
  }
  return out;
}

/** A GitHub address of one skill as repository, ref and folder. A bare repository
 * address names many skills, so it is not a route. */
function routeOfUrl(url: string): string | undefined {
  const page = /^https:\/\/github\.com\/([^/]+\/[^/]+)\/(?:blob|tree)\/(.+)$/i.exec(url);
  const raw = /^https:\/\/raw\.githubusercontent\.com\/([^/]+\/[^/]+)\/(.+)$/i.exec(url);
  const found = page ?? raw;
  return found ? route(found[1]!, found[2]!) : undefined;
}

function route(repo: string, refAndPath: string): string {
  return `${repo.toLowerCase()}|${withoutEndSlashes(refAndPath).replace(/\/SKILL\.md$/, "")}`;
}

function push(map: Map<string, string[]>, key: string, id: string): void {
  const ids = map.get(key);
  if (ids) ids.push(id);
  else map.set(key, [id]);
}

const plain = (text: string): string => text.toLowerCase().replace(/^\//, "").replace(/[-_\s]+/g, " ").trim();

function wordSet(text: string): Set<string> {
  return new Set((text.slice(0, 4000).toLowerCase().match(/[a-z]{3,}/g) ?? []).filter((w) => !STOPWORDS.has(w)));
}
