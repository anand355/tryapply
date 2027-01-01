import { useEffect, useRef, useSyncExternalStore } from "react"
import { route } from "./jobPrep"

function subscribeHash(fn: () => void) {
  window.addEventListener("hashchange", fn)
  return () => window.removeEventListener("hashchange", fn)
}

export function usePrepRoute() {
  const hash = useSyncExternalStore(subscribeHash, () => window.location.hash)
  const current = route(hash)
  const previous = useRef("")
  useEffect(() => {
    const target = route(hash)
    const sameJob = target?.id && target.id === route(previous.current)?.id
    previous.current = hash
    const stageHeading = sameJob && document.getElementById("jm-stage")
    if (stageHeading) {
      stageHeading.focus({preventScroll:true})
      document.querySelector(".jm-tabs")?.scrollIntoView({block:"start"})
    } else if (hash.startsWith("#/")) {
      document.getElementById("jm-heading")?.focus({preventScroll:true})
      window.scrollTo(0,0)
    }
  }, [hash])
  return current
}
