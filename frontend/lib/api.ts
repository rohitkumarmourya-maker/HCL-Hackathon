
const API_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

export async function apiRequest(
  endpoint: string,
  options: RequestInit = {}
) {
  const headers = new Headers(options.headers);

  // Support both JSON requests and future ZIP uploads
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  // Get JWT from browser storage
  const token =
    typeof window !== "undefined"
      ? sessionStorage.getItem("access_token")
      : null;

  // Attach token to protected API requests
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => null);

  // Handle backend errors
  if (!response.ok) {
    if (typeof data?.detail === "string") {
      throw new Error(data.detail);
    }

    if (Array.isArray(data?.detail)) {
      throw new Error(
        data.detail
          .map((error: { msg: string }) => error.msg)
          .join(", ")
      );
    }

    throw new Error("Request failed. Please try again.");
  }

  return data;
}
