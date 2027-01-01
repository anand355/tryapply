import { useProfile, save, storageError, toggle } from "./profileStore"
import { useEffect, useRef, useState } from "react"
import { ArrowLeft, ArrowRight, BriefcaseBusiness, Check, Compass, Search } from "lucide-react"
import { ResumePanel } from "./ResumeTools"
import { coverage, planFor } from "./skillPlan"
import { focusLine, link, phases, practice, type Target } from "./jobPrep"
import "./jobmaxxing.css"

export function PageNav({ preparing }: { preparing: boolean }) {
  return <nav className="jm-nav" aria-label="Main">
    <div>
      <a href="#/internships" aria-current={!preparing ? "page" : undefined}><BriefcaseBusiness size={19}/>Internships</a>
      <a href={link()} aria-current={preparing ? "page" : undefined}><Compass size={20}/>Jobmaxxing</a>
    </div>
  </nav>
}

export function PrepareLink({id}: {id: number}) {
  return <a className="jm-launch" href={link(id)}>Prepare for this role <ArrowRight size={17}/></a>
}

type Profile = NonNullable<ReturnType<typeof useProfile>>
type Role = Target & { description: string | null }
type Data = {role: Role | null; rows: Target[]; warning?: string}
async function getJson<T,>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, {signal})
  if (!response.ok) throw Error(response.status === 404 ? "Listing unavailable" : "Could not reach TrynApply")
  return response.json()
}
async function getData(id: number, signal: AbortSignal): Promise<Data> {
  if (id) {
    const path = "/api/jobs/" + id
    const job = await getJson<Target>(path,signal)
    try {
      const detail = await getJson<{description?: string | null}>(path + "/details",signal)
      return {role:{...job,description:detail.description ?? null},rows:[]}
    } catch {
      return {role:{...job,description:null},rows:[],warning:"Description unavailable. Using the title and skill tags."}
    }
  }
  const seen = new Map<number,Target>()
  for (let offset=0; ; offset+=100) {
    const batch = await getJson<Target[]>("/api/jobs?limit=100&offset=" + offset,signal)
    const count = seen.size
    for (const job of batch) seen.set(job.job_id,job)
    if (batch.length < 100) break
    if (count === seen.size) throw Error("The jobs API repeated a page")
  }
  return {role:null,rows:[...seen.values()].filter(job => job.status === "Active")}
}

type PageProps = {id: number; stage: number; catalog: string[]; revision: number | string[] | null | undefined}
export function Jobmaxxing({id,stage,catalog,revision}: PageProps) {
  const p = useProfile()
  const [retry,reload] = useState(0)
  const [editing,edit] = useState(false)
  const [state,setState] = useState<{id:number; data?: Data; error?: string}>()
  useEffect(() => {
    const ctl = new AbortController()
    const {signal} = ctl
    getData(id,signal).then(data => {
      if (!signal.aborted) setState({id,data})
    }).catch(err => {
      if (!signal.aborted) setState({id,error:err instanceof Error ? err.message : "Could not load jobs"})
    })
    return () => ctl.abort()
  },[id,revision,retry])
  const data = state?.id === id ? state.data : undefined
  const error = state?.id === id ? state.error : undefined
  const job = data?.role
  const profilePanel = <ResumePanel catalog={catalog} onEdit={() => edit(true)} onFinish={() => {edit(false); window.scrollTo(0,0)}} />
  return <main className="jm">
    <div className="jm-top">
      {id ? <a href={link()} className="jm-back"><ArrowLeft size={18}/>All plans</a> :
        <a href="#/internships" className="jm-back"><ArrowLeft size={18}/>Browse internships</a>}
    </div>
    <div className="jm-intro">
      {id > 0 && <div className="jm-kicker">Jobmaxxing{job ? "   /   " + job.company : ""}</div>}
      <h2 id="jm-heading" tabIndex={-1}>{id ? job?.title ?? (error || "Loading role…") : "Jobmaxxing"}</h2>
      {!id && <p>{p ? "Choose an internship to open your four-stage plan." : "Upload your resume once to get a preparation plan for each internship."}</p>}
      {job && <p>{job.location} · {job.status}{p ? " · " + p.hours + " study hours per week" : ""}</p>}
    </div>
    {profilePanel}
    {storageError && <p role="alert">Storage unavailable. Changes only apply to this tab.</p>}
    <div hidden={editing || (!p && !error)}>
    {error ? <div role="alert" className="jm-block">{error}. <button className="jm-action" onClick={() => reload(n => n+1)}>Retry</button></div> :
      !data ? <p role="status">Loading…</p> :
      !job ? <Directory rows={data.rows} profile={p}/> :
      <>
        {data.warning && <p role="status">{data.warning} <button className="jm-change" onClick={() => reload(n=>n+1)}>Retry</button></p>}
        {job.status !== "Active" && <p role="status">This role is no longer marked active. Check the original posting before applying.</p>}
        {p && <Workspace key={id} job={job} stage={stage} p={p} />}
      </>}
    </div>
  </main>
}

function Directory({rows, profile}: {rows: Target[]; profile: Profile | null}) {
  const [query,search] = useState("")
  const [started,showStarted] = useState(false)
  const [count,limit] = useState(8)
  const results = rows.map(job => ({
    job, ...coverage(job.skills,profile?.skills ?? []),
    active: profile?.done.some(k => k.startsWith(job.job_id + ":"))
  })).filter(({job,active}) => (!started || active) &&
    [job.title,job.company,...job.skills].join(" ").toLowerCase().includes(query.trim().toLowerCase()))
  if (profile) results.sort((a,b) => (b.score ?? -1)-(a.score ?? -1) || b.have.length-a.have.length)
  return <section className="jm-index" aria-label="Choose a role">
    <div className="jm-bar">
      <label><Search size={19}/><input aria-label="Find an internship" value={query} type="search" placeholder="Search roles, companies or skills"
        onChange={e => {search(e.target.value);limit(8)}}/></label>
      {profile && <button type="button" className="jm-change" aria-pressed={started} onClick={() => {showStarted(!started);limit(8)}}>With progress</button>}
    </div>
    <p className="jm-summary" role="status">{results.length} active {results.length === 1 ? "role" : "roles"}{profile ? " · Best skill matches first" : ""}</p>
    {results.slice(0,count).map(({job,score,have,gaps,active}) =>
      <a key={job.job_id} className="jm-listing" href={link(job.job_id)}>
        <span><small>{job.company}{active ? " · Progress saved" : ""}</small><strong>{job.title}</strong></span>
        {profile && <span className="jm-rate">{score === null ? "No skill tags" : score + "% · " + have.length + "/" + (have.length+gaps.length) + " skills"}</span>}
        <ArrowRight size={20}/>
      </a>)}
    {count < results.length && <button type="button" className="jm-action" onClick={() => limit(count+8)}>Show more roles</button>}
    {!results.length && <p>{started ? "No matching active roles with progress yet. Turn off With progress to see all roles." : "No active roles found. Try another search."}</p>}
  </section>
}

type Task = { id:string; text:string; caption?:string }
function Workspace({job,p,stage}: {job:Role; p:Profile; stage:number}) {
  const {have,gaps,score} = coverage(job.skills,p.skills)
  const description = job.description ?? ""
  const focus = focusLine(description)
  const plan = planFor(gaps,description)
  const project = practice(job,focus,have,plan.map(r => r.skill))
  const prefix = job.job_id + ":"
  const [notes,write] = useState<Record<string,string>>({})
  const [question,choose] = useState(0)
  const fit:Task[] = [
    {id:prefix+"fit:0", text:"Check the internship dates, weekly commitment and degree requirements against your availability."},
    {id:prefix+"fit:1", text:have.length ? "Choose an example that demonstrates " + have.slice(0,2).join(" and ") + ". Note what you personally delivered." : "Identify one relevant class or project and explain which part of this role it prepared you for."}
  ]
  const study:Task[] = plan.flatMap(({skill,level,tasks})=>tasks.map((text,i) => ({
    id:prefix+skill+":"+i, text, caption: skill+" · "+["Likely required","Listed skill","Likely optional"][level]
  })))
  if (!study.length) study.push({
    id:prefix+"review:"+(score === null ? "untagged" : "refresh"),
    text:score === null ? "Read the posting, identify one technical responsibility and reproduce a small example of it." :
      "Choose the listed skill you feel least confident in. Solve a small task without notes and explain the result."
  })
  const build = project.project.map((text,i) => ({text,id:prefix+"build:"+project.name+":"+i,caption:["Prototype","Test","Present"][i]}))
  const interview = project.questions.map((q,i)=>({
    text:q[1], id:prefix+"interview:"+i+":"+([job.title,project.name,project.use[0],have[0]][i] ?? "general"), caption:q[0]
  }))
  const groups:Task[][] = [fit,study,build,interview]
  const completed = (items: Task[]) => items.filter(t=>p.done.includes(t.id)).length
  const all = groups.flat()
  const group = groups[stage]
  const item = interview[question]
  const mark = (id:string) => save({...p,done:toggle(p.done,id)})
  const area = useRef<HTMLDivElement>(null)
  function task(t:Task,index:number) {
    const done = p.done.includes(t.id)
    return <label key={t.id} className="jm-task">
      <input type="checkbox" checked={done} onChange={()=>mark(t.id)}/>
      <span>{t.caption && <b>{stage===1 ? "Week "+(1+Math.floor(2*index/p.hours))+" · " : ""}{t.caption}</b>}{t.text}</span>
    </label>
  }
  return <>
    <nav className="jm-tabs" aria-label="Preparation stages">
      {phases.map((title,i) => {
        const n = completed(groups[i])
        return <a href={link(job.job_id,i)} key={title} aria-current={i===stage ? "step" : undefined}>
          <span className="jm-number">{n===groups[i].length ? <Check size={19}/> : i+1}</span>
          <span>{title}<small>{n}/{groups[i].length} complete</small></span>
        </a>
      })}
    </nav>
    <section className="jm-block" aria-labelledby="jm-stage">
      <div className="jm-reading" ref={area}>
        <div className="jm-meta"><span>Stage {stage+1} of 4</span><span>{completed(all)}/{all.length} tasks done</span></div>
        <progress aria-label="Preparation progress" value={completed(all)} max={all.length}/>
        <h3 id="jm-stage" tabIndex={-1}>{["How your skills match","Your learning roadmap",project.name,"Interview practice"][stage]}</h3>
        {stage===0 && <>
          <div className="jm-fit">
            <strong>{score === null ? "—" : score+"%"}</strong>
            <p>{score===null ? "No skills were tagged. Review the description manually." :
              have.length+" of "+(have.length+gaps.length)+" listed skills are in your profile. Each counts equally. This score measures skill coverage only."}</p>
          </div>
          {score!==null && <>
            <h4>In your profile</h4><div className="jm-skills">{have.length ? have.map(s=><span key={s}>{s}</span>) : "No overlapping skills yet."}</div>
            <h4>Skills to review</h4><div className="jm-skills jm-gaps">{plan.length ? plan.map(s=><span key={s.skill}>{s.skill}</span>) : "All tagged skills are covered."}</div>
          </>}
          {focus && <blockquote><b>From the listing</b>{focus}</blockquote>}
          {description ? <details><summary>Read the full job description</summary><p className="jm-text">{description}</p></details> :
            <p>No saved description. Check the original posting for additional requirements.</p>}
          {job.status==="Active" && job.url && /^https?:\/\//i.test(job.url) && <a className="jm-source" target="_blank" rel="noopener noreferrer" href={job.url}>Open original posting ↗</a>}
          <h4>Before you start</h4>
        </>}
        {stage===1 && (plan.length ? <>
          <p>Allow about two hours per exercise. At {p.hours} hours a week, this plan takes roughly {Math.ceil(study.length * 2 / p.hours)} {Math.ceil(study.length * 2 / p.hours)===1 ? "week" : "weeks"}.</p>
          <p className="jm-hint">Priorities come from wording in the listing. Check the description if a requirement is unclear.</p>
        </> : <p>{score===null ? "This listing has no tagged skills, so start with the job description." : "You already cover the listed skills. Practise applying "+have.join(", ")+"."}</p>)}
        {stage===2 && <>
          <p>A practice project for {job.company}. {project.use.length ? "Try using "+project.use.join(" and ")+" where they fit." : "Choose a tool you can explain."}</p>
          {focus && <blockquote><b>Connect your demo to this responsibility</b>{focus}</blockquote>}
        </>}
        {stage!==3 ? group.map(task) : <>
          <p>Practise for {job.company} with these suggested questions. They are based on the role and your skill profile.</p>
          <div className="jm-questions">{interview.map((q,i)=><button type="button" key={q.id} aria-pressed={i===question}
            onClick={()=>choose(i)}>{p.done.includes(q.id) ? "✓ " : ""}{i+1}. {q.caption}</button>)}</div>
          <h4>{item.text}</h4>
          <textarea aria-label="Practice answer" placeholder="Draft an answer or rehearse it aloud…" rows={5} maxLength={4000}
            value={notes[item.id] ?? ""} onChange={e=>write({...notes,[item.id]:e.target.value})}/>
          <p className="jm-hint">Drafts clear when you leave this role. Completion ticks stay in this browser.</p>
          <details key={item.id}><summary>What to cover in your answer</summary><p>{project.questions[question][2]}</p></details>
          {task({id:item.id,text:"I practised this answer and reviewed it."},0)}
        </>}
        {completed(all)===all.length && <p role="status" className="jm-finished">All four stages complete. Review your application and check the posting before you submit.</p>}
        <div className="jm-actions">
          <a href={stage ? link(job.job_id,stage-1) : link()}><ArrowLeft size={17}/>{stage ? "Back" : "All plans"}</a>
          {stage<3 ? <a className="jm-action" href={link(job.job_id,stage+1)}>{phases[stage+1]} <ArrowRight size={18}/></a> :
            question<interview.length-1 ? <button type="button" className="jm-action" onClick={()=>{ choose(question+1); area.current?.scrollIntoView({block:"start"}) }}>Next question <ArrowRight size={18}/></button> :
              <a className="jm-action" href={link()}>All plans <ArrowRight size={18}/></a>}
        </div>
      </div>
    </section>
  </>
}
