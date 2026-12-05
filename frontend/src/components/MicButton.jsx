import { useRef } from 'react';
import { useRecorder } from '../hooks/useRecorder.js';

// Pressing longer than this counts as "hold to talk"; a shorter tap switches
// to "tap to start, tap again to send", which is easier for some riders.
const HOLD_THRESHOLD_MS = 400;

/**
 * Big microphone button. Supports both:
 *   - hold-to-talk: press, speak, release -> sends
 *   - tap toggle:   tap to start, tap again -> sends
 * Calls onRecorded({ base64, mime }) when a recording is ready.
 */
export default function MicButton({ onRecorded, disabled }) {
  const recorder = useRecorder({ onAutoStop: onRecorded });
  const pressStartRef = useRef(0);
  const startedThisPressRef = useRef(false);

  async function finish() {
    const audio = await recorder.stop();
    if (audio) onRecorded(audio);
  }

  function handlePointerDown(event) {
    if (disabled || event.button > 0) return;
    event.preventDefault();
    // Keep receiving pointer events even if the finger slides off the button.
    event.currentTarget.setPointerCapture?.(event.pointerId);
    if (recorder.isRecording) {
      startedThisPressRef.current = false; // this tap will stop (toggle mode)
      return;
    }
    pressStartRef.current = Date.now();
    startedThisPressRef.current = true;
    recorder.start();
  }

  function handlePointerUp() {
    if (disabled) return;
    if (!startedThisPressRef.current) {
      finish(); // second tap in toggle mode
      return;
    }
    startedThisPressRef.current = false;
    const heldMs = Date.now() - pressStartRef.current;
    if (heldMs >= HOLD_THRESHOLD_MS) finish(); // released after holding
    // else: short tap -> keep recording until the next tap
  }

  // Keyboard users: Enter/Space fire a click with detail === 0. Toggle on it.
  function handleClick(event) {
    if (event.detail !== 0 || disabled) return;
    if (recorder.isRecording) finish();
    else recorder.start();
  }

  const recording = recorder.isRecording;
  const label = recording ? 'Listening… release or tap to send' : 'Hold to talk · बोला';

  return (
    <div className="mic">
      <button
        type="button"
        className={`mic__button ${recording ? 'mic__button--recording' : ''}`}
        onPointerDown={handlePointerDown}
        onPointerUp={handlePointerUp}
        onPointerCancel={() => recording && finish()}
        onContextMenu={(e) => e.preventDefault()}
        onClick={handleClick}
        disabled={disabled || !recorder.supported}
        aria-pressed={recording}
        aria-label={recording ? 'Stop recording and send' : 'Record your question'}
      >
        <MicIcon />
      </button>
      <p className="mic__label" aria-live="polite">
        {recording ? (
          <>
            <span className="mic__dot" aria-hidden="true" />
            {formatSeconds(recorder.seconds)} / {formatSeconds(recorder.maxSeconds)}
          </>
        ) : (
          label
        )}
      </p>
      {recording && <p className="mic__hint">{label}</p>}
      {!recorder.supported && <p className="field-error">Voice is not supported here. Please type below.</p>}
      {recorder.error && <p className="field-error">{recorder.error}</p>}
    </div>
  );
}

function formatSeconds(total) {
  const m = Math.floor(total / 60);
  const s = String(total % 60).padStart(2, '0');
  return `${m}:${s}`;
}

function MicIcon() {
  return (
    <svg viewBox="0 0 24 24" className="mic__icon" aria-hidden="true">
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7" />
    </svg>
  );
}
