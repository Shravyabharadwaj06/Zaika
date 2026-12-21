export const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/$/, "");

export function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

/** WebSocket URL for the live voice channel (dev: same origin, proxied by Vite). */
export function wsUrl(sessionId: string, language: string): string {
  const explicit = (import.meta.env.VITE_WS_URL ?? "").replace(/\/$/, "");
  const query = `session_id=${encodeURIComponent(sessionId)}&language=${encodeURIComponent(language)}`;
  if (explicit) return `${explicit}?${query}`;
  if (API_BASE) {
    const url = new URL(API_BASE);
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    url.pathname = "/ws";
    url.search = "";
    return `${url.toString()}?${query}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws?${query}`;
}
