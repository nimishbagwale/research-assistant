import { useState } from 'react';
import { Copy, Check, ExternalLink, Info } from 'lucide-react';

const URL_OR_ITALIC = /(\*[^*]+\*|https?:\/\/[^\s)]+)/g;

export const safeUrl = (url) => (/^https?:\/\//i.test(url ?? '') ? url : null);

export function Inline({ text }) {
  return String(text ?? '').split(URL_OR_ITALIC).map((part, index) => {
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) return <em key={index}>{part.slice(1, -1)}</em>;
    if (/^https?:\/\//i.test(part)) {
      const clean = part.replace(/[.,;]+$/, '');
      return <span key={index}><a href={clean} target="_blank" rel="noreferrer">{clean}</a>{part.slice(clean.length)}</span>;
    }
    return part;
  });
}

export function CopyButton({ text, label = 'Copy' }) {
  const [done, setDone] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setTimeout(() => setDone(false), 1600);
    } catch {
      /* clipboard is not available in this browser */
    }
  }
  return (
    <button type="button" className="rv-ghost" onClick={() => void copy()}>
      {done ? <Check size={13} /> : <Copy size={13} />} {done ? 'Copied' : label}
    </button>
  );
}

export function PaperRef({ paper }) {
  const url = safeUrl(paper.url);
  const authors = (paper.authors ?? []).slice(0, 3).join(', ') + ((paper.author_count ?? 0) > 3 ? ' et al.' : '');
  const citations = paper.citations != null ? `${Number(paper.citations).toLocaleString()} citations` : '';
  const meta = [authors, paper.year, paper.venue, citations].filter(Boolean).join(' · ');
  return (
    <div className="sch-paper">
      {url ? <a href={url} target="_blank" rel="noreferrer">{paper.title} <ExternalLink size={12} /></a> : <span className="sch-paper-title">{paper.title}</span>}
      {meta && <small>{meta}</small>}
    </div>
  );
}

export function Caveat({ text }) {
  if (!text) return null;
  return <p className="sch-caveat"><Info size={14} /> <span>{text}</span></p>;
}

export function CardHeader({ icon: Icon, title, subtitle, children }) {
  return (
    <header className="sch-head">
      <span className="sch-head-icon"><Icon size={16} /></span>
      <div><strong>{title}</strong>{subtitle && <small>{subtitle}</small>}</div>
      {children && <div className="sch-head-actions">{children}</div>}
    </header>
  );
}
