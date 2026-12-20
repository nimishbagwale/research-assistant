import { useEffect, useRef, useState } from 'react';
import { ChevronDown, Check } from 'lucide-react';
import { MODES, LEVELS, STYLES, getMode } from './modes.js';

function Select({ label, value, onChange, choices, disabled }) {
  return (
    <label className="mode-option">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)} disabled={disabled}>
        {choices.map((choice) => (
          <option key={choice.id} value={choice.id}>{choice.label}</option>
        ))}
      </select>
    </label>
  );
}

export default function ModePicker({ modeId, onMode, settings, onSettings, disabled }) {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef(null);
  const mode = getMode(modeId);
  const Icon = mode.icon;

  useEffect(() => {
    if (!open) return undefined;
    const close = (event) => { if (!wrapRef.current?.contains(event.target)) setOpen(false); };
    const escape = (event) => { if (event.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', close);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('mousedown', close);
      document.removeEventListener('keydown', escape);
    };
  }, [open]);

  const countChoices = mode.count
    ? Array.from({ length: mode.count.max - mode.count.min + 1 }, (_, index) => {
        const value = mode.count.min + index;
        return { id: String(value), label: String(value) };
      })
    : [];

  return (
    <div className="mode-bar" ref={wrapRef}>
      <button
        type="button"
        className="mode-picker"
        onClick={() => setOpen((value) => !value)}
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
      >
        <Icon size={16} /> {mode.label} <ChevronDown size={14} />
      </button>

      {open && (
        <div className="mode-menu" role="listbox">
          {MODES.map((item) => {
            const ItemIcon = item.icon;
            return (
              <button
                type="button"
                role="option"
                aria-selected={item.id === modeId}
                key={item.id}
                className={`mode-menu-item ${item.id === modeId ? 'selected' : ''}`}
                onClick={() => { onMode(item.id); setOpen(false); }}
              >
                <ItemIcon size={16} />
                <span><strong>{item.label}</strong><small>{item.description}</small></span>
                {item.id === modeId && <Check size={14} />}
              </button>
            );
          })}
        </div>
      )}

      {mode.options?.includes('level') && (
        <Select label="Level" value={settings.level} choices={LEVELS} disabled={disabled} onChange={(level) => onSettings({ level })} />
      )}
      {mode.options?.includes('style') && (
        <Select label="Style" value={settings.style} choices={STYLES} disabled={disabled} onChange={(style) => onSettings({ style })} />
      )}
      {mode.options?.includes('count') && (
        <Select
          label={mode.id === 'quiz' ? 'Questions' : 'Papers'}
          value={String(settings.counts[mode.id])}
          choices={countChoices}
          disabled={disabled}
          onChange={(value) => onSettings({ counts: { ...settings.counts, [mode.id]: Number(value) } })}
        />
      )}
    </div>
  );
}
