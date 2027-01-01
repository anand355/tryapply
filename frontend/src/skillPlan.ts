type Lesson = [string, string]
export const lessons: Record<string, Lesson> = {
  "C": ["Compile a program with warnings enabled. Practise pointers, arrays and dynamic memory.", "Parse a sensor log and handle truncated records without reading past the buffer."],
  "C++": ["Use vectors, maps and RAII to manage a small stream of events.", "Build a replay tool. Benchmark it on 10,000 events and test out-of-order input."],
  "C#": ["Use classes, interfaces and LINQ to query a typed collection.", "Create a .NET import utility with unit tests for invalid records."],
  Python: ["Parse JSON into typed functions and handle missing fields.", "Build a command-line report with pytest cases for empty and duplicated input."],
  Java: ["Model events with classes, collections and exceptions.", "Build a searchable event log and cover invalid records with JUnit tests."],
  JavaScript: ["Use async functions, fetch and DOM events.", "Build a search form with loading, empty, timeout and retry states."],
  TypeScript: ["Model API responses with unions and narrow unknown input.", "Build a typed API client and test invalid responses without using any."],
  React: ["Split a form and results list into components. Practise state and effects.", "Build a filterable dashboard and test keyboard use and failed requests."],
  SQL: ["Join three tables, group records and practise filtering null values.", "Write a report with a window function and compare its results against a manual sample."],
  Git: ["Practise feature branches, small commits and inspecting diffs.", "Resolve a conflict in a test repository and document how you reverted one change."],
  GitHub: ["Practise opening issues and reviewing a pull request.", "Set up a workflow that runs tests and demonstrate a failing and passing build."],
  Linux: ["Practise file permissions, pipes, process inspection and shell scripts.", "Write a log analyser that handles empty files and returns useful exit codes."],
  Go: ["Practise structs, error handling and table-driven tests.", "Build a concurrent file processor with bounded workers and cancellation."],
  Rust: ["Practise ownership, borrowing, iterators and Result.", "Write a CSV validator and test malformed rows with cargo test."],
  Swift: ["Practise structs, optionals and asynchronous requests.", "Create a SwiftUI list with an empty state, retry action and a decoding test."],
  Kotlin: ["Practise null safety, data classes and coroutines.", "Build a small client that handles cancellation and invalid responses."],
  "Data Science": ["Profile missing values, duplicates and possible data leakage.", "Compare two groups and write a short recommendation with one limitation."],
  Pandas: ["Clean a CSV, standardise identifiers and check join cardinality.", "Build a reusable aggregation and reconcile its totals with a hand-checked sample."],
  NumPy: ["Practise array shapes, broadcasting, masks and vectorised operations.", "Compare a vectorised calculation with a Python loop for accuracy and runtime."],
  "Machine Learning": ["Create a train/test split and choose a baseline and evaluation metric.", "Compare two models and document three errors on held-out examples."],
  "Deep Learning": ["Practise tensors, loss functions, gradients and validation.", "Train a small classifier, plot its learning curves and inspect five mistakes."],
  PyTorch: ["Create a Dataset, a DataLoader and a training loop.", "Save and reload model weights and measure inference time on a held-out batch."],
  FastAPI: ["Define Pydantic models and validated routes.", "Create a search endpoint and test success, invalid input and missing records."],
  Flask: ["Build routes, validate request data and handle errors.", "Build a small JSON API and test invalid requests with the Flask test client."],
  Django: ["Create a model, a migration and a filtered queryset.", "Build a searchable list with pagination and tests for access control."],
  Docker: ["Practise images, containers, ports and environment variables.", "Containerise a small API and verify a health check from a clean start."],
  AWS: ["Draw how storage, compute and access permissions fit together.", "Use a local emulator to process a sample file and test denied access."],
  Azure: ["Map a storage event to a function and identify its permissions.", "Test a local function with sample events, including duplicate uploads."],
  GCP: ["Map a service account, storage bucket and event handler.", "Use a local emulator to process one event twice without duplicating output."],
  MongoDB: ["Model a document collection and practise filtering and aggregation.", "Build an aggregation pipeline and compare query plans before and after indexing."]
}

const aliases: Record<string, string[]> = {
  "C++": ["cpp", "c plus plus"], "C#": ["c sharp", "csharp"],
  JavaScript: ["ecmascript"], TypeScript: ["ts"], React: ["reactjs", "react.js"],
  Python: ["python3"], Go: ["golang"], AWS: ["amazon web services"],
  GCP: ["google cloud", "google cloud platform"], "Machine Learning": ["ml"],
  "Deep Learning": ["dl"], SQL: ["postgresql", "postgres", "mysql", "sqlite", "mssql"],
  Linux: ["ubuntu", "debian"], MongoDB: ["mongo db"]
}

export function pattern(skill: string) {
  // Preserve punctuation so C, C# and C++ remain three different skills.
  const words = [skill, ...(aliases[skill] ?? [])].map(value =>
    value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/ +/g, "[\\s-]+"))
  if (skill === "JavaScript") words.push("(?<![.])js")
  if (skill === "C++") words.push("C\\+\\+(?:11|14|17|20|23|26)")
  if (skill === "Go") return /(?<![\w+#])(?:Go|[Gg][Oo][Ll][Aa][Nn][Gg])(?![\w+#]|[- ](?:to|live|ahead|through|beyond)\b)/
  return new RegExp("(?<![\\w+#])(?:" + words.join("|") + ")(?![\\w+#])", "i")
}

export function detect(text: string, options: string[]) {
  const input = text.normalize("NFKC").replace(/C\s*\+\s*\+/gi, "C++").replace(/\bC[ \t]+#/gi, "C#")
  return [...new Set(options)].filter(skill => pattern(skill).test(input))
}

export function coverage(skills: string[], known: string[]) {
  const unique = [...new Set(skills.filter(Boolean))]
  const have = unique.filter(s => known.includes(s))
  const gaps = unique.filter(s => !known.includes(s))
  return { have, gaps, score: unique.length ? Math.round(100 * have.length / unique.length) : null }
}

export function priority(skill: string, description: string) {
  const re = pattern(skill)
  let level = 1
  for (const line of description.split(/\n|[;.!?]\s+/)) {
    if (!re.test(line)) continue
    if (/\b(preferred|optional|nice[- ]to[- ]have|bonus|a plus|not required|advantage)\b/i.test(line)) {
      level = 2
    } else if (/\b(required|must[- ]have|must know|essential|mandatory|proficiency in)\b/i.test(line)) {
      return 0
    }
  }
  return level
}

export function planFor(gaps: string[], description: string) {
  return gaps.map(skill => ({
    skill, level: priority(skill, description),
    tasks: lessons[skill] ?? [
      "Learn the basics of " + skill + " and reproduce one worked example.",
      "Use " + skill + " in a small demo. Document one failure case and how you fixed it."
    ]
  })).sort((a,b) => a.level - b.level)
}
