import { useState } from 'react';

/**
 * Typed question: a fallback for noisy platforms, no mic permission,
 * or riders who prefer typing. Clears itself after sending.
 */
export default function TextAsk({ onAsk, disabled, hasPhoto }) {
  const [text, setText] = useState('');
  const canSend = !disabled && (text.trim() !== '' || hasPhoto);

  function handleSubmit(event) {
    event.preventDefault();
    if (!canSend) return;
    onAsk(text.trim());
    setText('');
  }

  return (
    <form className="text-ask" onSubmit={handleSubmit}>
      <label htmlFor="question" className="visually-hidden">
        Type your question
      </label>
      <input
        id="question"
        className="text-ask__input"
        type="text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="e.g. Swargate to Hinjewadi?"
        autoComplete="off"
        enterKeyHint="send"
        maxLength={500}
        disabled={disabled}
      />
      <button type="submit" className="btn btn--primary" disabled={!canSend}>
        Ask
      </button>
    </form>
  );
}
