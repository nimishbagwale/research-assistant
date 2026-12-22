import { useMemo, useState } from 'react';
import { History, Trash2, Search } from 'lucide-react';
import Drawer from './Drawer.jsx';

export default function HistoryDrawer({ open, onClose, sessions, activeId, onSelect, onDelete, onClearAll, confirmDelete }) {
  const [query, setQuery] = useState('');
  const [pending, setPending] = useState(null);
  const [clearing, setClearing] = useState(false);

  const shown = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return needle ? sessions.filter((session) => session.title.toLowerCase().includes(needle)) : sessions;
  }, [sessions, query]);

  function askDelete(event, id) {
    event.stopPropagation();
    if (confirmDelete) setPending(id);
    else onDelete(id);
  }

  function clearAll() {
    if (confirmDelete && !clearing) { setClearing(true); return; }
    setClearing(false);
    onClearAll();
  }

  return (
    <Drawer
      open={open}
      onClose={onClose}
      title="History"
      icon={History}
      actions={sessions.length > 0 && (
        <button type="button" className={`text-btn ${clearing ? 'danger' : ''}`} onClick={clearAll} onBlur={() => setClearing(false)}>
          {clearing ? 'Click again to clear all' : 'Clear all'}
        </button>
      )}
    >
      <label className="search-field">
        <Search size={16} />
        <input type="search" placeholder="Search your chats" value={query} onChange={(event) => setQuery(event.target.value)} />
      </label>
      {shown.length === 0 && <p className="drawer-empty">{sessions.length ? 'No chats match that search.' : 'Your research history will appear here once you start a chat.'}</p>}
      <ul className="hist-list">
        {shown.map((session, index) => (
          <li key={session.id}>
            <div className={`hist-item ${session.id === activeId ? 'selected' : ''}`}>
              <button type="button" className="hist-main" onClick={() => onSelect(session)}>
                <span className="hist-num">{String(index + 1).padStart(2, '0')}</span>
                <span className="hist-copy"><strong>{session.title}</strong><small>{session.status}{session.date ? ` · ${session.date}` : ''}</small></span>
              </button>
              {pending === session.id ? (
                <span className="hist-confirm">
                  <button type="button" className="text-btn danger" onClick={() => { setPending(null); onDelete(session.id); }}>Delete</button>
                  <button type="button" className="text-btn" onClick={() => setPending(null)}>Keep</button>
                </span>
              ) : (
                <button type="button" className="icon-btn small" aria-label={`Delete ${session.title}`} onClick={(event) => askDelete(event, session.id)}><Trash2 size={15} /></button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </Drawer>
  );
}