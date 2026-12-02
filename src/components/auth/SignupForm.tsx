"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { registerUser } from "@/lib/api";
import { fieldClass } from "./AuthCard";

export function SignupForm() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const mismatch = confirm !== "" && confirm !== password;

  return (
    <form
      className="mt-6"
      onSubmit={async (e) => {
        e.preventDefault();
        if (mismatch) return;
        const data = new FormData(e.currentTarget);
        const email = String(data.get("email") ?? "");
        await registerUser(email, password);
        router.push("/");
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

      <div className="mt-6 flex justify-end gap-3">
        <Link href="/" className="rounded-full border border-brand/40 px-5 py-2.5 text-[15px]">
          Cancel
        </Link>
        <button type="submit" className="rounded-full bg-brand px-6 py-2.5 text-[15px] text-white">
          Sign up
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
