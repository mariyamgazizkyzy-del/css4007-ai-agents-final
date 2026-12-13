import { chat, LLMError } from "./llm.mjs";
import { loadCourses } from "./data.mjs";
import { validateUserInput } from "./validate.mjs";
import { buildAgentMessages, TOOL_REMINDER } from "./prompts.mjs";
import { toolSchemas, runTool } from "./tools.mjs";

const COURSE_CODE = /\b[A-Za-z]{2,4}\d{3}\b/;
const MAX_CALLS_PER_STEP = 4;

/** Values in the final answer (dates, credits, day counts) must come from tool results, the question, or today's date. */
function ungroundedValues(answer, toolCalls, question, today) {
  const ok = toolCalls.filter((t) => t.ok);
  if (ok.length === 0) return [];
  const facts = JSON.stringify(ok.map((t) => t.result)) + " " + question + " " + today.toISOString().slice(0, 10);
  const bad = [];
  for (const d of answer.match(/\b\d{4}-\d{2}-\d{2}\b/g) ?? []) if (!facts.includes(d)) bad.push(d);
  for (const m of answer.matchAll(/(\d+)\s*credits?\b/gi)) if (!facts.includes(`"credits":${m[1]}`)) bad.push(`${m[1]} credits`);
  for (const m of answer.matchAll(/(\d+)\s*days?\b/gi)) if (!facts.includes(`"days":${m[1]}`) && !facts.includes(`"days":-${m[1]}`)) bad.push(`${m[1]} days`);
  return bad;
}
function parseArgs(raw) { if (typeof raw !== "string") return raw; try { return JSON.parse(raw); } catch { return raw.slice(0, 200); } }

/**
 * Week 13 agent loop:
 *   user request -> LLM (tools registered) -> tool call? -> validate args -> execute -> log
 *   -> tool result back to the LLM -> ... -> final answer grounded in tool results.
 * The LLM decides which tool to call; code validates and executes. Bounded by maxSteps.
 */
async function run(question, { chatFn = chat, courses, today = new Date(), maxSteps = 5 } = {}) {
  const trace = [];
  const inp = validateUserInput(question);
  if (!inp.ok) return { status: "invalid_input", answer: inp.reason, trace, toolCalls: [] };
  courses ??= loadCourses();
  const ctx = { courses, today };
  const tools = toolSchemas();
  const messages = buildAgentMessages(inp.value, today);
  const toolCalls = [];
  const needsData = COURSE_CODE.test(inp.value);
  let nudged = false;
  let regrounded = false;

  for (let step = 1; step <= maxSteps; step++) {
    let reply;
    try {
      reply = await chatFn(messages, { tools });
    } catch (e) {
      if (e instanceof LLMError) {
        trace.push({ step: "llm", n: step, error: e.kind });
        return { status: "llm_error", answer: `The language model is unavailable (${e.kind}). Try again later.`, trace, toolCalls };
      }
      throw e;
    }

    const calls = Array.isArray(reply.toolCalls) ? reply.toolCalls : [];
    if (calls.length === 0) {
      const text = typeof reply.content === "string" ? reply.content.trim() : "";
      trace.push({ step: "llm", n: step, tool_calls: 0 });
      // Guard: a question about a course must be answered from tool results, not from model memory.
      if (needsData && toolCalls.length === 0) {
        if (!nudged) {
          nudged = true;
          messages.push({ role: "assistant", content: text }, { role: "user", content: TOOL_REMINDER });
          trace.push({ step: "guard", reason: "course question answered without tools" });
          continue;
        }
        return { status: "ungrounded", answer: "I could not verify this with the course data, so I will not answer it.", trace, toolCalls };
      }
      if (!text) return { status: "invalid_output", answer: "The model returned an empty answer. Please try again.", trace, toolCalls };
      const bad = ungroundedValues(text, toolCalls, inp.value, today);
      if (toolCalls.some((t) => t.ok)) trace.push({ step: "grounding", ok: bad.length === 0, bad });
      if (bad.length) {
        if (!regrounded) {
          regrounded = true;
          messages.push({ role: "assistant", content: text },
            { role: "user", content: `Your answer contains values that are not in the tool results: ${bad.join(", ")}. Rewrite it using only the tool results.` });
          continue;
        }
        return { status: "ungrounded", answer: "I could not produce an answer that matches the course data.", trace, toolCalls };
      }
      return { status: "ok", answer: text, trace, toolCalls };
    }

    trace.push({ step: "llm", n: step, tool_calls: calls.length });
    messages.push(reply.message ?? { role: "assistant", content: reply.content ?? "", tool_calls: calls });
    for (const [i, call] of calls.entries()) {
      const id = call.id ?? `call_${step}_${i}`;
      const name = call.function?.name;
      let outcome;
      if (i >= MAX_CALLS_PER_STEP) {
        outcome = { ok: false, kind: "too_many_calls", error: `At most ${MAX_CALLS_PER_STEP} tool calls per step` };
      } else {
        outcome = runTool(name, call.function?.arguments, ctx);
      }
      const record = { tool: name, args: outcome.args ?? parseArgs(call.function?.arguments), ok: outcome.ok,
        ...(outcome.ok ? { result: outcome.result } : { kind: outcome.kind, error: outcome.error }) };
      toolCalls.push(record);
      trace.push({ step: "tool_call", ...record });
      messages.push({ role: "tool", tool_call_id: id,
        content: JSON.stringify(outcome.ok ? outcome.result : { error: outcome.error }) });
    }
  }
  trace.push({ step: "stop", reason: "step_limit" });
  return { status: "step_limit", answer: "I could not finish within the step limit. Please simplify the question.", trace, toolCalls };
}

/** Public entry point. Pass `logger` (e.g. appendLog) to record the tool execution log. */
export async function runAgent(question, opts = {}) {
  const result = await run(question, opts);
  if (opts.logger) {
    try {
      opts.logger({
        ts: new Date().toISOString(),
        goal: typeof question === "string" ? question : String(question),
        status: result.status,
        tool_calls: result.toolCalls,
        trace: result.trace,
      });
    } catch { /* logging must never break the agent */ }
  }
  return result;
}
