import { useRef, useState } from 'react';
import { compressImage } from '../utils/image.js';

/**
 * Optional photo of a station sign, route map or ticket.
 * On phones, capture="environment" opens the back camera directly.
 * The photo is compressed here so App only ever holds a small JPEG.
 */
export default function PhotoCapture({ photo, onChange, disabled }) {
  const inputRef = useRef(null);
  const [error, setError] = useState(null);

  async function handleFile(event) {
    const file = event.target.files?.[0];
    event.target.value = ''; // allow picking the same file again
    if (!file) return;
    setError(null);
    try {
      onChange(await compressImage(file));
    } catch {
      setError('Could not use that photo. Please try another one.');
    }
  }

  return (
    <div className="photo">
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        capture="environment"
        className="visually-hidden"
        onChange={handleFile}
        tabIndex={-1}
        aria-hidden="true"
      />

      {photo ? (
        <div className="photo__preview">
          <img src={photo.previewUrl} alt="Your photo" className="photo__thumb" />
          <div className="photo__meta">
            <strong>Photo added</strong>
            <span>Saathi will read station names from it.</span>
          </div>
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={() => onChange(null)}
            disabled={disabled}
            aria-label="Remove photo"
          >
            Remove
          </button>
        </div>
      ) : (
        <button
          type="button"
          className="btn btn--outline btn--block photo__button"
          onClick={() => inputRef.current?.click()}
          disabled={disabled}
        >
          <CameraIcon />
          <span className="photo__button-text">
            Add a photo
            <small>Station sign, route map or ticket · optional</small>
          </span>
        </button>
      )}

      {error && <p className="field-error">{error}</p>}
    </div>
  );
}

function CameraIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 7h3l2-2.5h6L17 7h3a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z" />
      <circle cx="12" cy="13" r="4" />
    </svg>
  );
}
