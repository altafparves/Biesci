const tools = [
  { title: "Topic map", sub: "Topics by year", icon: "▦", tint: "bg-bg text-brand" },
  { title: "Lecturer dossier", sub: "Question style profile", icon: "☺", tint: "bg-warn-bg text-ink" },
  { title: "Exam prediction", sub: "Generating…", icon: "◎", tint: "bg-bg text-brand", progress: true },
  { title: "Practice set", sub: "Opens a dialog", icon: "✎", tint: "bg-warn-bg text-ink" },
];

export function StudioPanel() {
  return (
    <aside className="rounded-[28px] bg-surface p-6 shadow-sm">
      <h2 className="text-[22px]">Studio</h2>
      <p className="text-[11px] text-muted">Generate insights on demand.</p>
      <ul className="mt-4 space-y-3">
        {tools.map((t) => (
          <li key={t.title}>
            <button className="flex w-full items-center gap-3 rounded-2xl bg-surface p-4 text-left shadow-sm">
              <span className={`flex h-10 w-10 items-center justify-center rounded-full ${t.tint}`}>{t.icon}</span>
              <span className="flex-1">
                <span className="block text-[15px]">{t.title}</span>
                <span className={`block text-[11px] ${t.progress ? "text-brand" : "text-muted"}`}>{t.sub}</span>
              </span>
            </button>
            {t.progress && <div className="mx-4 -mt-2 h-1 w-1/3 rounded-full bg-brand" />}
          </li>
        ))}
      </ul>
    </aside>
  );
}
