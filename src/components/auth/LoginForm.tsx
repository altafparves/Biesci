"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { errorMessage, loginUser } from "@/lib/api";
import { resetWorkspaces } from "@/lib/workspaceStore";
import { fieldClass } from "./AuthCard";

export function LoginForm() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  return (
    <form
      className="mt-6"
      onSubmit={async (e) => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        const email = String(data.get("email") ?? "");
        const password = String(data.get("password") ?? "");
        setBusy(true);
        setError(null);
        try {
          await loginUser(email, password);
          resetWorkspaces(); // offline data left by whoever used this browser before
          router.push("/");
        } catch (cause) {
          setError(errorMessage(cause));
        } finally {
          setBusy(false);
        }
      }}
    >
      <h2 className="text-[17px]">Login</h2>

      <label className="mt-4 block text-[13px] text-muted">
        Email
        <input type="email" name="email" autoComplete="email" required className={fieldClass} />
      </label>
      <label className="mt-4 block text-[13px] text-muted">
        Password
        <input type="password" name="password" autoComplete="current-password" required className={fieldClass} />
      </label>

      {error && (
        <p role="alert" className="mt-4 rounded-xl bg-danger-bg px-3 py-2 text-[13px] text-[#b3392f]">
          {error}
        </p>
      )}

      <p className="mt-4 text-[13px]">
        <Link href="/login" className="text-brand underline">
          Forgotten your username or password?
        </Link>
      </p>

      <div className="mt-6 flex justify-end gap-3">
        <Link href="/" className="rounded-full border border-brand/40 px-5 py-2.5 text-[15px]">
          Cancel
        </Link>
        <button
          type="submit"
          disabled={busy}
          className="rounded-full bg-brand px-6 py-2.5 text-[15px] text-white disabled:opacity-60"
        >
          {busy ? "Logging in…" : "Login"}
        </button>
      </div>

      <p className="mt-6 text-center text-[13px] text-muted">
        Don&apos;t have an account?{" "}
        <Link href="/signup" className="text-brand underline">
          Sign up
        </Link>
      </p>
    </form>
  );
}
