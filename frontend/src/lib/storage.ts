import type { Entry, Gender } from './api'

export type Board = {
  game: string
  entries: Entry[]          // anchors + guesses + hints, in submission order
  status: 'playing' | 'won' | 'gaveup'
  gender: Gender           // M = Brad game (men only), F = Angelina game (women only)
  clue?: string            // final-10 clue, once unlocked
}

let build = ''
const KEY = (game: string) => `boa:board:${build}:${game}`

export const storage = {
  setBuild(b: string) { build = b },  // boards from an older data build are ignored
  load(game: string): Board | null {
    try { return JSON.parse(localStorage.getItem(KEY(game)) ?? 'null') } catch { return null }
  },
  save(b: Board) { localStorage.setItem(KEY(b.game), JSON.stringify(b)) },
  get practiceGame() { return localStorage.getItem('boa:practice') },
  set practiceGame(g: string | null) { g ? localStorage.setItem('boa:practice', g) : localStorage.removeItem('boa:practice') },
  get seenHelp() { return localStorage.getItem('boa:help') === '1' },
  set seenHelp(v: boolean) { localStorage.setItem('boa:help', v ? '1' : '0') },
}
