// Events shaped like Claude Code's Mods hooks: a tool result is JSON inside a string,
// a read is a `file_path`, and a subagent is an `agentId` on the input.

import type { SkillObservation } from "../../src/index.js";
import { Observer, rec, str } from "./shared.js";

const SUMMON = /^mcp__(?:plugin_skill-heaven_)?skill-summon__summon$/;

export function claudeMock(events: readonly unknown[], agentsReported: boolean): SkillObservation[] {
  const seenBy = new Observer("claude-code", "2.1.294");
  for (const value of events) {
    const e = rec(value);
    const input = rec(e.input);
    const at = str(e.at) ?? "";
    const seen = { at, ...(agentsReported ? { agentId: str(input.agentId) ?? null } : {}) };
    if (e.hook === "session.end") seenBy.ended(at);
    else if (e.hook === "skill.prompt") {
      // This event never says which agent it was for.
      const skill = str(input.skill);
      if (skill !== undefined) seenBy.expanded(skill, { at });
    } else if (e.hook === "tool.call") {
      const output = rec(e.output);
      const tool = str(input.tool) ?? "";
      if (output.isError === true || output.deny !== undefined) continue;
      if (SUMMON.test(tool)) seenBy.summon(rec(parsed(output.result)), seen);
      else if (tool === "Read" && input.offset === undefined && input.limit === undefined) seenBy.read(str(input.file_path) ?? "", seen);
    }
  }
  return seenBy.out;
}

function parsed(value: unknown): unknown {
  try {
    return typeof value === "string" ? JSON.parse(value) : undefined;
  } catch {
    return undefined;
  }
}
