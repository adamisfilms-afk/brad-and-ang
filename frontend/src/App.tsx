import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, type Directory, type Entry, type Person } from './lib/api'
import { storage, type Board } from './lib/storage'
import { GuessInput } from './components/GuessInput'
import { HelpModal } from './components/HelpModal'
import { Row, heat } from './components/Row'

type Mode = 'daily' | 'practice'
type Reveal = { secret: Person; closest: (Person & { rank: number })[] }

export default function App() {
  const [dir, setDir] = useState<Directory | null>(null)
  const [mode, setMode] = useState<Mode>('daily')
  const [daily, setDaily] = useState<{ number: number; date: string } | null>(null)
  const [board, setBoard] = useState<Board | null>(null)
  const [msg, setMsg] = useState<{ text: string; tone?: 'hot' | 'cold' | 'warn' } | null>(null)
  const [flashId, setFlashId] = useState<string | null>(null)
  const [reveal, setReveal] = useState<Reveal | null>(null)
  const [help, setHelp] = useState(!storage.seenHelp)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => { api.people().then(d => { storage.setBuild(d.build); setDir(d) }).catch(e => setError(String(e.message ?? e))) }, [])

  const update = useCallback((b: Board) => { storage.save(b); setBoard(b) }, [])

  // Load (or create) the board for the current mode
  const loadGame = useCallback(async (m: Mode, fresh = false) => {
    if (!dir) return
    setBoard(null); setReveal(null); setMsg(null)
    try {
      let game: string
      if (m === 'daily') {
        const d = await api.daily(); setDaily(d); game = d.game
      } else {
        game = (!fresh && storage.practiceGame) || (await api.practice()).game
        storage.practiceGame = game
      }
      const saved = storage.load(game)
      if (saved?.gender) {  // boards saved before the gender rule have no gender: start fresh
        setBoard(saved)
        if (saved.status !== 'playing') setReveal(await api.reveal(game))
        return
      }
      // One anchor reveals the secret's gender: Brad Pitt = a man, Angelina Jolie = a woman
      const st = await api.start(game)
      const a = await api.guess(game, st.anchorId)
      const b: Board = { game, gender: st.gender, status: a.isWin ? 'won' : 'playing', entries: [{ ...a, anchor: true, n: 0 }] }
      update(b)
      if (b.status === 'won') setReveal(await api.reveal(game))
    } catch (e) { setError(String((e as Error).message)) }
  }, [dir, update])

  useEffect(() => { loadGame(mode) }, [mode, loadGame])

  const guesses = board?.entries.filter(e => !e.anchor && !e.hint).length ?? 0
  const hints = board?.entries.filter(e => e.hint).length ?? 0
  const best = board ? Math.min(...board.entries.map(e => e.rank)) : 0
  const sorted = useMemo(() => [...(board?.entries ?? [])].sort((a, b) => a.rank - b.rank), [board])
  const latest = board && board.entries.length > 1 ? board.entries[board.entries.length - 1] : null
  const anchor = board?.entries.find(e => e.anchor)
  const isBrad = board?.gender === 'M'

  // Final-10 clue: once any guess (or hint) lands in ranks 2-10, unlock a one-line description of the secret
  useEffect(() => {
    if (!board || board.status !== 'playing' || board.clue) return
    const close = board.entries.find(e => e.rank >= 2 && e.rank <= 10)
    if (!close) return
    let live = true
    api.clue(board.game, close.id).then(r => { if (live) update({ ...board, clue: r.clue }) }).catch(() => {})
    return () => { live = false }
  }, [board, update])

  const add = async (entry: Entry, b: Board) => {
    const prevBest = Math.min(...b.entries.map(e => e.rank))
    const next: Board = { ...b, entries: [...b.entries, entry] }
    if (entry.isWin) next.status = 'won'
    update(next)
    if (entry.isWin) { setMsg(null); setReveal(await api.reveal(b.game)) }
    else if (entry.rank < prevBest) setMsg({ text: `🔥 Warmer! New best — #${entry.rank.toLocaleString()}`, tone: 'hot' })
    else setMsg({ text: `🧊 Colder than your best (#${prevBest.toLocaleString()})`, tone: 'cold' })
  }

  const onPick = async (id: string) => {
    if (!board || busy || board.status !== 'playing') return
    const dup = board.entries.find(e => e.id === id)
    if (dup) {
      setMsg({ text: `You already tried ${dup.display_name}`, tone: 'warn' })
      setFlashId(null); requestAnimationFrame(() => setFlashId(id))
      document.querySelector(`[data-rank="${dup.rank}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      return
    }
    setBusy(true)
    try { const r = await api.guess(board.game, id); await add({ ...r, n: guesses + 1 }, board) }
    catch (e) { setMsg({ text: String((e as Error).message), tone: 'warn' }) }
    finally { setBusy(false) }
  }

  const onHint = async () => {
    if (!board || busy) return
    setBusy(true)
    try {
      const r = await api.hint(board.game, best, board.entries.map(e => e.id))
      await add({ ...r, hint: true, n: guesses }, board)
      setMsg({ text: `💡 Hint: ${r.display_name} is #${r.rank.toLocaleString()}`, tone: 'hot' })
    } finally { setBusy(false) }
  }

  const onGiveUp = async () => {
    if (!board || !confirm('Give up and reveal the answer?')) return
    update({ ...board, status: 'gaveup' })
    setReveal(await api.reveal(board.game))
  }

  const share = () => {
    if (!board) return
    const ents = board.entries.filter(e => !e.anchor)
    const sq = (c: string) => ents.filter(e => heat(e.rank) === c).length
    const title = mode === 'daily' ? `Brad or Angelina #${daily?.number}` : 'Brad or Angelina (practice)'
    const side = isBrad ? 'Brad game 💙' : 'Angelina game 💗'
    const text = `${title}\n${board.status === 'won' ? `Got it in ${guesses} guess${guesses === 1 ? '' : 'es'}` : 'Gave up'}${hints ? ` + ${hints} hint${hints > 1 ? 's' : ''}` : ''} · ${side}\n🟩 ${sq('var(--color-hot)')}  🟨 ${sq('var(--color-warm)')}  🟥 ${sq('var(--color-cold)')}\n${location.origin}`
    navigator.clipboard?.writeText(text).then(() => setMsg({ text: 'Copied to clipboard!', tone: 'hot' }))
  }

  const total = board?.entries[0]?.total ?? dir?.people.length ?? 0
  const done = board && board.status !== 'playing'

  return (
    <div className="mx-auto min-h-dvh max-w-xl px-4 pb-16 pt-5">
      <header className="flex items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold leading-none tracking-tight sm:text-4xl">
            <span className="text-brad">Brad</span> <span className="text-xl italic text-ink/40 sm:text-2xl">or</span> <span className="text-angie">Angelina</span>
          </h1>
          <p className="mt-1 text-sm text-ink/55">
            {mode === 'daily' && daily ? `Daily #${daily.number} · ${new Date(daily.date + 'T00:00:00Z').toLocaleDateString(undefined, { day: 'numeric', month: 'short', timeZone: 'UTC' })}` : 'Practice mode · unlimited'}
          </p>
        </div>
        <button onClick={() => setHelp(true)} aria-label="How to play"
          className="grid h-9 w-9 shrink-0 place-items-center rounded-full border-2 border-ink font-display font-bold">?</button>
      </header>

      <nav className="mt-4 flex gap-2">
        {(['daily', 'practice'] as Mode[]).map(m => (
          <button key={m} onClick={() => setMode(m)}
            className={`rounded-full border-2 border-ink px-4 py-1 text-sm font-semibold capitalize ${mode === m ? 'bg-ink text-paper' : ''}`}>{m}</button>
        ))}
        {mode === 'practice' && (
          <button onClick={() => loadGame('practice', true)} className="ml-auto rounded-full px-3 py-1 text-sm font-semibold underline underline-offset-2">New game ↻</button>
        )}
      </nav>

      {error && <p className="mt-6 rounded-lg bg-cold/15 p-3 text-sm">Couldn't reach the server: {error}</p>}

      {/* The signature: Brad or Angelina? The anchor tells you if the secret is a man or a woman */}
      {anchor && board && (
        <section className="anim-pop mt-5 flex items-center gap-4 rounded-xl p-4 text-white"
          style={{ background: isBrad ? 'var(--color-brad)' : 'var(--color-angie)' }}>
          <div className="min-w-0 flex-1">
            <div className="text-xs font-semibold uppercase tracking-wide text-white/75">{isBrad ? "It's a Brad" : "It's an Angelina"}</div>
            <div className="font-display text-xl font-extrabold leading-tight">The secret person is a {isBrad ? 'man' : 'woman'}</div>
            <div className="mt-0.5 text-xs text-white/80">Only {isBrad ? 'men' : 'women'} count, out of {anchor.total.toLocaleString()} people</div>
          </div>
          <div className="text-right">
            <div className="text-xs font-semibold text-white/75">{isBrad ? 'Brad Pitt' : 'Angelina Jolie'}</div>
            <div className="font-display text-2xl font-extrabold tabular-nums">#{anchor.rank.toLocaleString()}</div>
          </div>
        </section>
      )}

      {board?.clue && board.status === 'playing' && (
        <section role="status" className="anim-pop mt-3 flex items-start gap-3 rounded-xl border-2 border-ink bg-warm/25 p-3 shadow-[3px_3px_0_var(--color-ink)]">
          <span className="text-2xl leading-none">🕵️</span>
          <div>
            <div className="text-xs font-semibold uppercase tracking-wide text-ink/60">You're in the final 10. Here's a clue</div>
            <div className="font-display text-lg font-extrabold leading-snug">{board.clue}</div>
          </div>
        </section>
      )}

      {!done && (
        <section className="mt-5">
          <GuessInput dir={dir} gender={board?.gender ?? null} disabled={!board || busy} onPick={onPick}
            onBlocked={(name, g) => setMsg({ text: `${name} is ${g}. Today's secret is a ${isBrad ? 'man' : 'woman'}, so only ${isBrad ? 'men' : 'women'} count.`, tone: 'warn' })}
            onUnknown={t => setMsg({ text: `"${t}" isn't on our list of ${total.toLocaleString()} famous people`, tone: 'warn' })} />
          <div className="mt-3 flex items-center gap-3 text-sm">
            <span className="text-ink/60">Guesses: <b className="text-ink">{guesses}</b>{hints > 0 && <> · Hints: <b className="text-ink">{hints}</b></>}</span>
            <span className="ml-auto flex gap-2">
              <button onClick={onHint} disabled={busy || !board} className="rounded-full border-2 border-ink px-3 py-1 font-semibold disabled:opacity-40">💡 Hint</button>
              <button onClick={onGiveUp} disabled={busy || !board} className="rounded-full px-3 py-1 font-semibold text-ink/60 disabled:opacity-40">Give up</button>
            </span>
          </div>
        </section>
      )}

      {msg && !done && (
        <p className={`mt-3 rounded-lg px-3 py-2 text-sm font-medium ${msg.tone === 'hot' ? 'bg-hot/15' : msg.tone === 'cold' ? 'bg-brad/10' : 'bg-warm/20'}`}>{msg.text}</p>
      )}

      {done && reveal && (
        <section className="anim-pop mt-5 rounded-2xl border-2 border-ink bg-white p-5 shadow-[4px_4px_0_var(--color-ink)]">
          <p className="text-sm font-semibold uppercase tracking-wide text-ink/50">{board!.status === 'won' ? '🎉 You got it!' : 'The answer was'}</p>
          <p className="font-display text-3xl font-extrabold">{reveal.secret.display_name}</p>
          <p className="text-sm text-ink/60">{reveal.secret.occupation}</p>
          <p className="mt-2 text-sm">
            {board!.status === 'won' ? <>Found in <b>{guesses}</b> guess{guesses === 1 ? '' : 'es'}{hints ? <> and <b>{hints}</b> hint{hints > 1 ? 's' : ''}</> : null}. </> : null}
            {board!.clue && <>Clue: <i>{board!.clue}</i>.</>}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <button onClick={share} className="rounded-xl bg-ink px-4 py-2 font-semibold text-paper">Share result</button>
            <button onClick={() => mode === 'practice' ? loadGame('practice', true) : setMode('practice')} className="rounded-xl border-2 border-ink px-4 py-2 font-semibold">
              {mode === 'practice' ? 'New game' : 'Play practice'}
            </button>
          </div>
          {msg?.text === 'Copied to clipboard!' && <p className="mt-2 text-sm text-hot">Copied!</p>}
          <details className="mt-4">
            <summary className="cursor-pointer text-sm font-semibold">Closest 100 people</summary>
            <ol className="mt-2 max-h-80 space-y-0.5 overflow-y-auto text-sm">
              {reveal.closest.map(p => (
                <li key={p.id} className="flex justify-between gap-2"><span className="truncate">{p.display_name} <span className="text-ink/40">{p.occupation}</span></span><span className="tabular-nums text-ink/60">#{p.rank}</span></li>
              ))}
            </ol>
          </details>
        </section>
      )}

      {latest && !done && (
        <ul className="mt-4"><Row key={latest.id + '-latest'} e={latest} latest /></ul>
      )}

      <ul className="mt-4 space-y-1.5">
        {sorted.map(e => <Row key={e.id} e={e} flash={flashId === e.id} />)}
      </ul>

      {!board && !error && <p className="mt-10 text-center text-ink/40">Loading…</p>}

      <footer className="mt-12 text-center text-xs text-ink/40">
        People from <a className="underline" href="https://pantheon.world">Pantheon</a> · descriptions from Wikipedia (CC BY-SA)
      </footer>

      {help && <HelpModal total={total} onClose={() => { setHelp(false); storage.seenHelp = true }} />}
    </div>
  )
}
