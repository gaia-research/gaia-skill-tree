// A different host on purpose: one JSON line per event, times in epoch milliseconds,
// structured results, other tool names, and the worker named beside the call.

import type { SkillObservation } from "../../src/index.js";
import { Observer, rec, str } from "./shared.js";

export function genericMock(jsonl: string, agentsReported: boolean): SkillObservation[] {
  const seenBy = new Observer("generic-host", "1.0.0");
  for (const line of jsonl.split("\n")) {
    if (line.trim() === "") continue;
    const e = rec(JSON.parse(line));
    const at = new Date(Number(e.ts)).toISOString();
    const args = rec(e.args);
    const seen = { at, ...(agentsReported ? { agentId: e.worker === "main" ? null : (str(e.worker) ?? null) } : {}) };
    if (e.type === "session_shutdown") seenBy.ended(at);
    else if (e.type === "skill_expanded") seenBy.expanded(str(e.name) ?? "", { at });
    else if (e.type === "tool_execution_end" && e.ok === true) {
      if (e.toolName === "skill_summon") seenBy.summon(rec(rec(e.result).structuredContent), seen);
      else if (e.toolName === "read_file" && args.range === undefined) seenBy.read(str(args.path) ?? "", seen);
    }
  }
  return seenBy.out;
}
