const API_BASE = import.meta.env.VITE_API_URL || 'https://research-assistant-api-1cvk.onrender.com';

function messageFrom(body) {
  const detail = body?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return `Please check your input: ${detail[0].msg}.`;
  return 'Something went wrong. Please try again.';
}

export async function runScholarTool(payload) {
  let response;
  try {
    response = await fetch(`${API_BASE}/scholar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error('Could not reach the server. Check your connection and try again.');
  }
  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }
  if (!response.ok) throw new Error(messageFrom(body));
  return body;
}

export function sourcesFromPapers(papers) {
  const seen = new Set();
  const sources = [];
  for (const paper of papers ?? []) {
    if (!paper.url || seen.has(paper.url)) continue;
    seen.add(paper.url);
    let domain = paper.url.slice(0, 28);
    try {
      domain = new URL(paper.url).hostname.replace('www.', '');
    } catch {
      /* keep the fallback */
    }
    sources.push({ url: paper.url, domain });
    if (sources.length === 8) break;
  }
  return sources;
}
