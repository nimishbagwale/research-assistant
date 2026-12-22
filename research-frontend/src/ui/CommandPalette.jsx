import { useEffect, useMemo, useRef, useState } from 'react';
import { CornerDownLeft, Search } from 'lucide-react';

export default function CommandPalette({ open, onClose, commands }) {
  const [query, setQuery] = useState('');
  const [index, setIndex] = useState(0);
  const input = useRef(null);
  const list = useRef(null);

  useEffect(() => {
    if (open) { setQuery(''); setIndex(0); setTimeout(() => input.current?.focus(), 0); }
  }, [open]);

  const results = useMemo(() => {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    return commands.filter((command) => {
      const haystack = `${command.label} ${command.group} ${command.hint ?? ''}`.toLowerCase();
      return words.every((word) => haystack.includes(word));
    }).slice(0, 40);
  }, [commands, query]);

  useEffect(() => { setIndex(0); }, [query]);
  useEffect(() => {
    list.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' });
  }, [index]);

  if (!open) return null;

  function run(command) {
    onClose();
    command.run();
  }

  function onKeyDown(event) {
    if (event.key === 'Escape') { event.preventDefault(); onClose(); }
    else if (event.key === 'ArrowDown') { event.preventDefault(); setIndex((value) => Math.min(value + 1, results.length - 1)); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); setIndex((value) => Math.max(value - 1, 0)); }
    else if (event.key === 'Enter' && results[index]) { event.preventDefault(); run(results[index]); }
  }

  return (
    <div className="palette-root" onKeyDown={onKeyDown}>
      <div className="drawer-backdrop" onClick={onClose} />
      <div className="palette" role="dialog" aria-modal="true" aria-label="Command palette">
        <label className="palette-input">
          <Search size={18} />
          <input ref={input} value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Type a command or search your chats" aria-controls="palette-list" />
          <kbd>Esc</kbd>
        </label>
        <ul className="palette-list" id="palette-list" role="listbox" ref={list}>
          {results.length === 0 && <li className="palette-empty">Nothing matches “{query}”.</li>}
          {results.map((command, position) => {
            const Icon = command.icon;
            return (
              <li key={command.id} role="option" aria-selected={position === index}>
                <button type="button" className={position === index ? 'active' : ''} onMouseMove={() => setIndex(position)} onClick={() => run(command)}>
                  {Icon && <Icon size={17} />}
                  <span className="palette-label">{command.label}</span>
                  <span className="palette-group">{command.group}</span>
                  {position === index && <CornerDownLeft size={15} />}
                </button>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}