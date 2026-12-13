import test from "node:test";
import assert from "node:assert/strict";
import { runAgent } from "../src/agent.mjs";
import { loadCourses } from "../src/data.mjs";

const courses = loadCourses();
const today = new Date("2026-12-14T10:00:00Z");
const call = (name, args, id = "c1") => ({ id, type: "function", function: { name, arguments: JSON.stringify(args) } });
const toolReply = (...calls) => ({ content: "", toolCalls: calls });
const text = (content) => ({ content, toolCalls: [] });
function script(...replies) {
  let i = 0; const seen = [];
  const fn = async (messages) => { seen.push(structuredClone(messages)); return replies[Math.min(i++, replies.length - 1)]; };
  fn.seen = seen;
  return fn;
}
const run = (q, f) => runAgent(q, { chatFn: f, courses, today });

test("an invented exam date is caught and the model is asked to rewrite it", async () => {
  const f = script(toolReply(call("get_course_info", { course_id: "AI101" })), text("The AI101 exam is on 2026-05-05."), text("The AI101 exam is on 2026-12-18."));
  const r = await run("When is the AI101 exam?", f);
  assert.equal(r.status, "ok");
  assert.match(r.answer, /2026-12-18/);
  assert.ok(r.trace.some((t) => t.step === "grounding" && t.ok === false));
  assert.match(f.seen[2].at(-1).content, /2026-05-05/);
});
test("an answer that stays ungrounded after one rewrite is refused", async () => {
  const f = script(toolReply(call("get_course_info", { course_id: "AI101" })), text("Exam on 2026-05-05."), text("Exam on 2026-06-06."));
  const r = await run("When is the AI101 exam?", f);
  assert.equal(r.status, "ungrounded");
});
test("invented credits are caught", async () => {
  const f = script(toolReply(call("get_course_info", { course_id: "AI101" })), text("AI101 is worth 9 credits."), text("AI101 is worth 5 credits."));
  const r = await run("How many credits is AI101?", f);
  assert.equal(r.status, "ok");
  assert.match(r.answer, /5 credits/);
});
test("today's date and day counts from the tool are accepted", async () => {
  const f = script(toolReply(call("days_until", { date: "2026-12-18" })), text("That is 4 days from today (2026-12-14)."));
  const r = await run("How many days until 2026-12-18?", f);
  assert.equal(r.status, "ok");
});
test("a past date is described with the positive number of days", async () => {
  const f = script(toolReply(call("days_until", { date: "2026-12-11" })), text("2026-12-11 was 3 days ago."));
  const r = await run("How many days since 2026-12-11?", f);
  assert.equal(r.status, "ok");
});
test("answers without tool use are not checked for course values", async () => {
  const r = await run("What is a syllabus?", script(text("A syllabus lists topics, e.g. 12 weeks of lectures.")));
  assert.equal(r.status, "ok");
});
