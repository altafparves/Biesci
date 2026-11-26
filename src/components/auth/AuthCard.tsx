import { Logo } from "@/components/Logo";

// The centered card shared by /login and /signup.
export function AuthCard({ children }: { children: React.ReactNode }) {
  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-2xl bg-surface p-8 shadow-sm">
        <div className="flex items-start justify-between gap-4">
          <h1 className="font-serif text-[32px] leading-tight">Welcome to Biesci!</h1>
          <Logo size={40} />
        </div>
        {children}
      </div>
    </main>
  );
}

export const fieldClass =
  "mt-1 block w-full rounded-xl border border-brand/40 bg-surface px-4 py-3 text-[15px] text-ink";
