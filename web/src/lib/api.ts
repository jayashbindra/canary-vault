import { getToken, type SessionScope } from "@/lib/auth";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export const WS_BASE_URL =
  process.env.NEXT_PUBLIC_WS_URL?.replace(/\/$/, "") ||
  API_BASE_URL.replace(/^http/, "ws");

interface FetchOptions extends RequestInit {
  scope?: SessionScope;
}

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { scope, headers, ...rest } = options;
  const token = scope ? getToken(scope) : null;

  const isFormData = typeof FormData !== "undefined" && rest.body instanceof FormData;
  const mergedHeaders: HeadersInit = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(headers || {}),
  };

  const resp = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: mergedHeaders,
    cache: "no-store",
  });

  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const err = await resp.json();
      if (err && typeof err.detail === "string") detail = err.detail;
    } catch {
      // keep fallback detail
    }
    throw new Error(detail);
  }

  return (await resp.json()) as T;
}

export async function downloadWithAuth(path: string, scope: SessionScope, filename: string) {
  const token = getToken(scope);
  const resp = await fetch(`${API_BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!resp.ok) {
    throw new Error(`Export failed (${resp.status})`);
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
