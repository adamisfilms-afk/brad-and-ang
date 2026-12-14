import { useMemo, useRef, useState } from 'react'
import type { Directory, Gender } from '../lib/api'

const fold = (s: string) => s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().trim()
const WORD: Record<string, string> = { M: 'male', F: 'female' }

export function GuessInput({ dir, gender, disabled, onPick, onBlocked, onUnknown }: {
  dir: Directory | null
  gender: Gender | null          // only this gender can be guessed in this game
  disabled: boolean
  onPick: (id: string) => void
  onBlocked: (name: string, gender: string) => void
  onUnknown: (text: string) => void
}) {
  const [q, setQ] = useState('')
  const [sel, setSel] = useState(0)
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLInputElement>(null)

  const results = useMemo(() => {
    const f = fold(q)
    if (!dir || f.length < 2) return []
    const starts: Directory['people'] = [], words: Directory['people'] = []
    for (const p of dir.people) {               // already sorted by fame
      if (p[3].startsWith(f)) starts.push(p)
      else if (p[3].includes(' ' + f)) words.push(p)
      if (starts.length >= 8) break
    }
    return [...starts, ...words].slice(0, 8)
  }, [q, dir])

  const blocked = (p: Directory['people'][number]) => !!gender && p[4] !== gender

  const choose = (p: Directory['people'][number]) => {
    if (blocked(p)) { onBlocked(p[1], WORD[p[4]] ?? 'not eligible'); return }
    onPick(p[0]); setQ(''); setOpen(false); setSel(0); ref.current?.focus()
  }

  const submit = () => {
    if (!q.trim()) return
    const exact = dir?.people.find(p => p[3] === fold(q))
    if (results[sel] && open) choose(results[sel])
    else if (exact) choose(exact)
    else onUnknown(q)
  }

  return (
    <div className="relative">
      <input
        ref={ref}
        value={q}
        readOnly={disabled}
        autoFocus
        placeholder={dir ? `Type a famous ${gender === 'F' ? 'woman' : gender === 'M' ? 'man' : 'person'}…` : 'Loading people…'}
        className="w-full rounded-xl border-2 border-ink bg-white px-4 py-3 text-lg shadow-[3px_3px_0_var(--color-ink)] outline-none placeholder:text-ink/35 read-only:opacity-60"
        onChange={e => { setQ(e.target.value); setOpen(true); setSel(0) }}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={e => {
          if (e.key === 'ArrowDown') { e.preventDefault(); setSel(s => Math.min(s + 1, results.length - 1)) }
          else if (e.key === 'ArrowUp') { e.preventDefault(); setSel(s => Math.max(s - 1, 0)) }
          else if (e.key === 'Enter') { e.preventDefault(); submit() }
          else if (e.key === 'Escape') setOpen(false)
        }}
      />
      {open && results.length > 0 && (
        <ul className="absolute z-20 mt-1 w-full overflow-hidden rounded-xl border-2 border-ink bg-white shadow-lg">
          {results.map((p, i) => {
            const off = blocked(p)
            return (
              <li key={p[0]}
                onMouseDown={e => { e.preventDefault(); choose(p) }}
                onMouseEnter={() => setSel(i)}
                aria-disabled={off}
                className={`flex justify-between gap-3 px-4 py-2 ${off ? 'cursor-not-allowed' : 'cursor-pointer'} ${i === sel ? 'bg-paper' : ''}`}>
                <span className={`truncate ${off ? 'text-ink/30 line-through decoration-ink/20' : ''}`}>{p[1]}</span>
                {off
                  ? <span className="shrink-0 self-center rounded-full bg-ink/5 px-2 py-0.5 text-xs font-medium text-ink/45">is {WORD[p[4]] ?? 'not eligible'}</span>
                  : <span className="shrink-0 self-center text-xs text-ink/50">{p[2]}</span>}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
