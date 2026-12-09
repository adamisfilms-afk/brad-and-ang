import type { Entry } from '../lib/api'

export function heat(rank: number) {
  if (rank <= 250) return 'var(--color-hot)'
  if (rank <= 2500) return 'var(--color-warm)'
  return 'var(--color-cold)'
}

export function width(rank: number, total: number) {
  return Math.max(2, 100 - (Math.log(rank) / Math.log(total)) * 100)
}

export function Row({ e, latest, flash }: { e: Entry; latest?: boolean; flash?: boolean }) {
  const tag = e.anchor ? (e.display_name.startsWith('Brad') ? 'anchor-b' : 'anchor-a') : e.hint ? 'hint' : null
  return (
    <li
      className={`relative overflow-hidden rounded-lg bg-white/70 ${latest ? 'ring-2 ring-ink anim-pop' : ''} ${flash ? 'anim-flash' : ''}`}
      data-rank={e.rank}
    >
      <div className="absolute inset-y-0 left-0 opacity-30 transition-all duration-500"
        style={{ width: `${width(e.rank, e.total)}%`, background: heat(e.rank) }} />
      <div className="relative flex items-center gap-2 px-3 py-2">
        <span className="min-w-0 flex-1 truncate">
          <span className="font-medium">{e.display_name}</span>
          {e.occupation && <span className="ml-2 text-xs text-ink/50">{e.occupation}</span>}
        </span>
        {tag === 'anchor-b' && <Badge c="var(--color-brad)">anchor</Badge>}
        {tag === 'anchor-a' && <Badge c="var(--color-angie)">anchor</Badge>}
        {tag === 'hint' && <Badge c="#777">hint</Badge>}
        <span className="w-16 text-right font-display text-lg font-semibold tabular-nums">
          {e.rank === 1 ? '🎯' : `#${e.rank.toLocaleString()}`}
        </span>
      </div>
    </li>
  )
}

function Badge({ c, children }: { c: string; children: string }) {
  return <span className="rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-white" style={{ background: c }}>{children}</span>
}
