import type { UserProfile } from "@/lib/types";

const CITIZEN_TOKEN_KEY = "cv_token_citizen";
const CITIZEN_USER_KEY = "cv_user_citizen";
const BANK_TOKEN_KEY = "cv_token_bank";
const BANK_USER_KEY = "cv_user_bank";

export type SessionScope = "citizen" | "bank";

export function saveSession(scope: SessionScope, token: string, user: UserProfile) {
  if (typeof window === "undefined") return;
  localStorage.setItem(scope === "citizen" ? CITIZEN_TOKEN_KEY : BANK_TOKEN_KEY, token);
  localStorage.setItem(
    scope === "citizen" ? CITIZEN_USER_KEY : BANK_USER_KEY,
    JSON.stringify(user)
  );
}

export function getToken(scope: SessionScope): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(scope === "citizen" ? CITIZEN_TOKEN_KEY : BANK_TOKEN_KEY);
}

export function getStoredUser(scope: SessionScope): UserProfile | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(scope === "citizen" ? CITIZEN_USER_KEY : BANK_USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserProfile;
  } catch {
    return null;
  }
}

export function clearSession(scope: SessionScope) {
  if (typeof window === "undefined") return;
  localStorage.removeItem(scope === "citizen" ? CITIZEN_TOKEN_KEY : BANK_TOKEN_KEY);
  localStorage.removeItem(scope === "citizen" ? CITIZEN_USER_KEY : BANK_USER_KEY);
}
