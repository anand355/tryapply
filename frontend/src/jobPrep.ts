export type Target = {
  job_id: number
  company: string
  title: string
  skills: string[]
  status: string
  location: string
  url: string | null
}

export const phases = ["Assess fit", "Learn skills", "Build a project", "Practise interviews"]
export function route(hash: string) {
  const parts = /^#\/?jobmaxxing(?:\/(\d+)(?:\/([1-4]))?)?\/?$/.exec(hash)
  if (!parts) return null
  const id = Number(parts[1] ?? 0)
  return {id: Number.isSafeInteger(id) ? id : 0, stage: Number(parts[2] ?? 1) - 1}
}

export function link(id = 0, stage = 0) {
  return id ? "#/jobmaxxing/" + id + "/" + (stage + 1) : "#/jobmaxxing"
}

// Project briefs are practice exercises, never claims about the employer's interviews.
const briefs: [RegExp, string, string, string, string][] = [
  [/quantitative|quant |trading|systematic futures/i,
    "Replay a market signal",
    "Use synthetic prices to compare a rolling average signal with a simple baseline. Keep later dates out of training.",
    "Compare results before and after simulated transaction costs. Show what happens when a price is missing.",
    "How would you find a result that looks good only because future prices leaked into training?"],
  [/control|vehicle|autonomous|robot|firmware|hardware|embedded|sensor/i,
    "Build a sensor replay tool",
    "Read a timestamped stream of simulated sensor data. Flag late readings and switch to a safe simulated state after a timeout.",
    "Inject a missing packet, a duplicate and an out-of-order event. Report response time and the resulting state.",
    "A sensor starts returning stale readings. How would you distinguish a processing delay from a faulty input?"],
  [/qa engineer|quality assurance|test engineer|validation/i,
    "Build a regression suite",
    "Choose a public demo app or your own local app. Automate one complete user journey with repeatable fixtures.",
    "Simulate an empty response, a timeout and invalid input. Keep a trace of one bug and its regression test.",
    "A test only fails occasionally in CI. How would you isolate the cause without hiding the failure?"],
  [/data engineer|data and automation|etl/i,
    "Build a repeatable data pipeline",
    "Import two differently formatted CSV files into one clean table. Record rejected rows with a reason.",
    "Rerun the same batch, add a late row and prove the output contains no duplicates.",
    "How would you resume a failed import without losing or duplicating records?"],
  [/data scien|machine learning|\bai\b|\bml\b|deep learning|agent\b/i,
    "Compare a model with a baseline",
    "Use a public or synthetic dataset. Define one prediction task, reserve a test set and compare a simple baseline with your chosen approach.",
    "Record accuracy and latency, inspect five errors and document which change helped on held-out data.",
    "The model improves offline but performs worse for one group of users. What would you measure first?"],
  [/analyst|analytics|analysis|business intelligence/i,
    "Build a decision dashboard",
    "Use sample operations data to define two metrics. Clean duplicate IDs, explain missing values and show the trend over time.",
    "Reconcile a sample against the source data. Show how one changed assumption affects your recommendation.",
    "Two dashboards report different totals for the same period. How would you investigate?"],
  [/security|cyber/i,
    "Triage simulated security alerts",
    "Group synthetic login events by account and time window. Explain which events need review and why.",
    "Test a normal burst of activity and a suspicious pattern. Measure false positives and document escalation criteria.",
    "How would you prioritise a burst of alerts while avoiding unnecessary disruption?"],
  [/infrastructure|\bIT (?:intern|ops|technician)\b|cloud|devops|site reliability|support/i,
    "Monitor a local service",
    "Run a small local API, collect request timings and add a health check with a clear failure signal.",
    "Stop one dependency, record the failure and demonstrate recovery using a short runbook.",
    "A service is slow but reports itself healthy. Which signals would you check first?"],
  [/mobile|android|ios|front[- ]?end|full[- ]?stack/i,
    "Build an offline-friendly shortlist",
    "Build a searchable list backed by a small API or local dataset. Let users save items and resume after a refresh.",
    "Test a slow connection, an empty list and a failed save. Show the recovery flow on a narrow screen.",
    "How would you stop an older search response from replacing newer results?"],
  [/transaction|payment|banking/i,
    "Simulate a payment status service",
    "Use fake transactions to model pending, settled and failed states. Give each request a unique identifier.",
    "Replay duplicate requests and late status updates. Check that the final total is correct.",
    "A payment request times out after it was accepted. How would you let a client retry safely?"],
  [/software|developer|back[- ]?end|platform engineer/i,
    "Create a reliable task API",
    "Build an API that creates, filters and paginates tasks. Validate input and store records in a local database.",
    "Test duplicate submissions and concurrent updates. Measure a slow query and show one improvement.",
    "Two users update the same record at once. What could go wrong and how would you test your solution?"]
]

export function focusLine(text: string) {
  const lines = text.split(/\n+|[.!?]\s+/).map(s => s.replace(/^[\s•*-]+/,"").trim())
  const line = lines.find(s => s.length > 24 && /\b(build|analyse|analyze|develop|implement|deploy|evaluate|optimise|optimize|debug|test|design|maintain|support|automate|research|integrate)\b/i.test(s)
    && !/\b(benefits|accommodation|equal opportunity|applicants|discrimination|our mission)\b/i.test(s))
  return line && line.length > 230 ? line.slice(0,227) + "…" : line ?? ""
}

export function practice(job: Target, focus: string, known: string[], gaps: string[]) {
  const brief = briefs.find(b => b[0].test(job.title))
    ?? briefs.find(b => b[0].test(focus))
    ?? briefs.find(b => b[0].test(job.skills.join(" ")))
  const [name,build,verify,scenario] = brief ? brief.slice(1).map(String) : [
    "Prototype a task from this listing",
    "Choose one responsibility. Build the smallest working example with a sample input and a measurable result.",
    "Try an invalid input and a realistic large input. Record the failure and explain how you fixed it.",
    "Which part of this role would you prototype first and how would you evaluate it?"
  ]
  const focusSkill = gaps[0] ?? known[0]
  const use = [...new Set([focusSkill, known[0], ...gaps, ...known].filter(Boolean))].slice(0,2)
  const title = job.title.trim()
  const project = [
    build,
    verify,
    "Write a README with setup steps, a test result and one trade-off. Record a 90-second demo explaining how this work relates to " + title + "."
  ]
  const questions = [
    ["Motivation", "Why do you want the " + title + " role at " + job.company + "?",
      "Name a specific responsibility, give one example of relevant experience and describe what you hope to learn."],
    ["Technical judgement", scenario,
      "State your assumptions. Describe a first measurement, an alternative explanation and how you would verify the fix."],
    ["Project deep dive", focusSkill ? "Where would you use " + focusSkill + " in your project, and when would you choose a different tool?" :
      "How would you select a tool for your project and defend the choice?",
      "Explain the constraint, compare two approaches and give a test that could change your decision."],
    ["Teamwork", known.length ? "Tell me about a time you explained a decision involving " + known[0] + " to a teammate." :
      "Tell me about a time you had to learn something quickly to help a teammate.",
      "Describe the situation, your responsibility, the action you took and the result. Use a real example from work or coursework."]
  ]
  return {name, use, project, questions}
}
