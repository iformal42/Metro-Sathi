// All network calls live here, so components never build URLs or parse errors.

const ASK_TIMEOUT_MS = 45_000; // a bit longer than the backend's Gemini timeout

/** Turn a failed response into a friendly Error (backend sends {detail}). */
async function toError(res) {
  let message = `Something went wrong (${res.status}). Please try again.`;
  try {
    const body = await res.json();
    if (typeof body.detail === 'string') message = body.detail;
  } catch {
    // Body was not JSON; keep the generic message.
  }
  return new Error(message);
}

async function getJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw await toError(res);
  return res.json();
}

/** { status, mock_mode, model } */
export const getHealth = () => getJson('/api/health');

/** Contents of backend/stations.json (lines, colours, interchanges). */
export const getStations = () => getJson('/api/stations');

/**
 * Ask Metro Saathi a question.
 * @param {{image?: {base64, mime}, audio?: {base64, mime}, text?: string,
 *          langHint?: string, savedPlaces?: Array<{label, place}>}} input
 * @returns {Promise<object>} the structured answer (see README "API contract")
 */
export async function askSaathi({ image, audio, text, langHint = 'auto', savedPlaces = [] }) {
  const body = {
    image_base64: image?.base64,
    image_mime: image?.mime,
    audio_base64: audio?.base64,
    audio_mime: audio?.mime,
    text: text?.trim() || undefined,
    lang_hint: langHint,
    saved_places: savedPlaces,
  };

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ASK_TIMEOUT_MS);
  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    if (!res.ok) throw await toError(res);
    return await res.json();
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error('Saathi took too long to answer. Please try again.');
    }
    if (err instanceof TypeError) {
      // fetch() throws TypeError when the network is down.
      throw new Error('No connection to Saathi. Check your internet and try again.');
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
