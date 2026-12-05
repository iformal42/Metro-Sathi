import { useState } from "react";
import { askSaathi } from "./api.js";
import Header from "./components/Header.jsx";
import LanguageChips from "./components/LanguageChips.jsx";
import TextAsk from "./components/TextAsk.jsx";

/**
 * Single-screen mobile-first Metro Saathi UI.
 * P2 wires the typed-question path end-to-end against /api/ask, with clear
 * placeholders for photo capture (P5), voice mic (P5), and result card (P6).
 */
export default function App() {
  const [language, setLanguage] = useState("auto");
  const [photo] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleTextAsk(text) {
    setLoading(true);
    setError("");
    try {
      const payload = {
        text,
        lang_hint: language,
      };
      if (photo) {
        payload.image_base64 = photo.base64;
        payload.image_mime = photo.mime;
      }
      const response = await askSaathi(payload);
      setResult(response);
    } catch (err) {
      setError(err.message || "Could not get an answer right now.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <Header />

      <main className="app-main">
        <LanguageChips language={language} onChange={setLanguage} />

        {/* PhotoCapture placeholder (implemented in P5) */}
        <section className="card placeholder-card" aria-label="Photo capture">
          <div className="placeholder-title">📷 Photo capture</div>
          <p className="placeholder-hint">
            Snap a station sign, route map, or ticket (coming in P5).
          </p>
        </section>

        {/* MicButton placeholder (implemented in P5) */}
        <section className="card placeholder-card" aria-label="Voice input">
          <div className="placeholder-title">🎙️ Hold to talk</div>
          <p className="placeholder-hint">
            Voice question in Marathi, Hindi, or English (coming in P5).
          </p>
        </section>

        <TextAsk onAsk={handleTextAsk} disabled={loading} />

        {loading && (
          <div className="status-banner" role="status" aria-live="polite">
            Saathi is thinking…
          </div>
        )}

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        {/* ResultCard placeholder (implemented in P6) */}
        {result && (
          <section className="card result-placeholder" aria-label="Route answer">
            <h2 className="result-placeholder-title">Answer (JSON preview)</h2>
            <pre className="json-preview">{JSON.stringify(result, null, 2)}</pre>
          </section>
        )}
      </main>
    </div>
  );
}
