const BASE = import.meta.env.VITE_API_BASE_URL ?? ''

export type Person = { id: string; display_name: string; occupation: string | null }
export type Scored = Person & { rank: number; total: number; isWin: boolean }
export type Entry = Scored & { hint?: boolean; anchor?: boolean; n: number }
export type Gender = 'M' | 'F'
export type Directory = { build: string; people: [string, string, string, string, string][] }  // id, name, occupation, search key, gender

async function j<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(BASE + path, init)
  if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? r.statusText)
  return r.json()
}

export const api = {
  people: () => j<Directory>('/api/people'),
  daily: () => j<{ game: string; date: string; number: number }>('/api/daily'),
  practice: () => j<{ game: string }>('/api/practice'),
  start: (game: string) => j<{ gender: Gender; anchorId: string; total: number }>(`/api/start?game=${encodeURIComponent(game)}`),
  clue: (game: string, proof: string) =>
    j<{ clue: string }>(`/api/clue?game=${encodeURIComponent(game)}&proof=${encodeURIComponent(proof)}`),
  guess: (game: string, guessId: string) =>
    j<Scored>('/api/guess', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ game, guessId }) }),
  hint: (game: string, best: number, exclude: string[]) =>
    j<Scored>(`/api/hint?game=${encodeURIComponent(game)}&best=${best}&exclude=${encodeURIComponent(exclude.join(','))}`),
  reveal: (game: string) =>
    j<{ secret: Person; closest: (Person & { rank: number })[] }>(`/api/reveal?game=${encodeURIComponent(game)}`),
}
