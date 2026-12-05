import { useCallback, useEffect, useState } from 'react';

// Preferred voices per answer language, best first. Many phones have no
// Marathi voice, but a Hindi voice reads Devanagari Marathi reasonably well,
// so it is the fallback for "mr".
const VOICE_PREFERENCES = {
  mr: ['mr-IN', 'hi-IN'],
  hi: ['hi-IN'],
  en: ['en-IN', 'en-GB', 'en-US', 'en'],
};

const synth = typeof window !== 'undefined' ? window.speechSynthesis : undefined;

/** Find the best installed voice for a language code like "mr". */
function chooseVoice(voices, language) {
  const wanted = VOICE_PREFERENCES[language] ?? VOICE_PREFERENCES.en;
  for (const tag of wanted) {
    const match = voices.find((v) => v.lang.replace('_', '-').toLowerCase().startsWith(tag.toLowerCase()));
    if (match) return match;
  }
  return null;
}

/**
 * Text-to-speech with the browser's built-in speechSynthesis (free, offline).
 * `speak(text, language)` reads text aloud; if no fitting voice exists the
 * browser default voice is used, and if TTS is missing nothing happens.
 */
export function useSpeech() {
  const [voices, setVoices] = useState(() => synth?.getVoices() ?? []);
  const [speaking, setSpeaking] = useState(false);

  // Voices load asynchronously in Chrome; listen for the list to arrive.
  useEffect(() => {
    if (!synth) return undefined;
    const update = () => setVoices(synth.getVoices());
    synth.addEventListener?.('voiceschanged', update);
    return () => synth.removeEventListener?.('voiceschanged', update);
  }, []);

  const stop = useCallback(() => {
    synth?.cancel();
    setSpeaking(false);
  }, []);

  const speak = useCallback(
    (text, language = 'en') => {
      if (!synth || !text) return;
      synth.cancel(); // never talk over ourselves
      const utterance = new SpeechSynthesisUtterance(text);
      const voice = chooseVoice(voices, language);
      if (voice) utterance.voice = voice;
      utterance.lang = voice?.lang ?? `${language}-IN`;
      utterance.rate = 0.95; // slightly slower helps in a noisy station
      utterance.onend = () => setSpeaking(false);
      utterance.onerror = () => setSpeaking(false);
      setSpeaking(true);
      synth.speak(utterance);
    },
    [voices],
  );

  // Stop talking if the component goes away.
  useEffect(() => () => synth?.cancel(), []);

  return { supported: !!synth, speaking, speak, stop };
}
