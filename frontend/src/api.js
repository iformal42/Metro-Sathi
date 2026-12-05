/**
 * Small HTTP client for the Metro Saathi backend.
 * Keeping fetch calls in one place ensures consistent error messages across UI components.
 */

async function requestJson(url, options = {}) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Could not reach Metro Saathi. Check your connection and try again.");
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const detail = data && typeof data.detail === "string" ? data.detail : null;
    throw new Error(detail || `Something went wrong (HTTP ${response.status}).`);
  }

  return data;
}

/**
 * Send a multimodal question (image, audio, and/or text) to /api/ask.
 */
export function askSaathi(payload) {
  return requestJson("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

/**
 * Check backend health and whether mock mode is enabled.
 */
export function getHealth() {
  return requestJson("/api/health");
}

/**
 * Fetch Pune Metro line and station data from the backend.
 */
export function getStations() {
  return requestJson("/api/stations");
}
