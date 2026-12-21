/** Microphone capture using MediaRecorder, returning base64 audio for the backend ASR. */

export interface RecordedAudio {
  base64: string;
  mime: string;
}

export class VoiceRecorder {
  private recorder: MediaRecorder | null = null;
  private stream: MediaStream | null = null;
  private chunks: Blob[] = [];
  private stopTimer: number | null = null;
  private stopResolve: ((audio: RecordedAudio | null) => void) | null = null;

  get isRecording(): boolean {
    return this.recorder !== null && this.recorder.state === "recording";
  }

  async start(): Promise<void> {
    if (!navigator.mediaDevices?.getUserMedia) {
      throw new Error("This browser does not support microphone capture. Type your request instead.");
    }
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const preferred = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"];
    const mimeType = preferred.find((type) => MediaRecorder.isTypeSupported(type)) ?? "";
    this.recorder = mimeType ? new MediaRecorder(this.stream, { mimeType }) : new MediaRecorder(this.stream);
    this.chunks = [];
    this.recorder.ondataavailable = (event) => {
      if (event.data.size > 0) this.chunks.push(event.data);
    };
    this.recorder.onstop = () => {
      const type = this.recorder?.mimeType || mimeType || "audio/webm";
      const blob = new Blob(this.chunks, { type });
      this.cleanup();
      this.stopResolve?.({ base64: blobToBase64(blob), mime: type.split(";")[0] });
      this.stopResolve = null;
    };
    this.recorder.start();
    // hard stop after 12 seconds so a forgotten mic never records forever
    this.stopTimer = window.setTimeout(() => {
      if (this.isRecording) void this.stop();
    }, 12000);
  }

  /** Stop recording and resolve with the captured audio (null when nothing was captured). */
  async stop(): Promise<RecordedAudio | null> {
    if (this.stopTimer) {
      window.clearTimeout(this.stopTimer);
      this.stopTimer = null;
    }
    if (!this.recorder || this.recorder.state === "inactive") {
      this.cleanup();
      return null;
    }
    return new Promise<RecordedAudio | null>((resolve) => {
      this.stopResolve = resolve;
      this.recorder?.stop();
    });
  }

  private cleanup(): void {
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = null;
    this.recorder = null;
  }
}

function blobToBase64(blob: Blob): string {
  return new Promise<string>((resolve) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      const result = String(reader.result ?? "");
      resolve(result.includes(",") ? result.split(",")[1] : result);
    };
    reader.readAsDataURL(blob);
  }) as unknown as string;
}
