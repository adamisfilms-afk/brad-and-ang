export function HelpModal({ total, onClose }: { total: number; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink/50 p-4 sm:items-center" onClick={onClose}>
      <div className="max-h-[85vh] w-full max-w-md overflow-y-auto rounded-2xl border-2 border-ink bg-paper p-6 shadow-[5px_5px_0_var(--color-ink)]"
        onClick={e => e.stopPropagation()}>
        <h2 className="font-display text-2xl font-extrabold">How to play</h2>
        <div className="mt-3 space-y-3 text-[15px] leading-relaxed">
          <p>There's a secret famous person. Guess anyone born since 1900, from any field. Each guess gets a <b>rank</b>: how close that person is to the secret, out of {total.toLocaleString()} people.</p>
          <p><b>#1 is the secret.</b> #2 is the closest person to them, and so on. Get the rank down to find them.</p>
          <p><b className="text-brad">Brad</b> or <b className="text-angie">Angelina</b>? Every game starts with one of them as a free guess. <b className="text-brad">Brad Pitt</b> means the secret is a man, and only men can be guessed. <b className="text-angie">Angelina Jolie</b> means it's a woman, and only women count.</p>
          <p>Get any guess into the <b>top 10</b> and you'll unlock a clue, like <i>"American actor in their 50s"</i>.</p>
          <p>Closeness comes from an AI language model that has read each person's Wikipedia introduction. People with similar descriptions (same team, same band, same era, same job) end up close together.</p>
          <p className="rounded-lg bg-white/70 p-3 text-sm">⚠️ The model judges how people are <i>described</i>, not how you think of them. Some ranks will feel random. That's part of the game.</p>
          <p className="text-sm text-ink/60">Stuck? A <b>hint</b> shows you a person about halfway between your best guess and the answer. The daily puzzle is the same for everyone and resets at midnight UTC. Practice games are unlimited.</p>
        </div>
        <button onClick={onClose} className="mt-5 w-full rounded-xl bg-ink py-3 font-semibold text-paper">Let's play</button>
      </div>
    </div>
  )
}
