import { useState } from "react";

/**
 * Typed-question input and submit button so riders on noisy platforms or
 * without mic access can still ask questions quickly.
 */
export default function TextAsk({ onAsk, disabled }) {
  const [text, setText] = useState("");

  function handleSubmit(event) {
    event.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || disabled) {
      return;
    }
    onAsk(trimmed);
  }

  return (
    <form className="text-ask" onSubmit={handleSubmit}>
      <label className="sr-only" htmlFor="question-input">
        Ask a metro question
      </label>
      <input
        id="question-input"
        className="text-input"
        type="text"
        value={text}
        onChange={(event) => setText(event.target.value)}
        placeholder="Ask in Marathi, Hindi or English…"
        disabled={disabled}
      />
      <button
        type="submit"
        className="ask-button"
        disabled={disabled || !text.trim()}
      >
        Ask
      </button>
    </form>
  );
}
