import { getCourseInfo, getCourseDeadlines, daysUntil } from "./data.mjs";
import { validateCourseId, validateIsoDate } from "./validate.mjs";

/**
 * Week 13: tools exposed to the LLM.
 * Each tool has a JSON schema (sent to the model), a strict validator (run in code
 * BEFORE execution, because the model may send anything) and an execute function.
 * Tool results are plain objects; failures are returned as { error } so the model
 * can report them instead of inventing data.
 */

function checkObject(args, allowed) {
  if (args === null || typeof args !== "object" || Array.isArray(args)) {
    return { ok: false, reason: "arguments must be a JSON object" };
  }
  for (const k of Object.keys(args)) {
    if (!allowed.includes(k)) return { ok: false, reason: `unexpected argument: ${k}` };
  }
  return { ok: true };
}

const courseIdSchema = {
  type: "object",
  properties: { course_id: { type: "string", description: "Course code such as AI101, ML201 or DB210" } },
  required: ["course_id"],
  additionalProperties: false,
};

function validateCourseArgs(args) {
  const o = checkObject(args, ["course_id"]);
  if (!o.ok) return o;
  const c = validateCourseId(args.course_id);
  return c.ok ? { ok: true, value: { course_id: c.value } } : c;
}

export const TOOLS = {
  get_course_info: {
    description: "Look up a course in the university dataset: title, number of credits and exam date. Use for any question about a specific course.",
    parameters: courseIdSchema,
    validate: validateCourseArgs,
    execute: ({ course_id }, ctx) => getCourseInfo(course_id, ctx.courses),
  },
  get_course_deadlines: {
    description: "List assignment/quiz deadlines of a course, sorted by date. Use for questions about what is due and when.",
    parameters: courseIdSchema,
    validate: validateCourseArgs,
    execute: ({ course_id }, ctx) => getCourseDeadlines(course_id, ctx.courses),
  },
  days_until: {
    description: "Number of whole days from today to a date (negative if the date is in the past). Always use this for date arithmetic instead of computing it yourself.",
    parameters: {
      type: "object",
      properties: { date: { type: "string", description: "Date in YYYY-MM-DD format" } },
      required: ["date"],
      additionalProperties: false,
    },
    validate(args) {
      const o = checkObject(args, ["date"]);
      if (!o.ok) return o;
      const d = validateIsoDate(args.date);
      return d.ok ? { ok: true, value: { date: d.value } } : d;
    },
    execute: ({ date }, ctx) => ({ date, days: daysUntil(date, ctx.today) }),
  },
};

/** Tool definitions in the OpenAI-compatible `tools` format. */
export function toolSchemas() {
  return Object.entries(TOOLS).map(([name, t]) => ({
    type: "function",
    function: { name, description: t.description, parameters: t.parameters },
  }));
}

/**
 * Safely run one tool call requested by the model.
 * Order: known tool? -> arguments parse as JSON? -> arguments valid? -> execute (try/catch).
 * Never throws. Returns { ok, result } or { ok:false, kind, error }.
 */
export function runTool(name, rawArgs, ctx) {
  if (typeof name !== "string" || !Object.hasOwn(TOOLS, name)) {
    return { ok: false, kind: "unknown_tool", error: `Unknown tool: ${String(name).slice(0, 50)}` };
  }
  let args = rawArgs;
  if (typeof rawArgs === "string") {
    try { args = rawArgs.trim() === "" ? {} : JSON.parse(rawArgs); }
    catch { return { ok: false, kind: "invalid_arguments", error: "Arguments are not valid JSON" }; }
  }
  const tool = TOOLS[name];
  const v = tool.validate(args);
  if (!v.ok) return { ok: false, kind: "invalid_arguments", error: `Invalid arguments: ${v.reason}` };
  try {
    const result = tool.execute(v.value, ctx);
    if (result && result.error) return { ok: false, kind: "not_found", error: result.error };
    return { ok: true, result, args: v.value };
  } catch (e) {
    return { ok: false, kind: "tool_failed", error: `Tool failed: ${String(e?.message ?? e).slice(0, 100)}` };
  }
}
