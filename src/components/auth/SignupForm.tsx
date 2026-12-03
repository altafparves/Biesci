"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { errorMessage, registerUser } from "@/lib/api";
import { resetWorkspaces } from "@/lib/workspaceStore";
import { fieldClass } from "./AuthCard";

export function SignupForm() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const mismatch = confirm !== "" && confirm !== password;

  return (
    <form
      className="mt-6"
      onSubmit={async (e) => {
        e.preventDefault();
        if (mismatch) return;
        const data = new FormData(e.currentTarget);
        const email = String(data.get("email") ?? "");
        setBusy(true);
        setError(null);
        try {
          await registerUser(email, password);
          resetWorkspaces(); // offline data left by whoever used this browser before
          router.push("/");
        } catch (cause) {
          setError(errorMessage(cause));
        } finally {
          setBusy(false);
        }
      }}
    >
      <h2 className="text-[17px]">Sign up</h2>

      <label className="mt-4 block text-[13px] text-muted">
        Email
        <input type="email" name="email" autoComplete="email" required className={fieldClass} />
      </label>
      <label className="mt-4 block text-[13px] text-muted">
        Password
        <input
          type="password"
          name="password"
          autoComplete="new-password"
          required
          minLength={8}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className={fieldClass}
        />
      </label>
      <label className="mt-4 block text-[13px] text-muted">
        Confirm password
        <input
          type="password"
          name="confirm"
          autoComplete="new-password"
          required
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          aria-invalid={mismatch}
          aria-describedby={mismatch ? "confirm-error" : undefined}
          className={fieldClass}
        />
      </label>
      {mismatch && (
        <p id="confirm-error" role="alert" className="mt-2 text-[13px] text-[#b3392f]">
          Passwords do not match.
        </p>
      )}

      {error && (
        <p role="alert" className="mt-4 rounded-xl bg-danger-bg px-3 py-2 text-[13px] text-[#b3392f]">
          {error}
        </p>
      )}

      <div className="mt-6 flex justify-end gap-3">
        <Link href="/" className="rounded-full border border-brand/40 px-5 py-2.5 text-[15px]">
          Cancel
        </Link>
        <button
          type="submit"
          disabled={busy}
          className="rounded-full bg-brand px-6 py-2.5 text-[15px] text-white disabled:opacity-60"
        >
          {busy ? "Signing up…" : "Sign up"}
        </button>
      </div>

      <p className="mt-6 text-center text-[13px] text-muted">
        Already have an account?{" "}
        <Link href="/login" className="text-brand underline">
          Login
        </Link>
      </p>
    </form>
  );
}
