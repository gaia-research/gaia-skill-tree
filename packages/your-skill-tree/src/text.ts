// Every name, description, address and path here came from a skill, a repository,
// a tool or a model. This makes it plain bounded text; a painter still escapes it.

// eslint-disable-next-line no-control-regex
const ANSI = /\u001b(?:\[[0-?]*[ -/]*[@-~]|\][^\u0007\u001b]*(?:\u0007|\u001b\\)?|[@-Z\\-_])/g;
// eslint-disable-next-line no-control-regex
const CONTROLS = /[\u0000-\u001f\u007f-\u009f\u2028\u2029]/g;
const INVISIBLE = /[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]/g;
/** Glyphs only Skill Heaven's own renderer may draw. */
const RESERVED: Readonly<Record<string, string>> = { "◇": "*", "◆": "*", "‹": "<", "›": ">", "×": "x" };

export const NAME_LIMIT = 80;
export const DESCRIPTION_LIMIT = 280;
const ADDRESS_LIMIT = 400;

export function displayText(value: string, limit: number = NAME_LIMIT): string {
  // Cut first: a hostile value may be megabytes long.
  const text = value
    .slice(0, limit * 8)
    .replace(ANSI, "")
    .replace(INVISIBLE, "")
    .replace(CONTROLS, " ")
    .replace(/[◇◆‹›×]/g, (glyph) => RESERVED[glyph]!)
    .replace(/\s+/g, " ")
    .trim();
  const chars = Array.from(text);
  return chars.length > limit ? `${chars.slice(0, limit - 1).join("")}…` : text;
}

/** An https address without credentials, query or fragment; anything else is dropped. */
export function safeUrl(value: string | undefined): string | undefined {
  if (value === undefined || value.length > ADDRESS_LIMIT) return undefined;
  const match = /^https:\/\/([a-z0-9.-]+(?::\d+)?)((?:\/[A-Za-z0-9._~!$&'()*+,;=:@%-]*)*)(?:[?#].*)?$/i.exec(value);
  if (!match || hasDotSegment(match[2]!)) return undefined;
  return `https://${match[1]!.toLowerCase()}${withoutEndSlashes(match[2]!)}`;
}

/** A relative path inside a repository, or undefined if it could point outside it. */
export function safeSubpath(value: string | undefined): string | undefined {
  if (value === undefined || value.length > ADDRESS_LIMIT || /[\\\u0000-\u001f<>"]/.test(value)) return undefined;
  if (value.startsWith("/") || hasDotSegment(value)) return undefined;
  return withoutEndSlashes(value.replace(/^\.\//, ""));
}

export function safeRef(value: string | undefined): string | undefined {
  return value !== undefined && /^[A-Za-z0-9][A-Za-z0-9._/@+-]{0,199}$/.test(value) && !value.includes("..") ? value : undefined;
}

export function safeSha256(value: string | undefined): string | undefined {
  return value !== undefined && /^[a-f0-9]{64}$/.test(value) ? value : undefined;
}

/** A loop, because /\/+$/ takes quadratic time on a long run of slashes. */
export function withoutEndSlashes(value: string): string {
  let end = value.length;
  while (end > 0 && value[end - 1] === "/") end--;
  return value.slice(0, end);
}

function hasDotSegment(path: string): boolean {
  return path.split("/").some((part) => /^(?:\.|%2e){2}$/i.test(part));
}
