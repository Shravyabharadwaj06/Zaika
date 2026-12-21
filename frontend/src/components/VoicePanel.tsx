import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { VoiceRecorder } from "../lib/recorder";
import { useApp } from "../state/AppContext";
import type { Language } from "../types";
import { CloseIcon, MicIcon, SendIcon, StopIcon } from "./Icons";

const LANGUAGES: { code: Language; label: string; aria: string }[] = [
  { code: "en", label: "EN", aria: "Speak in English" },
  { code: "hi", label: "हिं", aria: "हिंदी में बोलिए" },
  { code: "kn", label: "ಕ", aria: "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ" },
];

interface Chip {
  label: string;
  text: string;
}

export function VoicePanel() {
  const {
    messages,
    voiceState,
    setVoiceState,
    sendTurn,
    lastTurn,
    language,
    setLanguage,
    needsTextInput,
    wsState,
    ready,
    bootError,
  } = useApp();

  const routerLocation = useLocation();
  const [open, setOpen] = useState(true);
  const [text, setText] = useState("");
  const [recordingError, setRecordingError] = useState<string | null>(null);
  const recorderRef = useRef<VoiceRecorder | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const busyRef = useRef(false);

  // Keep the full voice panel on the home page; collapse it to the floating mic
  // on cart, checkout, profile, offers and tracking so it never covers the
  // primary action. The mic button reopens it on any page.
  useEffect(() => {
    if (routerLocation.pathname !== "/") setOpen(false);
  }, [routerLocation.pathname]);

  const latestAssistant = useMemo(
    () => [...messages].reverse().find((message) => message.role === "assistant"),
    [messages],
  );

  useEffect(() => {
    const node = scrollRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [messages, open, voiceState]);

  useEffect(() => {
    if (needsTextInput) inputRef.current?.focus();
  }, [needsTextInput]);

  useEffect(
    () => () => {
      // release the microphone if the panel unmounts mid-recording
      void recorderRef.current?.stop();
    },
    [],
  );

  const chips = useMemo<Chip[]>(() => {
    const ask = lastTurn?.ask;
    if (!ask) return [];
    if (ask === "payment") {
      return [
        { label: "UPI", text: "upi" },
        { label: "Cash on delivery", text: "cash on delivery" },
      ];
    }
    if (ask === "confirm_address") {
      return [
        { label: "Yes, correct", text: "yes" },
        { label: "Change address", text: "address" },
      ];
    }
    if (ask === "confirm_order") {
      return [
        { label: "Yes, place order", text: "yes" },
        { label: "No", text: "no" },
      ];
    }
    if (ask === "quantity") {
      return [
        { label: "1", text: "1" },
        { label: "2", text: "2" },
        { label: "3", text: "3" },
      ];
    }
    if (ask === "select_option" && lastTurn?.options?.length) {
      const ordinals = ["first", "second", "third"];
      return lastTurn.options.slice(0, 3).map((option, index) => ({
        label: `${index + 1}. ${option.item.name}`,
        text: ordinals[index],
      }));
    }
    return [];
  }, [lastTurn]);

  const submitText = async (value?: string) => {
    const outgoing = (value ?? text).trim();
    if (!outgoing || busyRef.current) return;
    setText("");
    busyRef.current = true;
    try {
      await sendTurn({ text: outgoing });
    } finally {
      busyRef.current = false;
    }
  };

  const toggleMic = async () => {
    setRecordingError(null);
    if (voiceState === "listening") {
      const recorder = recorderRef.current;
      recorderRef.current = null;
      try {
        const audio = await recorder?.stop();
        if (audio?.base64) {
          await sendTurn({ audioBase64: audio.base64, audioMime: audio.mime });
        } else {
          setVoiceState("idle");
          setRecordingError("No audio was captured. Please try again or type below.");
        }
      } catch {
        setVoiceState("idle");
        setRecordingError("Could not process the recording. Please type instead.");
      }
      return;
    }
    if (voiceState === "thinking" || voiceState === "speaking") return;
    if (!navigator.mediaDevices?.getUserMedia) {
      setRecordingError("Microphone is not available here. Type your request below.");
      return;
    }
    setVoiceState("listening");
    const recorder = new VoiceRecorder();
    recorderRef.current = recorder;
    try {
      await recorder.start();
    } catch (error) {
      recorderRef.current = null;
      setVoiceState("idle");
      setRecordingError(
        error instanceof Error && error.name === "NotAllowedError"
          ? "Microphone permission was blocked. Allow it or type below."
          : "Could not start the microphone. Type your request below.",
      );
    }
  };

  const statusLabel =
    voiceState === "listening"
      ? "Listening… tap to stop"
      : voiceState === "thinking"
        ? "Thinking…"
        : voiceState === "speaking"
          ? "Speaking…"
          : "Tap to speak";

  if (!open) {
    return (
      <div className="fixed bottom-5 right-4 z-50 flex items-end gap-2 sm:right-6">
        {latestAssistant && (
          <div className="hidden max-w-[220px] truncate rounded-2xl rounded-br-sm border border-orange-100 bg-white px-3 py-2 text-sm text-slate-700 shadow-card sm:block">
            {latestAssistant.text}
          </div>
        )}
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open voice assistant"
          className="relative flex h-16 w-16 items-center justify-center rounded-full bg-swiggy text-white shadow-panel transition hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
        >
          {voiceState === "speaking" ? <StopIcon width={26} height={26} /> : <MicIcon width={28} height={28} />}
          {voiceState === "speaking" && (
            <span className="absolute inset-0 rounded-full bg-swiggy/50 animate-pulse-ring" aria-hidden />
          )}
        </button>
      </div>
    );
  }

  const wsDot =
    wsState === "open" ? "bg-emerald-500" : wsState === "connecting" ? "bg-amber-400" : "bg-rose-500";
  const wsText =
    wsState === "open" ? "Live voice channel" : wsState === "connecting" ? "Connecting…" : "REST fallback";

  return (
    <div className="fixed inset-x-2 bottom-2 z-50 mx-auto flex max-w-[420px] flex-col sm:inset-x-auto sm:right-5 sm:bottom-5 sm:mx-0 sm:w-[400px]">
      <section
        aria-label="Voice assistant"
        className="flex max-h-[78vh] flex-col overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-panel"
      >
        {/* header */}
        <header className="flex items-center gap-2 bg-gradient-to-r from-swiggy to-orange-500 px-3 py-2.5 text-white">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-white/20" aria-hidden>
            <MicIcon width={18} height={18} />
          </span>
          <div className="min-w-0 flex-1 leading-tight">
            <p className="text-sm font-bold">Zaika Voice</p>
            <p className="flex items-center gap-1.5 text-[11px] text-white/90">
              <span className={`inline-block h-2 w-2 rounded-full ${wsDot}`} aria-hidden />
              {wsText}
            </p>
          </div>
          <div className="flex items-center rounded-full bg-white/20 p-0.5" role="group" aria-label="Assistant language">
            {LANGUAGES.map((item) => (
              <button
                key={item.code}
                type="button"
                onClick={() => setLanguage(item.code)}
                aria-label={item.aria}
                aria-pressed={language === item.code}
                className={`min-h-[36px] min-w-[40px] rounded-full px-2.5 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-white ${
                  language === item.code ? "bg-white text-swiggy-dark shadow" : "text-white hover:bg-white/15"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => setOpen(false)}
            aria-label="Collapse voice assistant"
            className="flex h-9 w-9 items-center justify-center rounded-full text-white/90 hover:bg-white/15 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white"
          >
            <CloseIcon width={18} height={18} />
          </button>
        </header>

        {/* transcript */}
        <div
          ref={scrollRef}
          className="min-h-[96px] flex-1 space-y-2 overflow-y-auto bg-orange-50/40 px-3 py-3"
          aria-live="polite"
          aria-relevant="additions text"
        >
          {bootError && (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
              {bootError} Start the backend, then type your order below.
            </div>
          )}
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[88%] rounded-2xl px-3 py-2 text-[15px] leading-snug shadow-sm ${
                  message.role === "user"
                    ? "rounded-br-sm bg-swiggy text-white"
                    : message.role === "system"
                      ? "rounded-bl-sm border border-rose-200 bg-rose-50 text-rose-700"
                      : "rounded-bl-sm border border-orange-100 bg-white text-slate-800"
                }`}
              >
                <p>{message.text}</p>
                {message.role === "assistant" && message.meta && (
                  <p className="mt-1 text-[10px] font-medium uppercase tracking-wide text-slate-400">
                    {message.meta}
                  </p>
                )}
              </div>
            </div>
          ))}
          {voiceState === "listening" && (
            <div className="flex items-center gap-2 text-sm font-medium text-swiggy-dark">
              <span className="flex gap-0.5" aria-hidden>
                <span className="h-3 w-1 animate-bounce rounded-full bg-swiggy [animation-delay:-0.2s]" />
                <span className="h-4 w-1 animate-bounce rounded-full bg-swiggy [animation-delay:-0.1s]" />
                <span className="h-3 w-1 animate-bounce rounded-full bg-swiggy" />
              </span>
              Listening… speak now
            </div>
          )}
          {voiceState === "thinking" && <p className="text-sm text-slate-500">Zaika is thinking…</p>}
          {voiceState === "speaking" && <p className="text-sm text-slate-500">Zaika is speaking…</p>}
        </div>

        {/* quick replies */}
        {chips.length > 0 && voiceState === "idle" && (
          <div className="flex flex-wrap gap-2 border-t border-orange-100 bg-white px-3 py-2">
            {chips.map((chip) => (
              <button
                key={chip.text}
                type="button"
                onClick={() => void submitText(chip.text)}
                className="min-h-[40px] rounded-full border border-swiggy/40 bg-swiggy-light px-3.5 text-sm font-semibold text-swiggy-dark transition hover:bg-swiggy hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
              >
                {chip.label}
              </button>
            ))}
          </div>
        )}

        {(needsTextInput || recordingError) && (
          <p className="border-t border-amber-100 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800">
            {recordingError ?? "I didn't catch that. Please repeat, or type your request below."}
          </p>
        )}

        {/* controls */}
        <div className="space-y-2 border-t border-orange-100 bg-white px-3 py-3">
          <form
            className="flex items-center gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              void submitText();
            }}
          >
            <label htmlFor="voice-text" className="sr-only">
              Type your order
            </label>
            <input
              id="voice-text"
              ref={inputRef}
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder="Or type here — e.g. idli under 100"
              autoComplete="off"
              enterKeyHint="send"
              disabled={!ready}
              className="min-h-[48px] flex-1 rounded-2xl border border-slate-200 bg-slate-50 px-3.5 text-[15px] text-slate-800 outline-none placeholder:text-slate-400 focus:border-swiggy focus:bg-white focus:ring-2 focus:ring-swiggy/30"
            />
            <button
              type="submit"
              disabled={!text.trim() || !ready}
              aria-label="Send typed message"
              className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-swiggy text-white transition hover:bg-swiggy-dark disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            >
              <SendIcon />
            </button>
          </form>

          <div className="flex items-center justify-center gap-3">
            <button
              type="button"
              onClick={() => void toggleMic()}
              disabled={!ready || voiceState === "thinking" || voiceState === "speaking"}
              aria-label={voiceState === "listening" ? "Stop recording" : "Start voice input"}
              aria-pressed={voiceState === "listening"}
              className={`relative flex h-16 w-16 items-center justify-center rounded-full text-white shadow-lg transition disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy ${
                voiceState === "listening" ? "bg-rose-600 hover:bg-rose-700" : "bg-swiggy hover:bg-swiggy-dark"
              }`}
            >
              {voiceState === "listening" ? <StopIcon width={26} height={26} /> : <MicIcon width={28} height={28} />}
              {voiceState === "listening" && (
                <span className="absolute inset-0 rounded-full bg-rose-500/60 animate-pulse-ring" aria-hidden />
              )}
            </button>
            <span className="text-sm font-medium text-slate-600" aria-live="polite">
              {statusLabel}
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}
