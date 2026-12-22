export const API_BASE = import.meta.env.VITE_API_URL || 'https://research-assistant-api-1cvk.onrender.com';

export async function apiRequest(path, options) {
  return fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
}

export function getUserId() {
  const key = 'ara_user_id';
  let id = localStorage.getItem(key);
  if (!id) {
    id = 'u_' + Math.random().toString(36).slice(2) + Date.now().toString(36);
    localStorage.setItem(key, id);
  }
  return id;
}

export const timeLabel = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

export function extractSources(text) {
  if (!text) return [];
  const inline = [...text.matchAll(/\[https?:\/\/([^\]\s]+)\]/g)].map((match) => 'https://' + match[1]);
  const plain = text.match(/(?<!\[)https?:\/\/[^\s),\]"'<>]+/g) || [];
  const all = [...new Set([...inline, ...plain])].filter(
    (url) => !url.includes('source.com') && !url.includes('example.com') && !url.includes('bing.com/aclick'),
  );
  return all.slice(0, 8).map((url) => {
    try { return { url, domain: new URL(url).hostname.replace('www.', '') }; }
    catch { return { url, domain: url.slice(0, 28) }; }
  });
}