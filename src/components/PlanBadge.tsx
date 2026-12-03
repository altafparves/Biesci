const styles: Record<string, string> = {
  free: "bg-line text-ink",
  cram: "bg-accent text-ink",
  ace: "bg-night text-surface",
};

// Small pill showing the user's plan name.
export function PlanBadge({ plan }: { plan: string }) {
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-[11px] capitalize ${styles[plan] ?? styles.free}`}>{plan}</span>
  );
}
