/**
 * Small pill that tells the rider these are sample answers, not live AI.
 * Shown when the server runs in mock mode or a response is marked mock.
 */
export default function DemoBadge({ visible }) {
  if (!visible) return null;
  return (
    <span className="demo-badge" title="No Gemini key set: answers are samples.">
      Demo mode
    </span>
  );
}
