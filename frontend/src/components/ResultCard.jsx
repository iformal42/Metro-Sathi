// The answer: what Saathi heard, a summary, numbered steps with line colours,
// a confidence chip, an optional follow-up question and a replay button.

const KIND_LABELS = {
  metro: 'Metro',
  interchange: 'Change line',
  walk: 'Walk',
  auto: 'Auto',
  bus: 'Bus',
  info: 'Note',
};

const CONFIDENCE = {
  high: { label: 'Sure', className: 'confidence--high' },
  medium: { label: 'Fairly sure', className: 'confidence--medium' },
  low: { label: 'Not sure · please check signs', className: 'confidence--low' },
};

/** Black or white text, whichever reads better on a given hex colour. */
function readableTextOn(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const luminance = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  // Compare contrast against black vs white and pick the higher one.
  return (luminance + 0.05) / 0.05 > 1.05 / (luminance + 0.05) ? '#111' : '#fff';
}

function LineBadge({ line }) {
  if (!line) return null;
  return (
    <span className="line-badge" style={{ background: line.color, color: readableTextOn(line.color) }}>
      {line.shortName}
    </span>
  );
}

function StepItem({ step, index, lines }) {
  const line = step.line_id ? lines[step.line_id] : null;
  return (
    <li className="step" style={line ? { '--line-color': line.color } : undefined}>
      <span className={`step__number ${line ? 'step__number--line' : ''}`} aria-hidden="true">
        {index + 1}
      </span>
      <div className="step__body">
        <div className="step__meta">
          <span className="step__kind">{KIND_LABELS[step.kind] ?? step.kind}</span>
          <LineBadge line={line} />
        </div>
        <p className="step__text">{step.text}</p>
      </div>
    </li>
  );
}

/**
 * @param {object} props.result  the /api/ask response
 * @param {object} props.lines   { purple: {color, shortName}, ... } from /api/stations
 */
export default function ResultCard({ result, lines, speaking, onReplay, onStop }) {
  const confidence = CONFIDENCE[result.confidence] ?? CONFIDENCE.low;
  return (
    <section className="card result" aria-live="polite" lang={result.language}>
      {result.heard && (
        <p className="result__heard">
          <span className="result__heard-label">You asked</span>
          “{result.heard}”
        </p>
      )}

      <div className="result__header">
        <h2 className="result__summary">{result.summary}</h2>
        <span className={`confidence ${confidence.className}`}>{confidence.label}</span>
      </div>

      {result.steps?.length > 0 && (
        <ol className="steps">
          {result.steps.map((step, i) => (
            <StepItem key={i} step={step} index={i} lines={lines} />
          ))}
        </ol>
      )}

      {result.follow_up_question && (
        <div className="follow-up">
          <strong>Saathi asks:</strong> {result.follow_up_question}
          <span className="follow-up__hint">Answer by voice or text above.</span>
        </div>
      )}

      <div className="result__actions">
        {speaking ? (
          <button type="button" className="btn btn--outline" onClick={onStop}>
            Stop reading
          </button>
        ) : (
          <button type="button" className="btn btn--outline" onClick={onReplay}>
            <SpeakerIcon /> Read aloud again
          </button>
        )}
      </div>
    </section>
  );
}

function SpeakerIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 9h4l5-4v14l-5-4H4z" />
      <path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12" />
    </svg>
  );
}
