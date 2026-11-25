// Biesci mark: a stack of exam papers.
export function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden>
      <rect x="4" y="3" width="20" height="24" rx="4" fill="#019acd" />
      <rect x="9" y="7" width="20" height="22" rx="4" fill="#ffcd2a" />
      <path d="M14 15h10M14 20h7" stroke="#141414" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
