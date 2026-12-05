/**
 * Language selector chips allowing riders to keep Auto detection or force
 * Marathi, Hindi, or English replies.
 */
const LANGUAGES = [
  { id: "auto", label: "Auto" },
  { id: "mr", label: "मराठी" },
  { id: "hi", label: "हिन्दी" },
  { id: "en", label: "English" },
];

export default function LanguageChips({ language, onChange }) {
  return (
    <div className="language-chips" role="group" aria-label="Reply language">
      {LANGUAGES.map((item) => {
        const active = language === item.id;
        return (
          <button
            key={item.id}
            type="button"
            className={`chip ${active ? "chip--active" : ""}`}
            aria-pressed={active}
            onClick={() => onChange(item.id)}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
