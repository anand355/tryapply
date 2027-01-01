import { useSyncExternalStore } from "react"

type Profile = { skills: string[]; hours: number; done: string[] }
const key = "trynapply.study.v1"
const listeners = new Set<() => void>()
function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}
function loadProfile(): Profile | null {
  try {
    const p = JSON.parse(localStorage.getItem(key) || "null")
    const strings = (x: unknown) => Array.isArray(x) && x.every(v => typeof v === "string")
    if (p && strings(p.skills) && strings(p.done) && [2,4,6,8].includes(p.hours)) return p
  } catch { /* Use this tab if browser storage is disabled. */ }
  return null
}
let profile = loadProfile()
export let storageError = false
export function save(next: Profile | null) {
  profile = next
  try {
    if (next) localStorage.setItem(key, JSON.stringify(next))
    else localStorage.removeItem(key)
    storageError = false
  } catch { storageError = true }
  listeners.forEach(fn => fn())
}
export function useProfile() {
  return useSyncExternalStore(subscribe, () => profile)
}

export function toggle(items: string[], value: string) {
  return items.includes(value) ? items.filter(v => v !== value) : [...items, value]
}
