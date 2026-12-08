"use client";

export function EmptyWorkspaceState({ hasFiles = false }: { hasFiles?: boolean }) {
  // Uploading lives in the Sources panel, so this button brings the user there.
  function goToUpload() {
    const sources = document.getElementById("sources-panel");
    sources?.scrollIntoView({ behavior: "smooth", block: "start" });
    const browseBtn = sources?.querySelector<HTMLButtonElement>("[data-browse-files]");
    browseBtn?.focus();
    browseBtn?.click();
  }

  // Papers are in but nothing was generated (all failed, or generation was skipped by the plan).
  if (hasFiles) {
    return (
      <section className="flex flex-col items-center rounded-[28px] border-2 border-dashed border-brand/40 bg-surface px-8 py-16 text-center">
        <span className="flex h-14 w-14 items-center justify-center rounded-full bg-accent text-2xl">▦</span>
        <h2 className="mt-5 text-[22px]">No insights yet</h2>
        <p className="mt-2 max-w-md text-[15px] text-muted">
          Your papers are in, but nothing has been generated from them. Use the generators in the Studio panel, or
          add more papers if some files failed.
        </p>
      </section>
    );
  }

  return (
    <section className="flex flex-col items-center rounded-[28px] border-2 border-dashed border-brand/40 bg-surface px-8 py-16 text-center">
      <span className="flex h-14 w-14 items-center justify-center rounded-full bg-accent text-2xl">▦</span>
      <h2 className="mt-5 text-[22px]">No insights yet</h2>
      <p className="mt-2 max-w-md text-[15px] text-muted">
        Upload your past exam papers and Biesci will build your topic map, lecturer profile, exam prediction and
        practice set.
      </p>
      <button
        type="button"
        onClick={goToUpload}
        className="mt-6 cursor-pointer rounded-full bg-brand px-6 py-2.5 text-[15px] text-white transition hover:bg-brand-deep"
      >
        Upload past exams
      </button>
    </section>
  );
}
