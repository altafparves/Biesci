"use client";

// The signed-in session, kept in localStorage. Components subscribe so they follow login and logout.
import { useSyncExternalStore } from "react";

const TOKEN_KEY = "biesci.authToken";
const REFRESH_KEY = "biesci.refreshToken";
const CHANGE_EVENT = "biesci:session-changed";

export const GUEST = "guest";

function read(key: string): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

export const getAuthToken = () => read(TOKEN_KEY);
export const getRefreshToken = () => read(REFRESH_KEY);

function write(access: string | null, refresh: string | null) {
  try {
    for (const [key, value] of [
      [TOKEN_KEY, access],
      [REFRESH_KEY, refresh],
    ] as const) {
      if (value) window.localStorage.setItem(key, value);
      else window.localStorage.removeItem(key);
    }
  } catch {
    // Storage is blocked or full: the session cannot be kept.
  }
  document.documentElement.toggleAttribute("data-authed", access !== null);
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

export const setSession = (access: string, refresh: string | null) => write(access, refresh);
export const clearSession = () => write(null, null);

function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGE_EVENT, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGE_EVENT, onChange);
  };
}

// Identifies who is signed in. It stays the same when only the access token is renewed.
export function currentSessionKey(): string {
  const token = getAuthToken();
  if (!token) return GUEST;
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return String(JSON.parse(atob(payload)).sub ?? token);
  } catch {
    return token;
  }
}

// null while rendering on the server and during hydration, when the session is not known yet.
export function useSessionKey(): string | null {
  return useSyncExternalStore<string | null>(subscribe, currentSessionKey, () => null);
}
