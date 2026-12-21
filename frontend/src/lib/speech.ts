import type { Language } from "../types";

const SPEECH_LANG: Record<string, string> = {
  en: "en-IN",
  hi: "hi-IN",
  kn: "kn-IN",
  ta: "ta-IN",
  te: "te-IN",
  mixed: "hi-IN",
};

let currentAudio: HTMLAudioElement | null = null;

export function stopSpeaking(): void {
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

/** Play base64 audio returned by backend TTS (Sarvam / Bhashini). */
function playBase64(base64: string, mime: string): Promise<void> {
  return new Promise((resolve) => {
    const audio = new Audio(`data:${mime};base64,${base64}`);
    currentAudio = audio;
    const done = () => {
      if (currentAudio === audio) currentAudio = null;
      resolve();
    };
    audio.onended = done;
    audio.onerror = done;
    audio.play().catch(done);
  });
}

/** Browser fallback voice when no backend TTS provider is configured. */
function speakInBrowser(text: string, language: Language): Promise<void> {
  return new Promise((resolve) => {
    if (!("speechSynthesis" in window) || !text.trim()) {
      resolve();
      return;
    }
    const synth = window.speechSynthesis;
    synth.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const langCode = SPEECH_LANG[language] ?? "en-IN";
    utterance.lang = langCode;
    const voices = synth.getVoices();
    const voice =
      voices.find((v) => v.lang === langCode) ??
      voices.find((v) => v.lang?.startsWith(langCode.split("-")[0])) ??
      voices.find((v) => v.lang?.startsWith("en"));
    if (voice) utterance.voice = voice;
    utterance.rate = 1;
    utterance.pitch = 1;
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      resolve();
    };
    utterance.onend = finish;
    utterance.onerror = finish;
    // safety net in case onend never fires (some mobile browsers)
    window.setTimeout(finish, Math.min(15000, 2500 + text.length * 90));
    synth.speak(utterance);
  });
}

export async function speakReply(
  text: string,
  language: Language,
  audioBase64?: string | null,
  audioMime?: string | null,
): Promise<void> {
  stopSpeaking();
  if (!text.trim()) return;
  if (audioBase64 && audioMime) {
    await playBase64(audioBase64, audioMime);
  } else {
    await speakInBrowser(text, language);
  }
}

if (typeof window !== "undefined" && "speechSynthesis" in window) {
  // warm up the voice list (Chrome loads voices asynchronously)
  window.speechSynthesis.getVoices();
  window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
}
