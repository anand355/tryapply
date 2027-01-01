import { useProfile, save, toggle } from "./profileStore"
import { scanResume } from "./resumeCheck"
import { useRef, useState } from "react"
import { detect, lessons } from "./skillPlan"
import "./resume.css"

class DocumentError extends Error {}

// JSZip's browser stream allows us to cap expanded XML before parsing the document.
type XmlStream = {
  on(name:"data", listener:(chunk:Uint8Array)=>void): void
  on(name:"end", listener:()=>void): void
  on(name:"error", listener:(err:unknown)=>void): void
  pause():void
  resume():void
}
async function readDocx(file: File) {
  const {default: JSZip} = await import("jszip")
  const zip = await JSZip.loadAsync(await file.arrayBuffer())
  const body = zip.file("word/document.xml")
  if (!body) throw new DocumentError("Choose a valid DOCX file or paste your resume.")
  const stream = (body as unknown as {internalStream(kind:"uint8array"):XmlStream}).internalStream("uint8array")
  const xml = await new Promise<string>((resolve,reject) => {
    const decoder = new TextDecoder()
    let size = 0
    const pieces:string[] = []
    stream.on("data",chunk => {
      size += chunk.byteLength
      if (size > 8 * 1024 * 1024) {
        stream.pause()
        reject(new DocumentError("The Word document is too large to process. Paste your resume instead."))
        return
      }
      pieces.push(decoder.decode(chunk,{stream:true}))
    })
    stream.on("error",reject)
    stream.on("end",()=>resolve(pieces.join("") + decoder.decode()))
    stream.resume()
  })
  if (/<!DOCTYPE|<!ENTITY/i.test(xml)) throw new DocumentError("Unsupported Word file. Paste your resume instead.")
  const doc = new DOMParser().parseFromString(xml,"application/xml")
  if (doc.querySelector("parsererror") || doc.documentElement.localName !== "document") {
    throw new DocumentError("Could not read the Word document. Paste the full text instead.")
  }
  // Preserve split words across formatting runs and line breaks between table cells.
  const text:string[] = []
  for (const node of Array.from(doc.getElementsByTagName("*"))) {
    if (node.localName === "p" || node.localName === "br") text.push("\n")
    if (node.localName === "tab") text.push(" ")
    if (node.localName === "t") text.push(node.textContent ?? "")
  }
  return text.join("")
}

async function readResume(file: File) {
  if (file.size > 5 * 1024 * 1024) throw new DocumentError("Choose a file under 5 MB.")
  if (/\.txt$/i.test(file.name)) return file.text()
  if (/\.docx$/i.test(file.name)) return readDocx(file)
  if (!/\.pdf$/i.test(file.name)) throw new DocumentError("Choose a PDF, DOCX or TXT file.")
  const pdf = await import("pdfjs-dist")
  pdf.GlobalWorkerOptions.workerSrc = (await import("pdfjs-dist/build/pdf.worker.min.mjs?url")).default
  const task = pdf.getDocument({ data: new Uint8Array(await file.arrayBuffer()), isEvalSupported: false })
  try {
    const doc = await task.promise
    if (doc.numPages > 10) throw new DocumentError("Choose a PDF with 10 pages or fewer.")
    const pages: string[] = []
    for (let i = 1; i <= doc.numPages; i++) {
      const page = await doc.getPage(i)
      const content = await page.getTextContent()
      pages.push(content.items.map(item => "str" in item ? item.str + (item.hasEOL ? "\n" : "") : "").join(" "))
      page.cleanup()
    }
    return pages.join("\n")
  } finally { await task.destroy() }
}

type PanelProps = {catalog:string[]; onEdit:()=>void; onFinish:()=>void}

export function ResumePanel({catalog,onEdit,onFinish}: PanelProps) {
  const p = useProfile()
  const [draft,setDraft] = useState<string[]>([])
  const [hours,setHours] = useState(p?.hours ?? 4)
  const [busy,setBusy] = useState(false)
  const [mode,setMode] = useState<"closed"|"paste"|"upload"|"edit"|"review">("closed")
  const [problem,setProblem] = useState("")
  const area = useRef<HTMLTextAreaElement>(null)
  const picker = useRef<HTMLInputElement>(null)
  const options = [...new Set([...catalog,...Object.keys(lessons),...draft])].sort()
  function start(next:"paste"|"upload"|"edit") {
    onEdit()
    setDraft(next==="edit" ? p?.skills ?? [] : [])
    setHours(p?.hours ?? 4)
    setProblem("")
    setMode(next)
  }
  function close() {
    setDraft([])
    setProblem("")
    setMode("closed")
    onFinish()
  }
  function analyse(text:string) {
    const result = scanResume(text,options,detect)
    if (result.error) {
      setProblem(result.error)
      setDraft([])
      return
    }
    setProblem("")
    setDraft(result.skills)
    setMode("review")
  }
  async function parse(file:File) {
    start("upload")
    setBusy(true)
    try {
      analyse(await readResume(file))
    } catch (err) {
      setProblem(err instanceof DocumentError ? err.message :
        "Unable to read this file. Choose an unlocked text document or paste the full resume.")
    } finally {
      setBusy(false)
    }
  }
  const review = mode==="review" || mode==="edit"
  return <section className="ta-res jm-resume" aria-label="Resume analyser">
    <div className="ta-row">
      <input type="file" hidden ref={picker} accept=".pdf,.docx,.txt" aria-label="Resume file" disabled={busy}
        onChange={event=>{
          const file = event.currentTarget.files?.[0]
          event.currentTarget.value = ""
          if (file) void parse(file)
        }}/>
      <button type="button" className="ta-main" disabled={busy} onClick={()=>picker.current?.click()}>
        Upload resume
      </button>
      <button type="button" disabled={busy || mode==="paste"} onClick={()=>start("paste")}>Paste resume</button>
      {p && mode==="closed" && <button className="jm-profile" type="button" onClick={()=>start("edit")}>
        My profile · {p.skills.length} skills
      </button>}
      {mode!=="closed" && <button type="button" disabled={busy} onClick={close}>Cancel</button>}
    </div>
    <p className="jm-types">Resume only · PDF, DOCX or TXT · Up to 5 MB · Processed in your browser</p>
    {mode!=="closed" && <div className="ta-panel">
      {busy && <p role="status">Checking your resume…</p>}
      {mode==="paste" && <>
        <label htmlFor="jm-resume-text">Paste your complete resume</label>
        <textarea id="jm-resume-text" ref={area} rows={7} aria-label="Resume text"
          placeholder="Include your education, projects or work history and skills."
          onChange={()=>setProblem("")}/>
        <button type="button" className="ta-main" onClick={()=>analyse(area.current?.value ?? "")}>Analyse resume</button>
      </>}
      {problem && <div className="jm-reject" role="alert">
        <strong>Resume check failed</strong>
        <p>{problem}</p>
        {p && <p>Your saved skills and progress are unchanged.</p>}
      </div>}
      {review && <fieldset className="ta-edit">
        <legend>{mode==="review" ? "Review detected skills" : "Edit saved profile"}</legend>
        <p role="status">{draft.length} selected. Keep only skills you can demonstrate.
          {mode==="review" && p ? " Saving replaces your old skill list and keeps your roadmap progress." : ""}</p>
        <div className="ta-pills">{options.map(skill=>
          <button key={skill} type="button" aria-pressed={draft.includes(skill)}
            onClick={()=>setDraft(toggle(draft,skill))}>
            {draft.includes(skill) ? "✓ " : "+ "}{skill}
          </button>)}</div>
        <label>Weekly study time <select value={hours} onChange={e=>setHours(Number(e.target.value))}>
          {[2,4,6,8].map(n=><option key={n} value={n}>{n} hours</option>)}
        </select></label>
        <div className="ta-row">
          <button type="button" className="ta-main" disabled={!draft.length} onClick={()=>{
            save({skills:draft,hours,done:p?.done ?? []})
            close()
          }}>Save profile ({draft.length})</button>
          {p && mode==="edit" && <button type="button" className="ta-remove" onClick={()=>{
            if (window.confirm("Delete your skills and all roadmap progress from this browser?")) {
              save(null)
              close()
            }
          }}>Delete profile</button>}
        </div>
      </fieldset>}
    </div>}
  </section>
}
