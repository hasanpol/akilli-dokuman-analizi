export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly detail = "",
  ) {
    super(message);
  }
}
export async function fetchApi(
  path: string,
  init: RequestInit = {},
): Promise<Response> {
  let response: Response;
  try {
    response = await fetch("/api" + path, init);
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError("NETWORK", "Sunucuya ulaşılamadı.");
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiError(
      error?.code ?? "NETWORK",
      error?.message ?? "Sunucuya ulaşılamadı.",
      error?.detail,
    );
  }
  return response;
}
export async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const response = await fetchApi(path, init);
  if (response.status === 204) return undefined as T;
  return response.json();
}
export function json(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}
