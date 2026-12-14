const APP = "https://raw.githubusercontent.com/GameRax-Games/Brain-X-AI/main/index.html";
const SUPABASE_URL = "https://uqzpeolvxgchuyejuytc.supabase.co";
const MAX_TASK_LENGTH = 4000;

const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status,
  headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" }
});

const TOOL_CATALOG = [
  { name: "calculator", description: "Safely evaluates arithmetic: +, -, *, /, ^ and parentheses." },
  { name: "unit_convert", description: "Converts common length, mass, and temperature units." },
  { name: "clock", description: "Returns the current date and time, optionally in a requested IANA timezone." },
  { name: "wikipedia_search", description: "Looks up an English Wikipedia article and returns a short attributed extract." },
  { name: "text_analyze", description: "Counts words, characters, sentences, and estimated reading time." },
  { name: "memory_save", description: "Saves a short memory only when the signed-in user explicitly asks." },
  { name: "memory_list", description: "Lists only the signed-in user’s saved memories." },
  { name: "memory_delete", description: "Deletes one of the signed-in user’s saved memories by label." },
  { name: "task_plan", description: "Runs up to five explicit, read-only tool steps in order." },
  { name: "file_analyze", description: "Inspects small text, JSON, CSV, and source-code files without executing or storing their contents." }
];

async function verifyUser(request) {
  const authorization = request.headers.get("authorization") || "";
  const apiKey = request.headers.get("apikey") || "";
  if (!authorization.startsWith("Bearer ") || !apiKey) return null;
  try {
    const response = await fetch(SUPABASE_URL + "/auth/v1/user", {
      headers: { authorization, apikey: apiKey, accept: "application/json" }
    });
    if (!response.ok) return null;
    const user = await response.json();
    return user && typeof user.id === "string" ? { id: user.id, accessToken: authorization.slice(7) } : null;
  } catch {
    return null;
  }
}

async function memoryRequest(user, method, query = "", payload = null) {
  const headers = {
    apikey: SUPABASE_KEY,
    authorization: "Bearer " + user.accessToken,
    accept: "application/json"
  };
  if (payload !== null) headers["content-type"] = "application/json";
  if (method === "POST" || method === "DELETE") headers.prefer = "return=representation";

  const response = await fetch(SUPABASE_URL + "/rest/v1/agent_memories" + query, {
    method,
    headers,
    body: payload === null ? undefined : JSON.stringify(payload)
  });
  const raw = await response.text();
  let result = [];
  if (raw) {
    try { result = JSON.parse(raw); }
    catch { throw new Error("The memory service returned an unreadable response."); }
  }
  if (!response.ok) {
    const message = result?.message || result?.hint || "Memory request failed.";
    throw new Error(String(message).slice(0, 220));
  }
  return result;
}

async function saveMemory(user, label, content) {
  const cleanLabel = String(label || "").trim();
  const cleanContent = String(content || "").trim();
  if (!cleanLabel || cleanLabel.length > 80) throw new Error("Memory label must be 1–80 characters.");
  if (!cleanContent || cleanContent.length > 1000) throw new Error("Memory content must be 1–1,000 characters.");
  if (/\b(password|passcode|api[ _-]?key|access[ _-]?token|private[ _-]?key|secret|credit[ _-]?card|bank[ _-]?account)\b/i.test(cleanLabel + " " + cleanContent)) {
    throw new Error("For safety, Brain-X will not save passwords, credentials, or financial secrets.");
  }
  const inserted = await memoryRequest(user, "POST", "", {
    user_id: user.id, label: cleanLabel, content: cleanContent
  });
  return inserted[0] || null;
}

async function listMemories(user) {
  const params = new URLSearchParams({
    select: "id,label,content,created_at",
    user_id: "eq." + user.id,
    order: "created_at.desc",
    limit: "30"
  });
  return await memoryRequest(user, "GET", "?" + params.toString());
}

async function deleteMemory(user, label) {
  const params = new URLSearchParams({
    user_id: "eq." + user.id,
    label: "eq." + label,
    select: "id,label"
  });
  return await memoryRequest(user, "DELETE", "?" + params.toString());
}

function parseArithmetic(expression) {
  const compact = expression.replace(/\s+/g, "");
  const tokens = compact.match(/(?:\d+(?:\.\d*)?|\.\d+|[()+\-*/^])/g) || [];
  if (!compact || tokens.join("") !== compact || tokens.length > 120) {
    throw new Error("Please provide a basic arithmetic expression, such as 12 * (4 + 3).");
  }
  let index = 0;
  const peek = () => tokens[index];
  const take = () => tokens[index++];

  function primary() {
    const token = take();
    if (token === "(") {
      const value = sum();
      if (take() !== ")") throw new Error("There is a missing closing parenthesis.");
      return value;
    }
    if (token === undefined || !/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(token)) {
      throw new Error("The arithmetic expression is not valid.");
    }
    return Number(token);
  }
  function power() {
    let value;
    if (peek() === "+") { take(); value = power(); }
    else if (peek() === "-") { take(); value = -power(); }
    else value = primary();
    if (peek() === "^") { take(); value = Math.pow(value, power()); }
    return value;
  }
  function product() {
    let value = power();
    while (peek() === "*" || peek() === "/") {
      const operator = take();
      const right = power();
      if (operator === "/" && right === 0) throw new Error("Division by zero is not defined.");
      value = operator === "*" ? value * right : value / right;
    }
    return value;
  }
  function sum() {
    let value = product();
    while (peek() === "+" || peek() === "-") {
      const operator = take();
      const right = product();
      value = operator === "+" ? value + right : value - right;
    }
    return value;
  }
  const result = sum();
  if (index !== tokens.length || !Number.isFinite(result)) {
    throw new Error("The arithmetic expression is incomplete or outside the supported range.");
  }
  return result;
}

function findMathExpression(task) {
  const marker = task.match(/(?:calculate|compute|evaluate|solve|what\s+is)\s*[:\-]?\s*(.+)$/i);
  const expression = (marker ? marker[1] : task).replace(/[?=.!]+$/g, "").trim();
  return /[+\-*/^()]/.test(expression) ? expression : null;
}

const UNIT_GROUPS = {
  length: { mm:0.001, cm:0.01, m:1, meter:1, meters:1, km:1000, kilometer:1000, kilometers:1000, in:0.0254, inch:0.0254, inches:0.0254, ft:0.3048, foot:0.3048, feet:0.3048, yd:0.9144, yard:0.9144, yards:0.9144, mi:1609.344, mile:1609.344, miles:1609.344 },
  mass: { mg:0.000001, g:0.001, gram:0.001, grams:0.001, kg:1, kilogram:1, kilograms:1, lb:0.45359237, lbs:0.45359237, pound:0.45359237, pounds:0.45359237, oz:0.028349523125, ounce:0.028349523125, ounces:0.028349523125 }
};
function normalizeUnit(unit) { return unit.toLowerCase().replace(/°/g, "").replace(/\s+/g, ""); }

function convertUnits(value, fromRaw, toRaw) {
  const from = normalizeUnit(fromRaw), to = normalizeUnit(toRaw);
  const c = ["c", "celsius", "centigrade"], f = ["f", "fahrenheit"], k = ["k", "kelvin"];
  if ([...c,...f,...k].includes(from) && [...c,...f,...k].includes(to)) {
    let n = value;
    if (f.includes(from)) n = (value - 32) * 5 / 9;
    if (k.includes(from)) n = value - 273.15;
    if (c.includes(to)) return n;
    if (f.includes(to)) return n * 9 / 5 + 32;
    return n + 273.15;
  }
  for (const group of Object.values(UNIT_GROUPS)) {
    if (group[from] !== undefined && group[to] !== undefined) return value * group[from] / group[to];
  }
  throw new Error("That unit pair is not supported yet. Try length, mass, or temperature units.");
}

function tryConversion(task) {
  const match = task.match(/(?:convert\s+)?(-?(?:\d+\.?\d*|\.\d+))\s*([a-zA-Z°]+)\s+(?:to|in)\s+([a-zA-Z°]+)/i);
  if (!match) return null;
  const value = Number(match[1]), result = convertUnits(value, match[2], match[3]);
  return value + " " + match[2] + " = " + Number(result.toPrecision(10)) + " " + match[3];
}

function getTime(task) {
  const zoneMatch = task.match(/(?:in|for)\s+([A-Za-z_]+(?:\/[A-Za-z_+-]+)+)$/i);
  const zone = zoneMatch ? zoneMatch[1] : "UTC";
  try {
    const formatted = new Intl.DateTimeFormat("en", { dateStyle:"full", timeStyle:"long", timeZone:zone }).format(new Date());
    return "Current time: " + formatted + " (" + zone + ").";
  } catch {
    throw new Error("I could not recognize that timezone. Try UTC, Asia/Karachi, Europe/London, or America/New_York.");
  }
}

function analyzeText(task) {
  const match = task.match(/(?:count|analyze|analyse)\s+(?:the\s+)?(?:words|text|this text)\s*[:\-]?\s*([\s\S]+)/i);
  const text = match ? match[1].trim() : "";
  if (!text) return null;
  const words = text.match(/\b[\p{L}\p{N}’'-]+\b/gu) || [];
  const sentences = text.split(/[.!?]+/).filter(part => part.trim()).length;
  return "Text analysis:\n- Words: " + words.length + "\n- Characters: " + text.length + "\n- Sentences: " + sentences + "\n- Estimated reading time: about " + Math.max(1, Math.ceil(words.length / 200)) + " minute(s).";
}

async function searchWikipedia(task) {
  const query = task
    .replace(/^(?:search\s+(?:wikipedia\s+)?for|look\s+up|who\s+is|what\s+is|tell\s+me\s+about)\s+/i, "")
    .replace(/[?!.]+$/g, "").trim();
  if (!query) throw new Error("Please include a topic to look up.");
  const params = new URLSearchParams({
    action:"query", generator:"search", gsrsearch:query, gsrlimit:"3",
    prop:"extracts|info", exintro:"1", explaintext:"1", exchars:"1200",
    inprop:"url", format:"json", formatversion:"2"
  });
  const response = await fetch("https://en.wikipedia.org/w/api.php?" + params.toString(), {
    headers: { accept:"application/json", "api-user-agent":"BrainXAgent/0.1 (https://github.com/GameRax-Games/Brain-X-AI)" }
  });
  if (!response.ok) throw new Error("Wikipedia lookup is temporarily unavailable. Please try again.");
  const payload = await response.json();
  const pages = payload?.query?.pages || [];
  const page = pages.find(item => item.extract && item.title);
  if (!page) return "I could not find a useful English Wikipedia article for \"" + query + "\". Try a more specific topic.";
  const url = page.fullurl || "https://en.wikipedia.org/wiki/" + encodeURIComponent(page.title.replace(/ /g, "_"));
  const historyUrl = url + (url.includes("?") ? "&" : "?") + "action=history";
  return page.title + "\n\n" + String(page.extract).slice(0, 1800) + "\n\nSource: " + url + "\nArticle history and contributors: " + historyUrl + "\nText license: CC BY-SA 4.0 (see the article history and license terms).\nNote: This is a short source extract, not independent verification.";
}

function parseCsvRows(input) {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;

  for (let index = 0; index < input.length; index++) {
    const character = input[index];
    if (quoted) {
      if (character === '"' && input[index + 1] === '"') {
        field += '"';
        index++;
      } else if (character === '"') {
        quoted = false;
      } else {
        field += character;
      }
      continue;
    }

    if (character === '"' && field.length === 0) {
      quoted = true;
    } else if (character === ",") {
      row.push(field);
      field = "";
    } else if (character === "\n" || character === "\r") {
      if (character === "\r" && input[index + 1] === "\n") index++;
      row.push(field);
      field = "";
      if (row.some(value => value.trim() !== "")) rows.push(row);
      row = [];
    } else {
      field += character;
    }
  }

  if (quoted) throw new Error("The CSV file contains an unclosed quoted field.");
  row.push(field);
  if (row.some(value => value.trim() !== "")) rows.push(row);
  if (rows.length > 5000) throw new Error("This CSV has more than 5,000 rows; use a smaller file for this first analyzer.");
  return rows;
}

function analyzeFileContent(filename, content) {
  const safeName = String(filename || "uploaded-file").split(/[\\/]/).pop().slice(0, 120);
  const extension = safeName.includes(".") ? safeName.split(".").pop().toLowerCase() : "";
  const supported = new Set(["txt", "md", "csv", "json", "py", "js", "ts", "html", "css"]);
  if (!supported.has(extension)) {
    throw new Error("Supported files: TXT, Markdown, CSV, JSON, Python, JavaScript, TypeScript, HTML, and CSS.");
  }
  if (typeof content !== "string" || !content.length) throw new Error("The selected file is empty or could not be read.");
  if (new TextEncoder().encode(content).byteLength > 100000) {
    throw new Error("Files are limited to 100 KB for this initial analyzer.");
  }

  const lines = content.split(/\r\n|\n|\r/);
  const words = content.match(/\b[\p{L}\p{N}’'-]+\b/gu) || [];
  const summary = [
    "File analysis: " + safeName,
    "",
    "- File type: " + extension.toUpperCase(),
    "- Size: " + new TextEncoder().encode(content).byteLength.toLocaleString("en") + " bytes",
    "- Lines: " + lines.length,
    "- Words: " + words.length,
    "- Characters: " + content.length,
    "- Non-empty lines: " + lines.filter(line => line.trim()).length
  ];

  if (extension === "json") {
    let parsed;
    try { parsed = JSON.parse(content); }
    catch (error) { throw new Error("This JSON file is not valid: " + String(error.message).slice(0, 160)); }
    if (Array.isArray(parsed)) {
      summary.push("- JSON root: array (" + parsed.length + " item(s))");
    } else if (parsed && typeof parsed === "object") {
      summary.push("- JSON root: object");
      summary.push("- Top-level keys: " + Object.keys(parsed).slice(0, 30).join(", "));
    } else {
      summary.push("- JSON root: " + (parsed === null ? "null" : typeof parsed));
    }
  } else if (extension === "csv") {
    const rows = parseCsvRows(content);
    const header = rows[0] || [];
    const widths = rows.slice(1).map(row => row.length);
    const inconsistent = widths.filter(width => width !== header.length).length;
    summary.push("- CSV columns: " + header.length);
    summary.push("- Data rows (excluding header): " + Math.max(0, rows.length - 1));
    summary.push("- Header: " + header.slice(0, 30).join(" | "));
    summary.push("- Rows with a different column count: " + inconsistent);
  } else if (extension === "md") {
    summary.push("- Markdown headings: " + lines.filter(line => /^\s{0,3}#{1,6}\s/.test(line)).length);
    summary.push("- Fenced code blocks: " + Math.floor(lines.filter(line => /^\s*```/.test(line)).length / 2));
  } else if (["py", "js", "ts", "html", "css"].includes(extension)) {
    summary.push("- Source file: yes");
    summary.push("- Max line length: " + Math.max(0, ...lines.map(line => line.length)));
    summary.push("- Execution: not performed (the analyzer never runs uploaded code).");
  }

  summary.push("", "Privacy: file contents were analyzed in memory for this request only; they were not saved in Brain-X chat history or the memory table.");
  return summary.join("\n");
}

function helpReply() {
  return [
    "Hi! I'm Brain-X Agent Alpha.",
    "",
    "My own language model is still being trained, so I won't pretend to understand every open-ended question yet. My current tool set is working for:",
    "• Arithmetic calculations",
    "• Common unit conversions",
    "• Current time and date",
    "• English Wikipedia lookups",
    "• Word and text statistics",
    "• Your private saved memories (only when you explicitly ask)",
    "• Multi-step read-only plans with 2–5 steps",
    "",
    "Try: \"Calculate 24 * (6 + 3)\", \"Convert 5 km to miles\", or \"Who is Ada Lovelace?\""
  ].join("\n");
}

async function runSingleToolTask(task, user) {
  const text = String(task || "").trim();
  if (!text) throw new Error("Please enter a task.");
  if (text.length > MAX_TASK_LENGTH) throw new Error("Please keep each task under " + MAX_TASK_LENGTH + " characters.");
  if (/^(?:hi|hello|hey|salaam|assalam(?:ualaikum)?)[!.\s]*$/i.test(text)) {
    return { reply:"Hello! I'm Brain-X Agent Alpha. My tool runtime is online, while my own language model is still in training. Type \"help\" to see what I can do.", tool:"greeting" };
  }
  const conversion = tryConversion(text);
  if (conversion) return { reply:conversion, tool:"unit_convert" };
  const expression = findMathExpression(text);
  if (expression) return { reply:expression + " = " + Number(parseArithmetic(expression).toPrecision(12)), tool:"calculator" };
  if (/\b(?:what(?:'s| is) the time|current time|what time is it|today'?s date|what is the date|current date)\b/i.test(text)) {
    return { reply:getTime(text), tool:"clock" };
  }
  const analysis = analyzeText(text);
  if (analysis) return { reply:analysis, tool:"text_analyze" };
  if (/^(?:help|what can you do|list tools)[?.!]*$/i.test(text)) return { reply:helpReply(), tool:"help" };
  if (/^(?:search\s+(?:wikipedia\s+)?for|look\s+up|who\s+is|what\s+is|tell\s+me\s+about)\s+/i.test(text)) {
    return { reply:await searchWikipedia(text), tool:"wikipedia_search" };
  }
  return {
    reply:"I received your message. Brain-X Agent Alpha can currently use its calculator, unit converter, clock, text analyzer, and English Wikipedia lookup. Its own language model has not been trained yet, so open-ended conversation and advanced reasoning are not available yet. Type \"help\" to see examples.",
    tool:"no_matching_tool"
  };
}

async function runAgentTask(task, user) {
  const text = String(task || "").trim();
  const remember = text.match(/^remember(?:\s+this)?\s*:\s*([^|]+)\|\s*([\s\S]+)$/i);
  if (remember) {
    const memory = await saveMemory(user, remember[1], remember[2]);
    return { reply: memory
      ? "Saved to your private Brain-X memory as “" + memory.label + "”. You can ask “show my memories” or say “forget: " + memory.label + "”."
      : "The memory was saved, but the database did not return its record.", tool: "memory_save" };
  }

  if (/^(?:show|list)\s+(?:my\s+)?memories$|^what\s+do\s+you\s+remember\??$/i.test(text)) {
    const memories = await listMemories(user);
    if (!memories.length) return { reply: "You have no saved Brain-X memories yet. To save one, write: remember: label | information", tool: "memory_list" };
    const lines = memories.map((item, index) => (index + 1) + ". **" + item.label + "** — " + item.content);
    return { reply: "Your private saved memories:\n\n" + lines.join("\n") + "\n\nYou can remove one with “forget: label”.", tool: "memory_list" };
  }

  const forget = text.match(/^forget\s*:\s*([\s\S]+)$/i);
  if (forget) {
    const deleted = await deleteMemory(user, forget[1].trim());
    return { reply: deleted.length
      ? "Deleted the saved memory “" + forget[1].trim() + "”."
      : "I couldn't find a saved memory with that exact label.", tool: "memory_delete" };
  }

  const plan = text.match(/^plan\s*:\s*([\s\S]+)$/i);
  if (plan) {
    const steps = plan[1].split("\n")
      .map(line => line.replace(/^\s*(?:[-*]|\d+[.)])\s*/, "").trim())
      .filter(Boolean);
    if (steps.length < 2 || steps.length > 5) {
      throw new Error("A plan must contain 2–5 lines, one supported tool task per line.");
    }
    const results = [];
    for (let index = 0; index < steps.length; index++) {
      const result = await runSingleToolTask(steps[index], user);
      if (result.tool === "no_matching_tool") {
        results.push((index + 1) + ". " + steps[index] + "\n   Not run: this task does not match an available tool.");
      } else {
        results.push((index + 1) + ". " + steps[index] + "\n   " + result.reply);
      }
    }
    return { reply: "Plan completed in order (read-only tool steps):\n\n" + results.join("\n\n"), tool: "task_plan" };
  }

  return runSingleToolTask(text, user);
}

async function handleFileAnalyze(request) {
  const user = await verifyUser(request);
  if (!user) return json({ error: "Authentication required. Sign in to Brain-X first." }, 401);
  let body;
  try { body = await request.json(); }
  catch { return json({ error: "Request body must be valid JSON." }, 400); }
  try {
    const reply = analyzeFileContent(body.filename, body.content);
    return json({ ok: true, reply, tool: "file_analyze", stored: false });
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "File analysis failed." }, 400);
  }
}

async function handleMemories(request) {
  const user = await verifyUser(request);
  if (!user) return json({ error: "Authentication required. Sign in to Brain-X first." }, 401);

  try {
    if (request.method === "GET") {
      const memories = await listMemories(user);
      return json({ ok: true, memories });
    }
    if (request.method === "POST") {
      let body;
      try { body = await request.json(); }
      catch { return json({ error: "Request body must be valid JSON." }, 400); }
      const memory = await saveMemory(user, body.label, body.content);
      return json({ ok: true, memory }, 201);
    }
    if (request.method === "DELETE") {
      let body;
      try { body = await request.json(); }
      catch { return json({ error: "Request body must be valid JSON." }, 400); }
      const label = String(body.label || "").trim();
      if (!label || label.length > 80) return json({ error: "Provide the exact memory label (1–80 characters)." }, 400);
      const deleted = await deleteMemory(user, label);
      return json({ ok: true, deleted: deleted.length });
    }
    return json({ error: "Method not allowed." }, 405);
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "Memory operation failed." }, 400);
  }
}

async function handlePlan(request) {
  const user = await verifyUser(request);
  if (!user) return json({ error: "Authentication required. Sign in to Brain-X first." }, 401);
  let body;
  try { body = await request.json(); }
  catch { return json({ error: "Request body must be valid JSON." }, 400); }
  if (!Array.isArray(body.steps) || body.steps.length < 2 || body.steps.length > 5 ||
      body.steps.some(step => typeof step !== "string" || !step.trim() || step.length > 1000)) {
    return json({ error: "Provide 2–5 non-empty task steps, each up to 1,000 characters." }, 400);
  }
  try {
    const planText = "plan:\n" + body.steps.map((step, index) => (index + 1) + ". " + step.trim()).join("\n");
    const result = await runAgentTask(planText, user);
    return json({ ok: true, reply: result.reply, tool: result.tool, modelReady: false });
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "Plan execution failed." }, 400);
  }
}

async function handleChat(request) {
  const user = await verifyUser(request);
  if (!user) return json({ error:"Please sign in again to use Brain-X." }, 401);
  let body;
  try { body = await request.json(); } catch { return json({ error:"Request body must be valid JSON." }, 400); }
  const messages = Array.isArray(body.messages) ? body.messages.slice(-20) : [];
  const latest = [...messages].reverse().find(message => message && message.role === "user");
  const task = typeof latest?.content === "string" ? latest.content : "";
  try {
    const result = await runAgentTask(task, user);
    return json({
      reply:result.reply,
      model:"Brain-X Agent Alpha (tool runtime; base model not trained)",
      agent:{ runtimeReady:true, baseModelReady:false, toolsUsed:[result.tool] }
    });
  } catch (error) {
    return json({ error:error instanceof Error ? error.message : "Agent task failed." }, 400);
  }
}

async function handleAgentRun(request) {
  const user = await verifyUser(request);
  if (!user) return json({ error:"Authentication required. Sign in to Brain-X first." }, 401);
  let body;
  try { body = await request.json(); } catch { return json({ error:"Request body must be valid JSON." }, 400); }
  try {
    const result = await runAgentTask(body.task, user);
    return json({ ok:true, reply:result.reply, tool:result.tool, userId:user.id, modelReady:false });
  } catch (error) {
    return json({ error:error instanceof Error ? error.message : "Agent task failed." }, 400);
  }
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { status:204, headers:{
        "access-control-allow-origin":url.origin,
        "access-control-allow-methods":"GET,POST,OPTIONS",
        "access-control-allow-headers":"authorization, apikey, content-type"
      }});
    }
    if (url.pathname === "/api/health" && request.method === "GET") {
      return json({
        ok:true, agentRuntimeReady:true, agentToolsReady:true,
        textModelReady:false, videoModelReady:false, thirdPartyModelApis:false,
        status:"agent_alpha_tools_online_model_training_required",
        tools:TOOL_CATALOG.map(tool => tool.name)
      });
    }
    if (url.pathname === "/api/agent/tools" && request.method === "GET") {
      return json({ ok:true, tools:TOOL_CATALOG, baseModelReady:false });
    }
    if (url.pathname === "/api/agent/files/analyze" && request.method === "POST") return handleFileAnalyze(request);
    if (url.pathname === "/api/agent/memories") return handleMemories(request);
    if (url.pathname === "/api/agent/plan" && request.method === "POST") return handlePlan(request);
    if (url.pathname === "/api/agent/run" && request.method === "POST") return handleAgentRun(request);
    if (url.pathname === "/api/chat" && request.method === "POST") return handleChat(request);
    if (url.pathname === "/api/video" && request.method === "POST") {
      return json({ error:"Brain-X's own video model has not been trained and installed yet. No external video model is used." }, 503);
    }
    if (url.pathname.startsWith("/api/")) return json({ error:"Not found" }, 404);
    return fetch(APP);
  }
};
