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
