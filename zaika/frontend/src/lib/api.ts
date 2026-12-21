import { apiUrl } from "./config";
import type {
  Address,
  Cart,
  Category,
  Language,
  MenuItem,
  Order,
  Restaurant,
  RestaurantWithMenu,
  SearchOption,
  SessionStartResponse,
  TurnResponse,
} from "../types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), {
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      ...init,
    });
  } catch {
    throw new ApiError("Cannot reach the Zaika backend. Is it running?", 0);
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* keep generic detail */
    }
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export const api = {
  startSession: (language: Language) =>
    request<SessionStartResponse>("/api/session", {
      method: "POST",
      body: JSON.stringify({ language }),
    }),

  restaurants: (params: { q?: string; cuisine?: string; veg?: boolean; max_cost?: number } = {}) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.cuisine) search.set("cuisine", params.cuisine);
    if (params.veg) search.set("veg", "true");
    if (params.max_cost) search.set("max_cost", String(params.max_cost));
    const suffix = search.toString() ? `?${search.toString()}` : "";
    return request<Restaurant[]>(`/api/restaurants${suffix}`);
  },

  categories: () => request<{ categories: Category[] }>("/api/categories"),

  restaurant: (id: string) => request<RestaurantWithMenu>(`/api/restaurants/${encodeURIComponent(id)}`),

  searchItems: (params: { q?: string; budget?: number; diet?: string; limit?: number }) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.budget) search.set("budget", String(params.budget));
    if (params.diet) search.set("diet", params.diet);
    search.set("limit", String(params.limit ?? 8));
    return request<SearchOption[]>(`/api/search/items?${search.toString()}`);
  },

  getCart: (sessionId: string) => request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}`),

  addToCart: (sessionId: string, itemId: string, quantity = 1) =>
    request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}/items`, {
      method: "POST",
      body: JSON.stringify({ item_id: itemId, quantity }),
    }),

  updateCartItem: (sessionId: string, itemId: string, quantity: number) =>
    request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}/items/${encodeURIComponent(itemId)}`, {
      method: "PATCH",
      body: JSON.stringify({ quantity }),
    }),

  removeCartItem: (sessionId: string, itemId: string) =>
    request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}/items/${encodeURIComponent(itemId)}`, {
      method: "DELETE",
    }),

  clearCart: (sessionId: string) =>
    request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}/clear`, { method: "POST" }),

  placeOrder: (sessionId: string, paymentMode: "upi" | "cod", addressId?: string) =>
    request<Order>("/api/orders", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, payment_mode: paymentMode, address_id: addressId }),
    }),

  trackOrder: (orderId: string) => request<Order>(`/api/orders/${encodeURIComponent(orderId)}/track`),

  turn: (sessionId: string, payload: { text?: string; audio_base64?: string; audio_mime?: string; language?: Language }) =>
    request<TurnResponse>("/api/voice/turn", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, ...payload }),
    }),

  sessionInfo: (sessionId: string) =>
    request<{ found: boolean; addresses?: Address[]; last_order_id?: string | null }>(
      `/api/session/${encodeURIComponent(sessionId)}`,
    ),
};

export type { MenuItem };
