import { usePrepRoute } from "./usePrepRoute"
import { Jobmaxxing, PageNav, PrepareLink } from "./Jobmaxxing"
import { Bookmark as SaveIcon } from "lucide-react"
import type { ReactNode } from "react"
import type { MouseEvent as ReactMouseEvent } from "react"

import {
  useEffect,
  useId,
  useRef,
  useState,
} from "react"

import {
  ArrowUpRight,
  BriefcaseBusiness,
  Building2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CodeXml,
  Layers,
  MapPin,
  RefreshCw,
  Search,
  TrendingUp,
  X,
} from "lucide-react"

import "./index.css"


// --------------------------------------------------
// DATA TYPES
// --------------------------------------------------

type Job = {
  job_id: number
  company: string
  platform: string
  title: string
  location: string
  status: string
  url: string | null
  skills: string[]
}


type Company = {
  company_id: number
  company: string
  platform: string
  active_jobs: number
}


type Analytics = {
  active_jobs: number
  jobs_with_skills: number
  jobs_without_skills: number

  skills: {
    skill: string
    percentage: number
    job_count: number
  }[]
}


type Mode = "any" | "all"

const PAGE_SIZE = 8


// --------------------------------------------------
// BUTTON RIPPLE ANIMATION
// --------------------------------------------------

function showRipple(
  event: ReactMouseEvent<HTMLDivElement>
) {

  if (!(event.target instanceof Element)) return

  const control = event.target.closest<HTMLElement>(
    "button:not(:disabled), a[href]"
  )

  if (!control) return

  if (
    window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches
  ) return

  const box = control.getBoundingClientRect()

  const x = event.detail
    ? event.clientX - box.left
    : box.width / 2

  const y = event.detail
    ? event.clientY - box.top
    : box.height / 2

  control.style.setProperty("--wave-x", x + "px")

  control.style.setProperty("--wave-y", y + "px")

  control.dataset.wave =
    control.dataset.wave === "a" ? "b" : "a"
}


// --------------------------------------------------
// REUSABLE API HOOK
// --------------------------------------------------

function useApi<T>(url: string, revision: number) {

  const [result, setResult] = useState<{
    url: string
    revision: number
    data: T | null
    error: boolean
  }>({
    url: "",
    revision: -1,
    data: null,
    error: false,
  })

  useEffect(() => {

    const controller = new AbortController()

    async function load() {

      try {

        const response = await fetch(url, {
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error("Request failed")
        }

        const data: T = await response.json()

        if (!controller.signal.aborted) {

          setResult({
            url,
            revision,
            data,
            error: false,
          })

        }

      } catch {

        if (!controller.signal.aborted) {

          setResult({
            url,
            revision,
            data: null,
            error: true,
          })

        }
      }
    }

    const timer = window.setTimeout(load, 250)

    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }

  }, [url, revision])

  return {

    data: result.url === url
      ? result.data
      : null,

    error:
      result.url === url &&
      result.revision === revision &&
      result.error,

    loading:
      result.url !== url ||
      result.revision !== revision,
  }
}


// --------------------------------------------------
// BUILD JOB FILTER PARAMETERS
// --------------------------------------------------

function jobPath(
  search: string,
  companies: string[],
  skills: string[],
  mode: Mode,
  page: number
) {

  const params = new URLSearchParams({
    limit: String(PAGE_SIZE + 1),
    offset: String(page * PAGE_SIZE),
  })

  if (search.trim()) {
    params.set("search", search.trim())
  }

  companies.forEach(name => {
    params.append("company", name)
  })

  skills.forEach(name => {
    params.append("skill", name)
  })

  if (skills.length > 1) {
    params.set("skill_mode", mode)
  }

  return "/api/jobs?" + params.toString()
}


// --------------------------------------------------
// SELECT OR DESELECT FILTER
// --------------------------------------------------

function toggle(values: string[], name: string) {

  return values.includes(name)
    ? values.filter(value => value !== name)
    : [...values, name]
}


// --------------------------------------------------
// CHECKBOX DROPDOWN COMPONENT
// --------------------------------------------------

type FilterProps = {
  label: "Companies" | "Skills"
  options: string[]
  selected: string[]
  onChange: (values: string[]) => void
  mode?: Mode
  onModeChange?: (mode: Mode) => void
}


function CheckboxFilter({
  label,
  options,
  selected,
  onChange,
  mode,
  onModeChange,
}: FilterProps) {

  const [open, setOpen] = useState(false)

  const [filter, setFilter] = useState("")

  const root = useRef<HTMLDivElement>(null)

  const trigger = useRef<HTMLButtonElement>(null)

  const panel = useRef<HTMLDivElement>(null)

  const id = useId()

  const noun = label.toLowerCase()

  const visible = options.filter(name =>
    name.toLowerCase().includes(
      filter.trim().toLowerCase()
    )
  )


  function close() {
    setOpen(false)
    setFilter("")
  }


  function done() {
    close()
    trigger.current?.focus()
  }


  // Close dropdown when clicking outside

  useEffect(() => {

    if (!open) return

    function outside(event: Event) {

      if (
        event.target instanceof Node &&
        !root.current?.contains(event.target)
      ) {
        close()
      }
    }

    document.addEventListener("pointerdown", outside)

    document.addEventListener("focusin", outside)

    panel.current?.scrollIntoView({
      block: "nearest",
    })

    return () => {

      document.removeEventListener(
        "pointerdown",
        outside
      )

      document.removeEventListener(
        "focusin",
        outside
      )
    }

  }, [open])


  return (

    <div
      ref={root}
      className="relative lg:w-48"

      onKeyDown={event => {

        if (open && event.key === "Escape") {
          event.preventDefault()
          done()
        }

      }}
    >

      {/* DROPDOWN BUTTON */}

      <button
        ref={trigger}
        type="button"
        aria-expanded={open}
        aria-controls={open ? id : undefined}

        onClick={() => open ? close() : setOpen(true)}

        className={`
          flex w-full items-center gap-2
          rounded-xl border px-4 py-3
          text-sm font-medium

          ${
            open || selected.length
              ? "border-indigo-400 bg-indigo-400/15 text-indigo-200"
              : "border-line bg-panel text-slate-100"
          }
        `}
      >

        <span className="truncate">

          {selected.length ? label : "All " + noun}

        </span>

        {selected.length > 0 && (

          <span className="rounded-full bg-[#5844d9] px-2 py-0.5 text-xs font-bold text-white">

            {selected.length}

          </span>

        )}

        <ChevronDown
          size={16}
          className={`
            ml-auto shrink-0
            ${open ? "rotate-180" : ""}
          `}
        />

      </button>


      {/* DROPDOWN CONTENT */}

      {open && (

        <div
          ref={panel}
          id={id}
          role="group"
          aria-label={label}

          className="
            filter-panel absolute right-0 z-30 mt-2
            w-full overflow-y-auto rounded-2xl
            border border-slate-600 bg-float
            p-3 text-sm shadow-xl
            lg:w-72 max-h-[75vh]
          "
        >

          {/* SEARCH INSIDE DROPDOWN */}

          <div className="flex items-center gap-2 rounded-lg border border-line px-3 py-2 focus-within:border-indigo-400">

            <Search
              size={16}
              className="text-slate-400"
            />

            <input
              type="search"
              value={filter}
              aria-label={"Find " + noun}
              placeholder={"Find " + noun}
              className="min-w-0 flex-1 outline-none"

              onChange={event =>
                setFilter(event.target.value)
              }
            />

          </div>


          {/* MATCH ANY / MATCH ALL */}

          {onModeChange && (

            <div className="mt-3 flex gap-1 rounded-lg bg-raised p-1">

              {(["any", "all"] as const).map(value => (

                <button
                  key={value}
                  type="button"
                  aria-pressed={mode === value}

                  onClick={() => onModeChange(value)}

                  className={`
                    flex-1 rounded-md py-1.5
                    text-xs font-semibold

                    ${
                      mode === value
                        ? "bg-indigo-600 text-white shadow-sm"
                        : "text-slate-200"
                    }
                  `}
                >

                  Match {value}

                </button>

              ))}

            </div>

          )}


          {/* CHECKBOX OPTIONS */}

          <div className="my-2 max-h-56 overflow-y-auto overscroll-contain">

            {visible.map(name => (

              <label
                key={name}

                className="
                  filter-option flex min-h-11
                  cursor-pointer items-center
                  gap-3 rounded-lg px-2 py-2
                  hover:bg-indigo-400/15
                  focus-within:bg-indigo-400/15
                "
              >

                <input
                  type="checkbox"

                  className="size-4 shrink-0 accent-indigo-500"

                  checked={selected.includes(name)}

                  onChange={() =>
                    onChange(toggle(selected, name))
                  }
                />

                {name}

              </label>

            ))}

            {!visible.length && (

              <p className="p-3 text-slate-300">

                No matches

              </p>

            )}

          </div>


          {/* DROPDOWN FOOTER */}

          <div className="flex items-center justify-between border-t border-line pt-2">

            <button
              type="button"
              disabled={!selected.length}
              onClick={() => onChange([])}
              className="px-2 py-1 text-slate-200 hover:text-indigo-200"
            >

              Clear

            </button>

            <button
              type="button"
              onClick={done}
              className="rounded-lg bg-[#5844d9] px-4 py-2 font-semibold text-white hover:bg-[#6652e6]"
            >

              Done

            </button>

          </div>

        </div>

      )}

    </div>
  )
}


// --------------------------------------------------
// MAIN APPLICATION
// --------------------------------------------------

export default function App() {
  const prepRoute = usePrepRoute()
  const [saved, setSaved] = useState<number[]>(readSaved)

  const [showSaved, setShowSaved] = useState(false)

  const [saveError, setSaveError] = useState(false)

  useEffect(() => {

    function sync(e: StorageEvent) {

      if (e.key === SAVE_KEY || e.key === null) {
        setSaved(readSaved())
      }

    }

    window.addEventListener("storage", sync)

    return () => {
      window.removeEventListener("storage", sync)
    }

  }, [])

  function toggleSaved(id: number) {

    const current = readSaved()

    const next = current.includes(id)
      ? current.filter(n => n !== id)
      : [id, ...current]

    try {

      localStorage.setItem(
        SAVE_KEY,
        JSON.stringify(next)
      )

      setSaved(next)
      setSaveError(false)

    } catch {

      setSaveError(true)

    }

  }


  const [search, setSearch] = useState("")

  const [companiesChosen, setCompaniesChosen] =
    useState<string[]>([])

  const [skillsChosen, setSkillsChosen] =
    useState<string[]>([])

  const [mode, setMode] = useState<Mode>("any")

  const [page, setPage] = useState(0)

  const [revision, setRevision] = useState(0)

  const [showUpdated, setShowUpdated] =
    useState(false)

  const listings = useRef<HTMLElement>(null)


  // --------------------------------------------------
  // FETCH BACKEND DATA
  // --------------------------------------------------

  const jobsRequest = useApi<Job[]>(
    jobPath(
      search,
      companiesChosen,
      skillsChosen,
      mode,
      page
    ),
    revision
  )

  const companiesRequest = useApi<Company[]>(
    "/api/companies",
    revision
  )

  const skillsRequest = useApi<string[]>(
    "/api/skills",
    revision
  )

  const analyticsRequest = useApi<Analytics>(
    "/api/analytics/skills",
    revision
  )


  const jobs = jobsRequest.data ?? []

  const companies = companiesRequest.data ?? []

  const skills = skillsRequest.data ?? []

  const analytics = analyticsRequest.data


  const busy =
    jobsRequest.loading ||
    companiesRequest.loading ||
    skillsRequest.loading ||
    analyticsRequest.loading


  // --------------------------------------------------
  // REFRESH FEEDBACK
  // --------------------------------------------------

  useEffect(() => {

    if (busy || !showUpdated) return

    const timer = window.setTimeout(
      () => setShowUpdated(false),
      1500
    )

    return () => window.clearTimeout(timer)

  }, [busy, showUpdated])


  function refresh() {

    setRevision(value => value + 1)

    setShowUpdated(true)
  }


  // --------------------------------------------------
  // PAGINATION
  // --------------------------------------------------

  function goToPage(next: number) {

    setPage(next)

    const reduced = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches

    listings.current?.scrollIntoView({
      behavior: reduced ? "auto" : "smooth",
      block: "start",
    })
  }


  // --------------------------------------------------
  // FILTER MANAGEMENT
  // --------------------------------------------------

  function changeCompanies(values: string[]) {

    setCompaniesChosen(values)

    setPage(0)
  }


  function changeSkills(values: string[]) {

    setSkillsChosen(values)

    setPage(0)
  }


  function selectSkill(name: string) {

    changeSkills(toggle(skillsChosen, name))
  }


  function clearFilters() {

    setSearch("")

    changeCompanies([])

    changeSkills([])

    setMode("any")
  }


  // --------------------------------------------------
  // DASHBOARD STATISTICS
  // --------------------------------------------------

  const stats = [

    {
      label: "Active internships",
      value: analytics?.active_jobs,
      icon: BriefcaseBusiness,
      colour: "bg-indigo-400/15 text-indigo-300",
    },

    {
      label: "Companies monitored",
      value: companiesRequest.data?.length,
      icon: Building2,
      colour: "bg-blue-400/15 text-blue-300",
    },

    {
      label: "Skills in demand",
      value: analytics?.skills.length,
      icon: CodeXml,
      colour: "bg-emerald-400/15 text-emerald-300",
    },

    {
      label: "Hiring platforms",

      value: companiesRequest.data
        ? new Set(
            companies.map(company => company.platform)
          ).size
        : null,

      icon: Layers,
      colour: "bg-orange-400/15 text-orange-300",
    },
  ]


  // --------------------------------------------------
  // ERROR HANDLING
  // --------------------------------------------------

  if (
    companiesRequest.error ||
    skillsRequest.error ||
    analyticsRequest.error
  ) {

    return (

      <main className="mx-auto max-w-xl p-10 text-center">

        <h1 className="text-2xl font-bold">

          Unable to load dashboard

        </h1>

        <p className="my-4">

          Check that FastAPI and PostgreSQL are running.

        </p>

        <button
          className="rounded-lg bg-indigo-600 px-5 py-3 text-white"
          onClick={refresh}
        >

          Try again

        </button>

      </main>
    )
  }


  // --------------------------------------------------
  // SELECTED FILTER TAGS
  // --------------------------------------------------

  const tags = [

    ...companiesChosen.map(name => ({

      name,

      kind: "company",

      remove: () =>
        changeCompanies(
          toggle(companiesChosen, name)
        ),
    })),

    ...skillsChosen.map(name => ({

      name,

      kind: "skill",

      remove: () => selectSkill(name),
    })),
  ]


  // --------------------------------------------------
  // WEBSITE INTERFACE
  // --------------------------------------------------

  return (

    <div
      className="min-h-screen bg-canvas"
      onClickCapture={showRipple}
    >

      {/* NAVIGATION */}

      <header className="border-b border-line bg-panel">

        <div className="mx-auto flex h-18 max-w-7xl items-center gap-3 px-5 lg:px-8">

          <span className="rounded-xl bg-indigo-600 p-2.5 text-white">

            <BriefcaseBusiness size={24} />

          </span>

          <h1 className="text-2xl font-extrabold tracking-tight text-slate-50">

            Tryn<span className="text-indigo-300">Apply</span>

          </h1>

          <span className="ml-auto hidden items-center gap-2 text-sm text-slate-300 sm:flex">

            <MapPin size={16} />

            Singapore

          </span>

          <button
            onClick={refresh}
            disabled={busy}
            aria-live="polite"

            className="
              ml-auto flex items-center gap-2
              rounded-lg border border-line
              px-3 py-2 text-sm text-slate-200
              hover:bg-raised sm:ml-2
            "
          >

            <RefreshCw
              size={16}

              className={
                showUpdated && busy
                  ? "animate-spin"
                  : ""
              }
            />

            {
              showUpdated && busy
                ? "Updating..."
                : showUpdated && !jobsRequest.error
                ? "Updated"
                : "Refresh"
            }

          </button>

        </div>

      </header>


      {/* MAIN CONTENT */}

      <PageNav preparing={prepRoute !== null} />
      {prepRoute ? (
        <Jobmaxxing
          id={prepRoute.id}
          stage={prepRoute.stage}
          catalog={skillsRequest.data ?? []}
          revision={revision}
        />
      ) : (
        <main className="mx-auto max-w-7xl px-5 py-10 lg:px-8">

        <h2 className="text-3xl font-bold tracking-tight text-slate-50 sm:text-4xl">

          Discover internships

        </h2>

        <p className="mt-2 mb-8 text-slate-300">

          Explore technology internships across Singapore.

        </p>




        {/* STATISTICS CARDS */}

        <div className="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-4">

          {stats.map((item) => {

            const Icon = item.icon

            return (

              <div
                key={item.label}

                className="
                  stat-card rounded-2xl border
                  border-line bg-panel p-5 shadow-sm
                "
              >

                <div
                  className={`
                    inline-flex rounded-xl p-3
                    ${item.colour}
                  `}
                >

                  <Icon size={22} />

                </div>

                <p className="mt-4 text-3xl font-bold text-slate-50">

                  {item.value ?? "—"}

                </p>

                <p className="mt-1 text-sm text-slate-300">

                  {item.label}

                </p>

              </div>

            )
          })}

        </div>


        {/* SEARCH AND FILTER SECTION */}

        <section
          aria-label="Filter internships"

          className="
            mb-8 rounded-2xl border border-line
            bg-panel p-4 shadow-sm
          "
        >

          <div className="flex flex-col gap-3 lg:flex-row lg:items-start">

            {/* SEARCH INPUT */}

            <label className="flex flex-1 items-center gap-3 rounded-xl border border-line px-4 py-3 focus-within:border-indigo-400">

              <Search
                size={20}
                className="shrink-0 text-slate-400"
              />

              <input
                type="search"

                aria-label="Search internships"

                maxLength={150}

                placeholder="Search roles or companies..."

                value={search}

                onChange={event => {
                  setSearch(event.target.value)
                  setPage(0)
                }}

                className="w-full min-w-0 text-sm outline-none"
              />

            </label>


            {/* MULTIPLE COMPANY FILTER */}

            <CheckboxFilter

              label="Companies"

              options={companies.map(
                company => company.company
              )}

              selected={companiesChosen}

              onChange={changeCompanies}
            />


            {/* MULTIPLE SKILL FILTER */}

            <CheckboxFilter

              label="Skills"

              options={skills}

              selected={skillsChosen}

              onChange={changeSkills}

              mode={mode}

              onModeChange={value => {
                setMode(value)
                setPage(0)
              }}
            />


            {/* CLEAR FILTER BUTTON */}

            <button
              onClick={clearFilters}

              disabled={
                !search &&
                !tags.length &&
                page === 0 &&
                mode === "any"
              }

              className="
                rounded-xl bg-indigo-400/15
                px-5 py-3 text-sm font-semibold
                text-indigo-300 hover:bg-indigo-400/25
              "
            >

              Clear filters

            </button>

          </div>


          {/* ACTIVE FILTER TAGS */}

          {tags.length > 0 && (

            <div className="mt-3 flex flex-wrap items-center gap-2">

              {tags.map(({ name, kind, remove }) => (

                <button
                  key={kind + name}

                  onClick={remove}

                  aria-label={`Remove ${kind} ${name}`}

                  className={`
                    filter-tag flex items-center
                    gap-2 rounded-full px-3 py-1.5
                    text-xs font-semibold

                    ${
                      kind === "company"
                        ? "bg-blue-400/15 text-blue-300"
                        : "bg-indigo-400/15 text-indigo-200"
                    }
                  `}
                >

                  {name}

                  <X size={14} />

                </button>

              ))}

              {skillsChosen.length > 1 && (

                <span className="text-xs text-slate-300">

                  Match {mode} selected skills

                </span>

              )}

            </div>

          )}

        </section>


        {/* TWO COLUMN LAYOUT */}

        <div className="grid grid-cols-1 gap-7 lg:grid-cols-3">


          {/* INTERNSHIP LISTINGS */}

          <section
            ref={listings}

            className="min-w-0 scroll-mt-5 lg:col-span-2"

            aria-busy={jobsRequest.loading}
          >


  <div className="mb-4 flex flex-wrap items-center gap-2">

    <button
      type="button"
      aria-pressed={!showSaved}
      className="
        rounded-xl px-4 py-2
        font-semibold
        hover:bg-raised
        aria-pressed:bg-indigo-600
      "
      onClick={() => setShowSaved(false)}
    >
      All internships
    </button>

    <button
      type="button"
      aria-pressed={showSaved}
      className="
        flex items-center gap-2
        rounded-xl px-4 py-2
        font-semibold
        hover:bg-raised
        aria-pressed:bg-indigo-600
      "
      onClick={() => setShowSaved(true)}
    >

      <SaveIcon size={17} />

      Saved ({saved.length})

    </button>

  </div>

  {saveError && (

    <p
      role="alert"
      className="mb-4 text-amber-300"
    >
      Could not update bookmarks.
      Check browser storage permissions.
    </p>

  )}

  {showSaved ? (

    <div className="space-y-4">

      <h3 className="text-xl font-bold">
        Saved internships
      </h3>

      <p className="text-sm text-slate-300">
        Saved in this browser. Search and filters
        apply to All internships.
      </p>

      {saved.length === 0 && (

        <button
          className="
            rounded-xl bg-raised
            p-4 text-indigo-200
          "
          onClick={() => setShowSaved(false)}
        >
          No bookmarks yet.
          Browse internships &rarr;
        </button>

      )}

      {saved.map(id => (

        <SavedRow
          key={id}
          id={id}
          remove={() => toggleSaved(id)}
        />

      ))}

    </div>

  ) : (

    <>

<h3 className="mb-5 text-xl font-bold text-slate-50">

              Internship listings

            </h3>


            {/* LOADING AND EMPTY STATES */}

            <div role="status" className="text-slate-300">

              {jobsRequest.loading && !jobsRequest.data && (

                <div className="rounded-2xl border border-line bg-panel p-10 text-center">

                  <RefreshCw
                    size={24}
                    className="mx-auto mb-3 animate-spin text-indigo-300"
                  />

                  Loading internships...

                </div>

              )}

              {jobsRequest.error && (

                <p>

                  Could not load these internships.
                  Try clearing the filters or refreshing.

                </p>

              )}

              {jobsRequest.data?.length === 0 && (

                <div className="rounded-2xl border border-line bg-panel p-10 text-center">

                  <Search
                    size={36}
                    className="mx-auto mb-4 text-slate-400"
                  />

                  <h4 className="text-lg font-semibold text-slate-50">

                    No internships found

                  </h4>

                  <p className="mt-2">

                    Try removing a filter or choosing another skill.

                  </p>

                  <button
                    onClick={clearFilters}

                    className="mt-4 font-semibold text-indigo-300"
                  >

                    Reset filters

                  </button>

                </div>

              )}

            </div>


            {/* INDIVIDUAL JOB CARDS */}

            <div className="space-y-4">

              {jobs.slice(0, PAGE_SIZE).map(job => (

                <JobCard job={job} key={job.job_id}

                  className="
                    job-card rounded-2xl border
                    border-line bg-panel p-6 shadow-sm
                  "
                >

                  <div className="flex items-start gap-4">

                    <div className="hidden size-12 shrink-0 items-center justify-center rounded-xl bg-indigo-400/15 text-lg font-bold text-indigo-200 sm:flex">

                      {job.company.slice(0, 2).toUpperCase()}

                    </div>


                    <div className="min-w-0 flex-1">

                      <p className="text-sm font-semibold text-indigo-300">

                        {job.company}

                      </p>

                      <h4 className="mt-1 text-lg font-bold text-slate-50">

                        {job.title}

                      </h4>

                      <p className="mt-2 flex items-center gap-2 text-sm text-slate-300">

                        <MapPin size={15} />

                        {
                          job.location === "Singapore, Singapore"
                            ? "Singapore"
                            : job.location
                        }

                      </p>

                    </div>


                    {/* JOB STATUS */}

                    <span
                      className={`
                        rounded-full px-3 py-1
                        text-xs font-semibold

                        ${
                          job.status === "Active"
                            ? "bg-emerald-400/15 text-emerald-300"
                            : job.status === "Pending"
                            ? "bg-amber-400/15 text-amber-300"
                            : "bg-raised text-slate-300"
                        }
                      `}
                    >

                      {job.status}

                    </span>

                  </div>


                  {/* JOB SKILLS */}

                  <div className="mt-5 flex flex-wrap gap-2">

                    {job.skills.map(name => (

                      <button
                        key={name}

                        onClick={() => selectSkill(name)}

                        aria-pressed={
                          skillsChosen.includes(name)
                        }

                        className={`
                          rounded-lg px-3 py-1.5
                          text-xs font-medium

                          ${
                            skillsChosen.includes(name)
                              ? "bg-indigo-600 text-white"
                              : "bg-raised text-slate-200 hover:bg-indigo-400/25"
                          }
                        `}
                      >

                        {name}

                      </button>

                    ))}

                  </div>


                  {/* APPLY BUTTON */}

                  <div className="mt-5 flex items-center justify-between border-t border-line pt-4">

                    <span className="text-xs text-slate-300 capitalize">

                      {job.platform}

                    </span>

                    {job.url && job.status === "Active" && (

                      <a
                        aria-label={
                          `Apply for ${job.title} at ${job.company} in a new tab`
                        }

                        href={job.url}

                        target="_blank"

                        rel="noopener noreferrer"

                        className="
                          flex items-center gap-2
                          rounded-lg bg-indigo-600
                          px-4 py-2 text-sm font-semibold
                          text-white hover:bg-indigo-500
                        "
                      >

                        Apply now

                        <ArrowUpRight size={16} />

                      </a>

                    )}

                  </div>


    <SaveButton
      active={saved.includes(job.job_id)}
      title={job.title}
      toggle={() => toggleSaved(job.job_id)}
    />

    </JobCard>


              ))}

            </div>


            {/* PAGINATION */}

            <div className="mt-6 flex items-center justify-between">

              <button

                disabled={
                  page === 0 || jobsRequest.loading
                }

                onClick={() => goToPage(page - 1)}

                className="
                  flex items-center gap-2
                  rounded-lg border border-line
                  bg-panel px-4 py-2 text-sm
                  hover:bg-raised
                "
              >

                <ChevronLeft size={16} />

                Previous

              </button>


              <span className="text-sm text-slate-300">

                Page {page + 1}

              </span>


              <button

                disabled={
                  jobs.length <= PAGE_SIZE ||
                  jobsRequest.loading
                }

                onClick={() => goToPage(page + 1)}

                className="
                  flex items-center gap-2
                  rounded-lg border border-line
                  bg-panel px-4 py-2 text-sm
                  hover:bg-raised
                "
              >

                Next

                <ChevronRight size={16} />

              </button>

            </div>


    </>
  )}
</section>


          {/* SKILL ANALYTICS SIDEBAR */}

          <aside>

            <div className="rounded-2xl border border-line bg-panel p-6 shadow-sm lg:sticky lg:top-6">

              <h3 className="mb-2 flex items-center gap-3 text-lg font-bold text-slate-50">

                <TrendingUp
                  size={22}
                  className="text-indigo-300"
                />

                Top skills in demand

              </h3>


              <p className="mb-6 text-sm text-slate-300">

                Across {analytics?.jobs_with_skills ?? "—"} active
                internships with detected skills.

              </p>


              <div className="space-y-5">

                {analytics?.skills.slice(0, 8).map(item => (

                  <button
                    key={item.skill}

                    onClick={() => selectSkill(item.skill)}

                    aria-pressed={
                      skillsChosen.includes(item.skill)
                    }

                    className="
                      skill-bar block w-full
                      text-left text-sm text-slate-100
                      hover:text-indigo-300
                    "
                  >

                    <span className="mb-2 flex justify-between">

                      <span className="font-semibold">

                        {
                          skillsChosen.includes(item.skill)
                            ? "✓ "
                            : ""
                        }

                        {item.skill}

                      </span>

                      <span className="text-slate-300">

                        {item.percentage.toFixed(1)}%

                      </span>

                    </span>


                    <span className="block h-2 overflow-hidden rounded-full bg-raised">

                      <span
                        className={`
                          progress-fill block h-full
                          rounded-full

                          ${
                            skillsChosen.includes(item.skill)
                              ? "bg-emerald-400"
                              : "bg-indigo-400"
                          }
                        `}

                        style={{
                          width: item.percentage + "%",
                        }}
                      />

                    </span>

                  </button>

                ))}

              </div>


              <p className="mt-6 border-t border-line pt-4 text-xs text-slate-300">

                Select skills to add or remove filters.

              </p>

            </div>

          </aside>

        </div>

      </main>
      )}


      {/* FOOTER */}

      <footer className="mt-10 border-t border-line bg-panel py-6 text-center text-sm text-slate-300">

        TrynApply · Singapore Technology Internships

      </footer>

    </div>
  )
}

function JobCard({
  job,
  className,
  children
}: {
  job: Job
  className: string
  children: ReactNode
}) {

  const [open, setOpen] = useState(false)

  return (
    <>
      <article
        className={className + " cursor-pointer"}
        onClick={e => {

          if (!(e.target instanceof Element)) return

          if (
            e.target.closest(
              "a, button, input, label, select"
            )
          ) return

          if (!window.getSelection()?.toString()) {
            setOpen(true)
          }
        }}
      >

        {children}
        <PrepareLink id={job.job_id} />

        <button
          type="button"
          aria-haspopup="dialog"
          aria-label={"View details for " + job.title}
          className="
            mt-2 rounded-lg px-2
            text-sm font-semibold
            text-indigo-300
            hover:bg-raised
          "
          onClick={() => setOpen(true)}
        >
          View details &rarr;
        </button>

      </article>

      {open && (
        <PostingDialog
          job={job}
          close={() => setOpen(false)}
        />
      )}
    </>
  )
}


function PostingDialog({
  job,
  close
}: {
  job: Job
  close: () => void
}) {

  const ref = useRef<HTMLDialogElement>(null)

  const [retry, setRetry] = useState(0)

  const { data, error, loading } = useApi<{
    description: string | null
    employment: string | null
    status: string
    url: string | null
  }>(
    "/api/jobs/" + job.job_id + "/details",
    retry
  )

  useEffect(() => {

    const el = ref.current!

    el.showModal()

    const old = document.body.style.overflow

    document.body.style.overflow = "hidden"

    return () => {
      el.close()
      document.body.style.overflow = old
    }

  }, [])

  return (

    <dialog
      ref={ref}
      aria-label={job.title}
      onCancel={close}
      onClick={e => {
        if (e.target === e.currentTarget) close()
      }}
      className="
        filter-panel
        m-auto
        w-[94vw]
        max-w-2xl
        rounded-2xl
        border
        border-line
        bg-panel
        p-0
        text-slate-100
        shadow-2xl
        backdrop:bg-black/70
      "
    >

      <div className="flex max-h-[85dvh] flex-col">

        <header
          className="
            flex items-start justify-between
            gap-4 border-b border-line p-5
          "
        >

          <div>

            <p className="font-semibold text-indigo-300">
              {job.company}
            </p>

            <h2 className="mt-1 text-xl font-bold">
              {job.title}
            </h2>

          </div>

          <button
            aria-label="Close details"
            onClick={close}
            className="
              rounded-lg bg-raised px-3
              text-xl hover:bg-indigo-600
            "
          >
            &times;
          </button>

        </header>

        <div
          className="
            min-h-0 overflow-y-auto
            overscroll-contain p-5
          "
          tabIndex={0}
        >

          <p className="text-sm text-slate-300">

            {[
              job.location,
              job.platform,
              data?.employment,
              data?.status
            ].filter(Boolean).join(" | ")}

          </p>

          <div className="mt-4 flex flex-wrap gap-2">

            {job.skills.map(s => (

              <span
                key={s}
                className="
                  rounded-lg bg-raised
                  px-3 py-1
                  text-sm text-indigo-200
                "
              >
                {s}
              </span>

            ))}

          </div>

          <PrepareLink id={job.job_id} />

          <h3 className="mb-3 mt-6 font-bold">
            Job description
          </h3>

          {loading ? (

            <p role="status">
              Loading description...
            </p>

          ) : error ? (

            <p role="alert">

              Could not load details.

              <button
                className="ml-3 text-indigo-300"
                onClick={() => setRetry(n => n + 1)}
              >
                Retry
              </button>

            </p>

          ) : (

            <p
              className="
                whitespace-pre-wrap
                text-sm leading-7
                text-slate-200
                [overflow-wrap:anywhere]
              "
            >

              {data?.description ||
                "No description saved for this listing yet."}

            </p>

          )}

        </div>

        <footer
          className="
            flex items-center justify-between
            border-t border-line p-4
          "
        >

          <button
            className="
              rounded-lg px-3 hover:bg-raised
            "
            onClick={close}
          >
            Back to listings
          </button>

          {data?.status === "Active" &&
            data.url &&
            /^https?:\/\//i.test(data.url) && (

            <a
              href={data.url}
              target="_blank"
              rel="noopener noreferrer"
              className="
                rounded-xl bg-indigo-600
                px-4 py-2 font-semibold
                hover:bg-indigo-500
              "
            >
              Apply now &nearr;
            </a>

          )}

        </footer>

      </div>

    </dialog>

  )
}


const SAVE_KEY = "trynapply.saved.v1"


function readSaved(): number[] {

  try {

    const raw: unknown = JSON.parse(
      localStorage.getItem(SAVE_KEY) ?? "[]"
    )

    if (!Array.isArray(raw)) return []

    return Array.from(
      new Set(
        raw.filter(
          (id): id is number =>
            typeof id === "number" &&
            Number.isSafeInteger(id) &&
            id > 0
        )
      )
    )

  } catch {

    return []

  }

}


function SaveButton({
  active,
  title,
  toggle
}: {
  active: boolean
  title: string
  toggle: () => void
}) {

  return (

    <button

      type="button"

      aria-pressed={active}

      aria-label={"Bookmark " + title}

      onClick={toggle}

      className="
        float-right mt-2
        inline-flex items-center gap-2
        rounded-lg px-3
        text-sm font-semibold
        text-indigo-200
        hover:bg-raised
        aria-pressed:bg-indigo-500/20
      "

    >

      <SaveIcon
        key={String(active)}
        size={17}
        fill={active ? "currentColor" : "none"}
        className={active ? "filter-tag" : ""}
      />

      {active ? "Saved" : "Save"}

    </button>

  )

}


function SavedRow({
  id,
  remove
}: {
  id: number
  remove: () => void
}) {

  const [retry, setRetry] = useState(0)

  const {
    data: job,
    error,
    loading
  } = useApi<Job>(
    "/api/jobs/" + id,
    retry
  )

  if (loading) {

    return (
      <p role="status">
        Loading listing #{id}...
      </p>
    )

  }

  if (error || !job) {

    return (

      <div
        className="
          rounded-xl border
          border-line bg-panel p-4
        "
      >

        Listing #{id} is unavailable
        or could not load.

        <button
          className="mx-3 text-indigo-300"
          onClick={() => setRetry(n => n + 1)}
        >
          Retry
        </button>

        <button
          className="text-rose-300"
          onClick={remove}
        >
          Remove
        </button>

      </div>

    )

  }

  return (

    <JobCard
      job={job}
      className="
        rounded-2xl border
        border-line bg-panel
        p-5 hover:border-indigo-400
      "
    >

      <p className="text-sm text-indigo-300">

        {job.company} | {job.status}

      </p>

      <h4 className="my-2 text-lg font-bold">

        {job.title}

      </h4>

      <p className="text-sm text-slate-300">

        {job.location}

      </p>

      <SaveButton
        active
        title={job.title}
        toggle={remove}
      />

    </JobCard>

  )

}
