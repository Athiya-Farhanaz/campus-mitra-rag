export interface SearchResult {
  summary: string;
  sources: string[];
  mode: string;
}

export interface HealthStatus {
  status: string;
  college: string;
  documents: number;
  retrieval_mode: string;
  llm_enabled: boolean;
  llm_model: string | null;
  supabase_enabled: boolean;
}

export interface StatsResponse {
  documents: number;
  categories: Record<string, number>;
  retrieval_mode: string;
  llm_enabled: boolean;
  queries_served: number;
  feedback: {
    up: number;
    down: number;
  };
}

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "/api/backend"
).replace(/\/$/, "");

export const checkHealth = async (): Promise<HealthStatus | null> => {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
    });
    if (!response.ok) return null;
    return (await response.json()) as HealthStatus;
  } catch {
    return null;
  }
};

export const searchQuery = async (query: string): Promise<SearchResult> => {
  const response = await fetch(`${API_BASE_URL}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Failed to fetch response from server.");
  }

  return {
    summary:
      data.generated_response ||
      "Sorry, I couldn't find an answer for that. Please try rephrasing.",
    sources: Array.isArray(data.sources) ? data.sources : [],
    mode: data.mode || "rag",
  };
};

export const submitFeedback = async (
  query: string,
  responseText: string,
  rating: "up" | "down"
): Promise<boolean> => {
  try {
    const resp = await fetch(`${API_BASE_URL}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, response: responseText, rating }),
    });
    return resp.ok;
  } catch {
    return false;
  }
};

export const getStats = async (): Promise<StatsResponse | null> => {
  try {
    const resp = await fetch(`${API_BASE_URL}/stats`, { method: "GET" });
    if (!resp.ok) return null;
    return (await resp.json()) as StatsResponse;
  } catch {
    return null;
  }
};

export const getAttendanceLink = async (
  rollNumber: string
): Promise<{ message: string; url: string; erp_url?: string }> => {
  const response = await fetch(`${API_BASE_URL}/get-attendance`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rollNumber }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Failed to fetch attendance link.");
  }
  return data;
};
