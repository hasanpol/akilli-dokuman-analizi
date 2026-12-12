export class ApiError extends Error {
  constructor(readonly code: string, message: string, readonly detail = "") { super(message); }
}
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch("/api" + path, init);
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiError(error?.code ?? "NETWORK", error?.message ?? "Sunucuya ulaşılamadı.", error?.detail);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}
export function json(method: string, body: unknown): RequestInit {
  return { method, headers: { "Content-Type":"application/json" }, body:JSON.stringify(body) };
}
