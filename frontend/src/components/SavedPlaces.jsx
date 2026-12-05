import { useState } from 'react';

// Saved places live only on this phone (localStorage). They are sent with
// each question so "take me home" works without an account.
const STORAGE_KEY = 'metroSaathi.savedPlaces';
const PRESET_LABELS = ['Home', 'Office', 'College'];

/** Read saved places. localStorage can throw (private mode, disabled storage). */
export function loadSavedPlaces() {
  try {
    const parsed = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]');
    return Array.isArray(parsed) ? parsed.filter((p) => p?.label && p?.place) : [];
  } catch {
    return [];
  }
}

/** Write saved places; failing to save should never break the app. */
export function persistSavedPlaces(places) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(places));
  } catch {
    // Storage full or blocked: the places still work for this session.
  }
}

/**
 * List + add/remove form for saved places.
 * `onGo(place)` asks Saathi for directions to that place.
 */
export default function SavedPlaces({ places, onChange, onGo, disabled }) {
  const [label, setLabel] = useState('Home');
  const [place, setPlace] = useState('');

  function add(event) {
    event.preventDefault();
    const cleanLabel = label.trim();
    const cleanPlace = place.trim();
    if (!cleanLabel || !cleanPlace) return;
    // Same label replaces the old entry (one "Home" only).
    const others = places.filter((p) => p.label.toLowerCase() !== cleanLabel.toLowerCase());
    onChange([...others, { label: cleanLabel, place: cleanPlace }]);
    setPlace('');
  }

  function remove(target) {
    onChange(places.filter((p) => p !== target));
  }

  return (
    <section className="card saved">
      <h2 className="section-title">
        Saved places <span className="section-title__local">· आवडती ठिकाणे</span>
      </h2>

      {places.length === 0 ? (
        <p className="muted">Save Home or Office, then just say “take me home”.</p>
      ) : (
        <ul className="saved__list">
          {places.map((p) => (
            <li key={p.label} className="saved__item">
              <div className="saved__text">
                <strong>{p.label}</strong>
                <span>{p.place}</span>
              </div>
              <button type="button" className="btn btn--primary btn--small" onClick={() => onGo(p)} disabled={disabled}>
                Go
              </button>
              <button
                type="button"
                className="btn btn--ghost btn--small"
                onClick={() => remove(p)}
                aria-label={`Remove ${p.label}`}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}

      <form className="saved__form" onSubmit={add}>
        <div className="saved__presets" role="group" aria-label="Label">
          {PRESET_LABELS.map((preset) => (
            <button
              key={preset}
              type="button"
              className={`chip ${label === preset ? 'chip--active' : ''}`}
              aria-pressed={label === preset}
              onClick={() => setLabel(preset)}
            >
              {preset}
            </button>
          ))}
        </div>
        <div className="saved__inputs">
          <label className="visually-hidden" htmlFor="saved-label">Label</label>
          <input
            id="saved-label"
            className="input input--label"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            maxLength={40}
            placeholder="Label"
          />
          <label className="visually-hidden" htmlFor="saved-place">Area or landmark</label>
          <input
            id="saved-place"
            className="input"
            value={place}
            onChange={(e) => setPlace(e.target.value)}
            maxLength={200}
            placeholder="Area, e.g. Kothrud"
          />
          <button type="submit" className="btn btn--outline" disabled={!label.trim() || !place.trim()}>
            Save
          </button>
        </div>
      </form>
    </section>
  );
}
