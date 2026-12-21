import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { wsUrl } from "../lib/config";
import { speakReply, stopSpeaking } from "../lib/speech";
import type {
  Address,
  Cart,
  Language,
  Order,
  SearchOption,
  SessionStartResponse,
  TurnResponse,
  UIEvent,
  User,
} from "../types";

export type VoiceState = "idle" | "listening" | "thinking" | "speaking";
export type WsState = "connecting" | "open" | "closed";

export interface ChatMessage {
  id: number;
  role: "user" | "assistant" | "system";
  text: string;
  meta?: string;
}

export interface Highlight {
  target: string;
  item_id?: string;
  nonce: number;
}

interface AppContextValue {
  ready: boolean;
  bootError: string | null;
  sessionId: string | null;
  user: User | null;
  addresses: Address[];
  language: Language;
  cart: Cart | null;
  bill: Cart["bill"] | null;
  options: SearchOption[];
  lastTurn: TurnResponse | null;
  messages: ChatMessage[];
  voiceState: VoiceState;
  wsState: WsState;
  needsTextInput: boolean;
  highlight: Highlight | null;
  lastOrderId: string | null;
  cartBusy: boolean;
  setVoiceState: (state: VoiceState) => void;
  setNeedsTextInput: (value: boolean) => void;
  setLanguage: (language: Language) => void;
  sendTurn: (input: { text?: string; audioBase64?: string; audioMime?: string }) => Promise<void>;
  addToCart: (itemId: string, quantity?: number) => Promise<void>;
  updateQuantity: (itemId: string, quantity: number) => Promise<void>;
  removeItem: (itemId: string) => Promise<void>;
  clearCart: () => Promise<void>;
  refreshCart: () => Promise<void>;
  placeOrder: (paymentMode: "upi" | "cod", addressId?: string) => Promise<Order>;
  trackOrder: (orderId: string) => Promise<Order>;
  clearHighlight: () => void;
}

const AppContext = createContext<AppContextValue | null>(null);

const LANG_KEY = "zaika.language";
const ORDER_KEY = "zaika.lastOrderId";

function loadLanguage(): Language {
  const saved = window.localStorage.getItem(LANG_KEY);
  return saved === "hi" || saved === "kn" || saved === "en" ? saved : "en";
}

export function AppProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [ready, setReady] = useState(false);
  const [bootError, setBootError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [language, setLanguageState] = useState<Language>(loadLanguage);
  const [cart, setCart] = useState<Cart | null>(null);
  const [options, setOptions] = useState<SearchOption[]>([]);
  const [lastTurn, setLastTurn] = useState<TurnResponse | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [voiceState, setVoiceState] = useState<VoiceState>("idle");
  const [wsState, setWsState] = useState<WsState>("connecting");
  const [needsTextInput, setNeedsTextInput] = useState(false);
  const [highlight, setHighlight] = useState<Highlight | null>(null);
  const [lastOrderId, setLastOrderId] = useState<string | null>(() =>
    window.localStorage.getItem(ORDER_KEY),
  );
  const [cartBusy, setCartBusy] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const messageId = useRef(0);
  const languageRef = useRef(language);
  const sessionRef = useRef<string | null>(null);
  const speakToken = useRef(0);
  const pendingTimer = useRef<number | null>(null);

  const clearPending = useCallback(() => {
    if (pendingTimer.current) {
      window.clearTimeout(pendingTimer.current);
      pendingTimer.current = null;
    }
  }, []);

  languageRef.current = language;
  sessionRef.current = sessionId;

  const pushMessage = useCallback((role: ChatMessage["role"], text: string, meta?: string) => {
    messageId.current += 1;
    const id = messageId.current;
    setMessages((current) => [...current.slice(-40), { id, role, text, meta }]);
  }, []);

  const speak = useCallback(async (text: string, lang: Language, audio?: string | null, mime?: string | null) => {
    const token = ++speakToken.current;
    setVoiceState("speaking");
    try {
      await speakReply(text, lang, audio, mime);
    } finally {
      if (speakToken.current === token) setVoiceState("idle");
    }
  }, []);

  const applyEvent = useCallback(
    (event: UIEvent, result: TurnResponse) => {
      const payload = event.payload ?? {};
      if (event.type === "highlight") {
        setHighlight({
          target: String(payload.target ?? ""),
          item_id: payload.item_id ? String(payload.item_id) : undefined,
          nonce: Date.now(),
        });
      }
      if (event.type === "order_placed" && result.order) {
        window.localStorage.setItem(ORDER_KEY, result.order.id);
      }
      if (event.type === "navigate") {
        const page = String(payload.page ?? "");
        if (page === "restaurant" && payload.restaurant_id) {
          navigate(`/restaurant/${payload.restaurant_id}`, {
            state: { highlightItemId: payload.item_id ?? null, fromVoice: true },
          });
        } else if (page === "tracking" && payload.order_id) {
          navigate(`/tracking/${payload.order_id}`);
        }
      }
    },
    [navigate],
  );

  const applyTurnResult = useCallback(
    (result: TurnResponse) => {
      clearPending();
      setLastTurn(result);
      setCart(result.cart);
      setOptions(result.options ?? []);
      setLanguageState(result.language);
      window.localStorage.setItem(LANG_KEY, result.language);
      setNeedsTextInput(result.needs_text_input);
      if (result.order) {
        setLastOrderId(result.order.id);
        window.localStorage.setItem(ORDER_KEY, result.order.id);
      }
      if (result.reply) {
        const meta =
          result.nlu_source === "model"
            ? `NLU model · ${Math.round(result.confidence * 100)}%`
            : result.nlu_source === "stub_fallback"
              ? "Rule-based fallback · model offline"
              : "Rule-based stub";
        pushMessage("assistant", result.reply, meta);
      }
      (result.events ?? []).forEach((event) => applyEvent(event, result));
      if (result.reply) {
        void speak(result.reply, result.language, result.audio_base64, result.audio_mime);
      }
    },
    [applyEvent, clearPending, pushMessage, speak],
  );

  // ------------------------------------------------------------------ boot session
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const started: SessionStartResponse = await api.startSession(languageRef.current);
        if (cancelled) return;
        setSessionId(started.session_id);
        setUser(started.user);
        setAddresses(started.addresses ?? started.user.addresses ?? []);
        setCart(started.cart);
        setLanguageState(started.language);
        pushMessage("assistant", started.greeting, "Zaika");
        setReady(true);
      } catch (error) {
        if (!cancelled) setBootError(error instanceof Error ? error.message : "Could not start session");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [pushMessage]);

  // ------------------------------------------------------------------- websocket
  useEffect(() => {
    if (!sessionId) return;
    let closedByUs = false;
    setWsState("connecting");
    let socket: WebSocket;
    try {
      socket = new WebSocket(wsUrl(sessionId, languageRef.current));
    } catch {
      setWsState("closed");
      return;
    }
    wsRef.current = socket;

    socket.onopen = () => setWsState("open");
    socket.onclose = () => {
      if (!closedByUs) setWsState("closed");
      if (wsRef.current === socket) wsRef.current = null;
    };
    socket.onerror = () => setWsState("closed");
    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "turn_result") {
          const { type: _type, ...result } = data;
          applyTurnResult(result as TurnResponse);
        } else if (data.type === "session" && data.session_id) {
          setSessionId(data.session_id);
        } else if (data.type === "error") {
          clearPending();
          pushMessage("system", `Voice channel error: ${data.message}`);
          setVoiceState("idle");
        }
      } catch {
        /* ignore malformed frames */
      }
    };

    return () => {
      closedByUs = true;
      socket.close();
      if (wsRef.current === socket) wsRef.current = null;
    };
  }, [sessionId, applyTurnResult, clearPending, pushMessage]);

  // --------------------------------------------------------------------- actions
  const sendTurn = useCallback(
    async (input: { text?: string; audioBase64?: string; audioMime?: string }) => {
      const sid = sessionRef.current;
      if (!sid) return;
      const text = input.text?.trim();
      if (!text && !input.audioBase64) return;
      stopSpeaking();
      speakToken.current += 1;
      setNeedsTextInput(false);
      setVoiceState("thinking");
      if (text) pushMessage("user", text);
      else pushMessage("user", "Voice input");

      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) {
        clearPending();
        pendingTimer.current = window.setTimeout(() => {
          pendingTimer.current = null;
          setVoiceState("idle");
          pushMessage("system", "The voice channel took too long to answer. Please try again.");
        }, 20000);
        ws.send(
          JSON.stringify({
            type: "turn",
            text: text ?? null,
            audio_base64: input.audioBase64 ?? null,
            audio_mime: input.audioMime ?? "audio/webm",
            language: languageRef.current,
          }),
        );
        return;
      }
      try {
        const result = await api.turn(sid, {
          text: text ?? undefined,
          audio_base64: input.audioBase64,
          audio_mime: input.audioMime,
          language: languageRef.current,
        });
        applyTurnResult(result);
      } catch (error) {
        setVoiceState("idle");
        pushMessage("system", error instanceof Error ? error.message : "Could not reach Zaika");
      }
    },
    [applyTurnResult, clearPending, pushMessage],
  );

  const setLanguage = useCallback(
    (next: Language) => {
      setLanguageState(next);
      languageRef.current = next;
      window.localStorage.setItem(LANG_KEY, next);
      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "language", language: next }));
      }
    },
    [],
  );

  const runCartAction = useCallback(async (action: () => Promise<Cart>) => {
    setCartBusy(true);
    try {
      const updated = await action();
      setCart(updated);
    } catch (error) {
      pushMessage("system", error instanceof Error ? error.message : "Cart update failed");
    } finally {
      setCartBusy(false);
    }
  }, [pushMessage]);

  const addToCart = useCallback(
    async (itemId: string, quantity = 1) => {
      const sid = sessionRef.current;
      if (!sid) return;
      await runCartAction(() => api.addToCart(sid, itemId, quantity));
    },
    [runCartAction],
  );

  const updateQuantity = useCallback(
    async (itemId: string, quantity: number) => {
      const sid = sessionRef.current;
      if (!sid) return;
      if (quantity <= 0) {
        await runCartAction(() => api.removeCartItem(sid, itemId));
        return;
      }
      await runCartAction(() => api.updateCartItem(sid, itemId, quantity));
    },
    [runCartAction],
  );

  const removeItem = useCallback(
    async (itemId: string) => {
      const sid = sessionRef.current;
      if (!sid) return;
      await runCartAction(() => api.removeCartItem(sid, itemId));
    },
    [runCartAction],
  );

  const clearCart = useCallback(async () => {
    const sid = sessionRef.current;
    if (!sid) return;
    await runCartAction(() => api.clearCart(sid));
  }, [runCartAction]);

  const refreshCart = useCallback(async () => {
    const sid = sessionRef.current;
    if (!sid) return;
    await runCartAction(() => api.getCart(sid));
  }, [runCartAction]);

  const placeOrder = useCallback(
    async (paymentMode: "upi" | "cod", addressId?: string) => {
      const sid = sessionRef.current;
      if (!sid) throw new Error("Session not ready");
      const order = await api.placeOrder(sid, paymentMode, addressId);
      setLastOrderId(order.id);
      window.localStorage.setItem(ORDER_KEY, order.id);
      setCart((current) =>
        current
          ? { ...current, lines: [], item_count: 0, restaurant_id: null, restaurant_name: null, bill: { ...current.bill, lines: [], subtotal: 0, packaging: 0, delivery: 0, platform: 0, gst: 0, total: 0, free_delivery: false } }
          : current,
      );
      return order;
    },
    [],
  );

  const trackOrder = useCallback((orderId: string) => api.trackOrder(orderId), []);
  const clearHighlight = useCallback(() => setHighlight(null), []);

  const value = useMemo<AppContextValue>(
    () => ({
      ready,
      bootError,
      sessionId,
      user,
      addresses,
      language,
      cart,
      bill: cart?.bill ?? null,
      options,
      lastTurn,
      messages,
      voiceState,
      wsState,
      needsTextInput,
      highlight,
      lastOrderId,
      cartBusy,
      setVoiceState,
      setNeedsTextInput,
      setLanguage,
      sendTurn,
      addToCart,
      updateQuantity,
      removeItem,
      clearCart,
      refreshCart,
      placeOrder,
      trackOrder,
      clearHighlight,
    }),
    [
      ready, bootError, sessionId, user, addresses, language, cart, options, lastTurn, messages,
      voiceState, wsState, needsTextInput, highlight, lastOrderId, cartBusy, setLanguage, sendTurn,
      addToCart, updateQuantity, removeItem, clearCart, refreshCart, placeOrder, trackOrder, clearHighlight,
    ],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used inside AppProvider");
  return context;
}
