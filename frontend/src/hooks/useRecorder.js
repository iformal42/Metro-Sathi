import { useCallback, useEffect, useRef, useState } from 'react';

// Browsers support different audio formats: Chrome/Android record WebM,
// Safari/iOS records MP4, Firefox prefers Ogg. We pick the first one the
// browser supports and tell the backend which one it is.
const MIME_CANDIDATES = [
  'audio/webm;codecs=opus',
  'audio/webm',
  'audio/ogg;codecs=opus',
  'audio/mp4',
];

const MAX_SECONDS = 30; // a question, not a podcast; keeps uploads small

function pickMimeType() {
  if (typeof MediaRecorder === 'undefined') return null;
  return MIME_CANDIDATES.find((type) => MediaRecorder.isTypeSupported(type)) ?? '';
}

/** Read a Blob as base64 (without the "data:...;base64," prefix). */
function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => resolve(String(reader.result).split(',')[1] ?? '');
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

/**
 * Microphone recording with MediaRecorder.
 *
 * Usage:
 *   const rec = useRecorder();
 *   await rec.start();
 *   const audio = await rec.stop(); // { base64, mime } or null if too short
 *
 * `onAutoStop` is called with the recording if MAX_SECONDS is reached.
 */
export function useRecorder({ onAutoStop } = {}) {
  const [isRecording, setIsRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState(null);

  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const stopResolverRef = useRef(null);
  const onAutoStopRef = useRef(onAutoStop);
  onAutoStopRef.current = onAutoStop;

  const supported =
    typeof navigator !== 'undefined' && !!navigator.mediaDevices?.getUserMedia && pickMimeType() !== null;

  const cleanup = useCallback(() => {
    clearInterval(timerRef.current);
    recorderRef.current?.stream.getTracks().forEach((track) => track.stop());
    recorderRef.current = null;
    setIsRecording(false);
  }, []);

  const stop = useCallback(() => {
    const recorder = recorderRef.current;
    if (!recorder || recorder.state === 'inactive') return Promise.resolve(null);
    return new Promise((resolve) => {
      stopResolverRef.current = resolve;
      recorder.stop(); // triggers onstop below
    });
  }, []);

  const start = useCallback(async () => {
    setError(null);
    if (!supported) {
      setError('Voice recording is not available in this browser. Please type instead.');
      return false;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = pickMimeType();
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      chunksRef.current = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = async () => {
        const mime = recorder.mimeType || mimeType || 'audio/webm';
        const blob = new Blob(chunksRef.current, { type: mime });
        cleanup();
        // Under ~0.3 s is almost always an accidental tap.
        const result = blob.size > 2000 ? { base64: await blobToBase64(blob), mime } : null;
        if (stopResolverRef.current) {
          stopResolverRef.current(result);
          stopResolverRef.current = null;
        } else if (result) {
          onAutoStopRef.current?.(result); // stopped by the time limit
        }
      };

      recorderRef.current = recorder;
      recorder.start();
      setSeconds(0);
      setIsRecording(true);
      const startedAt = Date.now();
      timerRef.current = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startedAt) / 1000);
        setSeconds(elapsed);
        if (elapsed >= MAX_SECONDS && recorder.state === 'recording') recorder.stop();
      }, 250);
      return true;
    } catch (err) {
      cleanup();
      setError(
        err.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Allow it in browser settings, or type instead.'
          : 'Could not start the microphone. Please type your question instead.',
      );
      return false;
    }
  }, [supported, cleanup]);

  // Release the microphone if the component unmounts mid-recording.
  useEffect(() => cleanup, [cleanup]);

  return { supported, isRecording, seconds, maxSeconds: MAX_SECONDS, error, start, stop };
}
