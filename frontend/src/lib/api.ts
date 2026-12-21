import { apiUrl } from "./config";
import type {
  Address,
  Cart,
  Category,
  Language,
  LocationCity,
  LocationInfo,
  MenuItem,
  Offer,
  Order,
  Restaurant,
  RestaurantWithMenu,
  SearchOption,
  SessionStartResponse,
  TurnResponse,
  User,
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

  restaurants: (
    params: { q?: string; cuisine?: string; veg?: boolean; max_cost?: number; city?: string } = {},
  ) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.cuisine) search.set("cuisine", params.cuisine);
    if (params.veg) search.set("veg", "true");
    if (params.max_cost) search.set("max_cost", String(params.max_cost));
    if (params.city) search.set("city", params.city);
    const suffix = search.toString() ? `?${search.toString()}` : "";
    return request<Restaurant[]>(`/api/restaurants${suffix}`);
  },

  categories: (city?: string) => {
    const suffix = city ? `?city=${encodeURIComponent(city)}` : "";
    return request<{ categories: Category[] }>(`/api/categories${suffix}`);
  },

  locations: () => request<{ cities: LocationCity[] }>("/api/locations"),

  updateLocation: (
    sessionId: string,
    payload: { address_id?: string; city?: string; area?: string },
  ) =>
    request<{ location: LocationInfo; user: User | null; cart: Cart; restaurant_count: number }>(
      `/api/session/${encodeURIComponent(sessionId)}/location`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),

  updateProfile: (
    userId: string,
    payload: { name?: string; phone?: string; preferred_language?: Language },
  ) =>
    request<User>(`/api/users/${encodeURIComponent(userId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  addAddress: (
    userId: string,
    payload: Omit<Address, "id">,
  ) =>
    request<User>(`/api/users/${encodeURIComponent(userId)}/addresses`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateAddress: (
    userId: string,
    addressId: string,
    payload: Partial<Omit<Address, "id">>,
  ) =>
    request<User>(
      `/api/users/${encodeURIComponent(userId)}/addresses/${encodeURIComponent(addressId)}`,
      { method: "PATCH", body: JSON.stringify(payload) },
    ),

  deleteAddress: (userId: string, addressId: string) =>
    request<User>(
      `/api/users/${encodeURIComponent(userId)}/addresses/${encodeURIComponent(addressId)}`,
      { method: "DELETE" },
    ),

  offers: (params: { city?: string; restaurant_id?: string; session_id?: string } = {}) => {
    const search = new URLSearchParams();
    if (params.city) search.set("city", params.city);
    if (params.restaurant_id) search.set("restaurant_id", params.restaurant_id);
    if (params.session_id) search.set("session_id", params.session_id);
    const suffix = search.toString() ? `?${search.toString()}` : "";
    return request<{ offers: Offer[]; city?: string | null }>(`/api/offers${suffix}`);
  },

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

  applyOffer: (sessionId: string, code: string) =>
    request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}/offer`, {
      method: "POST",
      body: JSON.stringify({ code }),
    }),

  removeOffer: (sessionId: string) =>
    request<Cart>(`/api/cart/${encodeURIComponent(sessionId)}/offer`, { method: "DELETE" }),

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
