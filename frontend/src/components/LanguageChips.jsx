// "auto" lets Gemini detect the language from what the rider said.
const LANGUAGES = [
  { code: 'auto', label: 'Auto' },
  { code: 'mr', label: 'मराठी' },
  { code: 'hi', label: 'हिंदी' },
  { code: 'en', label: 'English' },
];

/** Choose the answer language (radio group styled as chips). */
export default function LanguageChips({ value, onChange }) {
  return (
    <div className="lang" role="radiogroup" aria-label="Answer language">
      <span className="lang__label">Answer in</span>
      {LANGUAGES.map(({ code, label }) => (
        <button
          key={code}
          type="button"
          role="radio"
          aria-checked={value === code}
          className={`chip ${value === code ? 'chip--active' : ''}`}
          onClick={() => onChange(code)}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
