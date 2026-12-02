const API_URL = process.env.NEXT_PUBLIC_API_URL;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// Every backend response uses the envelope { success, message, data }.
// Resolves only for successful responses; any failure throws an ApiError carrying the
// backend's user-facing message so components can display it directly.
export async function apiRequest(path, init) {
  if (!API_URL) {
    throw new ApiError("NEXT_PUBLIC_API_URL is not configured", null);
  }

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError("Unable to reach the backend", null);
  }

  let body;
  try {
    body = await response.json();
  } catch {
    throw new ApiError(`Unexpected response from the backend (status ${response.status})`, response.status);
  }

  if (!response.ok || !body.success) {
    throw new ApiError(body.message || `Request failed with status ${response.status}`, response.status);
  }

  return body;
}
