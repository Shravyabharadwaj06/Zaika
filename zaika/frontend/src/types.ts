export type Language = "en" | "hi" | "kn" | "ta" | "te" | "mixed";

export interface Restaurant {
  id: string;
  name: string;
  area: string;
  city: string;
  cuisines: string[];
  rating: number;
  rating_count: number;
  delivery_time_min: number;
  cost_for_two: number;
  veg_only: boolean;
  tags: string[];
  image?: string | null;
}

export interface MenuItem {
  id: string;
  restaurant_id: string;
  name: string;
  description: string;
  price: number;
  category: string;
  veg: boolean;
  spicy: boolean;
  tags: string[];
  in_stock: boolean;
}

export interface RestaurantWithMenu extends Restaurant {
  menu: MenuItem[];
}

export interface SearchOption {
  item: MenuItem;
  restaurant: Restaurant;
  score: number;
}

export interface Address {
  id: string;
  label: string;
  line1: string;
  line2: string;
  area: string;
  city: string;
  pincode: string;
  is_default: boolean;
}

export interface User {
  id: string;
  name: string;
  phone: string;
  preferred_language: Language;
  addresses: Address[];
}

export interface BillLine {
  key: string;
  label: string;
  amount: number;
}

export interface Bill {
  lines: BillLine[];
  subtotal: number;
  packaging: number;
  delivery: number;
  platform: number;
  gst: number;
  total: number;
  free_delivery: boolean;
  currency: string;
}

export interface CartLine {
  item_id: string;
  name: string;
  restaurant_id: string;
  restaurant_name: string;
  price: number;
  quantity: number;
  veg: boolean;
}

export interface Cart {
  session_id: string;
  lines: CartLine[];
  bill: Bill;
  item_count: number;
  restaurant_id: string | null;
  restaurant_name: string | null;
}

export interface OrderStatus {
  code: "placed" | "confirmed" | "preparing" | "out_for_delivery" | "delivered" | "cancelled";
  label: string;
  at: string | null;
}

export interface Order {
  id: string;
  session_id: string;
  user_id: string;
  restaurant_id: string;
  restaurant_name: string;
  items: CartLine[];
  bill: Bill;
  payment_mode: "upi" | "cod";
  address: Address;
  status: string;
  placed_at: string;
  eta_minutes: number;
  tracking: OrderStatus[];
}

export interface UIEvent {
  type: string;
  payload: Record<string, unknown>;
}

export interface TurnResponse {
  session_id: string;
  transcript: string;
  reply: string;
  language: Language;
  intent: string;
  confidence: number;
  slots: Record<string, unknown>;
  nlu_source: string;
  stage: string;
  ask: string | null;
  options: SearchOption[];
  cart: Cart;
  bill: Bill;
  order: Order | null;
  events: UIEvent[];
  needs_text_input: boolean;
  audio_base64: string | null;
  audio_mime: string | null;
  latency_ms: number;
}

export interface SessionStartResponse {
  session_id: string;
  language: Language;
  user: User;
  addresses: Address[];
  cart: Cart;
  greeting: string;
  ask: string | null;
  audio_base64: string | null;
  audio_mime: string | null;
}

export interface Category {
  name: string;
  count: number;
}
