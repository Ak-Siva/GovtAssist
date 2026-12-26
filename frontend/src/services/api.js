const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function sendChatMessage({ message, language, sessionId, history = [] }) {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      language: language === "தமிழ்" ? "ta" : language === "English" ? "en" : "auto",
      session_id: sessionId,
      history: history.slice(-8)
    })
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || "The assistant is temporarily unavailable.");
  }
  return response.json();
}

export { API_BASE };


export async function fetchServices({ state, query } = {}) {
  const params = new URLSearchParams();
  if (state) params.set("state", state);
  if (query) params.set("q", query);
  const suffix = params.toString() ? "?" + params.toString() : "";
  const response = await fetch(API_BASE + "/api/services" + suffix);
  if (!response.ok) throw new Error("Unable to load the service catalogue.");
  return response.json();
}

export async function fetchService(serviceId) {
  const response = await fetch(API_BASE + "/api/services/" + encodeURIComponent(serviceId));
  if (!response.ok) throw new Error("Unable to load service details.");
  return response.json();
}
