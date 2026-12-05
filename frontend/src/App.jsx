import { useEffect, useMemo, useRef, useState } from 'react';
import { askSaathi, getHealth, getStations } from './api.js';
import { useSpeech } from './hooks/useSpeech.js';
import Header from './components/Header.jsx';
import LanguageChips from './components/LanguageChips.jsx';
import PhotoCapture from './components/PhotoCapture.jsx';
import MicButton from './components/MicButton.jsx';
import TextAsk from './components/TextAsk.jsx';
import ResultCard from './components/ResultCard.jsx';
import SavedPlaces, { loadSavedPlaces, persistSavedPlaces } from './components/SavedPlaces.jsx';

/** { purple: { color, shortName }, ... } from /api/stations, for badges. */
function linesById(stations) {
  const map = {};
  for (const line of stations?.lines ?? []) {
    map[line.id] = { color: line.color, shortName: line.name.split(' (')[0] };
  }
  return map;
}

/**
 * Top-level screen. Owns all shared state; components below are mostly
 * presentational and report back through callbacks.
 */
export default function App() {
  const [health, setHealth] = useState(null);
  const [stations, setStations] = useState(null);
  const [lang, setLang] = useState('auto');
  const [photo, setPhoto] = useState(null); // { base64, mime, previewUrl }
  const [savedPlaces, setSavedPlaces] = useState(loadSavedPlaces);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const speech = useSpeech();
  const resultRef = useRef(null);
  const lines = useMemo(() => linesById(stations), [stations]);

  // Health + station data load once. Failures are not fatal: the app can
  // still ask questions; badges just fall back to plain text.
  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth(null));
    getStations().then(setStations).catch(() => setStations(null));
  }, []);

  function updateSavedPlaces(next) {
    setSavedPlaces(next);
    persistSavedPlaces(next);
  }

  /** Send whatever the rider gave us (photo is attached automatically). */
  async function ask({ audio, text }) {
    speech.stop();
    setLoading(true);
    setError(null);
    try {
      const answer = await askSaathi({ image: photo, audio, text, langHint: lang, savedPlaces });
      setResult(answer);
      speech.speak(answer.speak_text, answer.language);
      // On small screens the answer is below the fold; bring it into view.
      requestAnimationFrame(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const demo = Boolean(health?.mock_mode || result?.mock);

  return (
    <div className="app">
      <Header demo={demo} />

      <main className="main">
        <section className="card ask" aria-label="Ask a question">
          <p className="ask__intro">
            Where do you want to go? <span lang="mr">कुठे जायचं आहे?</span>
          </p>
          <LanguageChips value={lang} onChange={setLang} />
          <PhotoCapture photo={photo} onChange={setPhoto} disabled={loading} />
          <MicButton onRecorded={(audio) => ask({ audio })} disabled={loading} />
          <div className="divider"><span>or type</span></div>
          <TextAsk onAsk={(text) => ask({ text })} disabled={loading} hasPhoto={Boolean(photo)} />
        </section>

        {error && (
          <div className="banner banner--error" role="alert">
            <span>{error}</span>
            <button type="button" className="banner__close" onClick={() => setError(null)} aria-label="Dismiss">
              ×
            </button>
          </div>
        )}

        <div ref={resultRef} className="result-anchor">
          {loading ? (
            <Thinking />
          ) : (
            result && (
              <ResultCard
                result={result}
                lines={lines}
                speaking={speech.speaking}
                onReplay={() => speech.speak(result.speak_text, result.language)}
                onStop={speech.stop}
              />
            )
          )}
        </div>

        <SavedPlaces
          places={savedPlaces}
          onChange={updateSavedPlaces}
          onGo={(place) => ask({ text: `Take me to my ${place.label} (${place.place}).` })}
          disabled={loading}
        />
      </main>

      <footer className="footer">
        Station data is reference data and may be out of date. Always check signs at the station.
      </footer>
    </div>
  );
}

/** Loading state: a little train moving along a line, so waiting feels intentional. */
function Thinking() {
  return (
    <div className="card thinking" role="status" aria-live="polite">
      <div className="thinking__track" aria-hidden="true">
        <span className="thinking__train" />
      </div>
      <p className="thinking__text">
        Saathi is thinking… <span lang="mr">साथी विचार करतोय…</span>
      </p>
    </div>
  );
}
