import { useState } from 'react';
import { Settings, Download, RotateCcw, Trash2 } from 'lucide-react';
import Drawer from '../ui/Drawer.jsx';
import { useSettings } from './SettingsContext.jsx';
import { GROUPS, SHORTCUTS } from './schema.js';
import { formatBytes, storageUsage } from './exporters.js';

function Segmented({ item, value, onChange }) {
  return (
    <div className="seg" role="radiogroup" aria-label={item.label}>
      {item.options.map((option) => (
        <button type="button" role="radio" aria-checked={option.value === value} className={option.value === value ? 'on' : ''} key={String(option.value)} onClick={() => onChange(option.value)}>
          {option.label}
        </button>
      ))}
    </div>
  );
}

function Swatches({ item, value, onChange }) {
  return (
    <div className="swatches" role="radiogroup" aria-label={item.label}>
      {item.options.map((option) => (
        <button type="button" role="radio" aria-checked={option.value === value} aria-label={option.label} title={option.label} className={option.value === value ? 'on' : ''} key={option.value} style={{ '--swatch': option.color }} onClick={() => onChange(option.value)} />
      ))}
    </div>
  );
}

function Switch({ item, value, onChange }) {
  return (
    <button type="button" role="switch" aria-checked={value} aria-label={item.label} className={`switch ${value ? 'on' : ''}`} onClick={() => onChange(!value)}><i /></button>
  );
}

function Select({ item, value, onChange }) {
  return (
    <select className="select" aria-label={item.label} value={String(value)} onChange={(event) => onChange(event.target.value)}>
      {item.options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
    </select>
  );
}

const CONTROLS = { segmented: Segmented, swatches: Swatches, toggle: Switch, select: Select };

function Row({ item, value, onChange }) {
  const Control = CONTROLS[item.type];
  const inline = item.type === 'toggle';
  return (
    <div className={`set-row ${inline ? 'inline' : ''}`}>
      <div className="set-copy"><strong>{item.label}</strong>{item.hint && <small>{item.hint}</small>}</div>
      <Control item={item} value={value} onChange={onChange} />
    </div>
  );
}

export default function SettingsPanel({ open, onClose, sessionCount, onExport, onClearHistory, onReset, confirmDelete }) {
  const { settings, set } = useSettings();
  const [armed, setArmed] = useState(null);

  function guarded(name, action) {
    if (confirmDelete && armed !== name) { setArmed(name); return; }
    setArmed(null);
    action();
  }

  return (
    <Drawer open={open} onClose={onClose} title="Settings" icon={Settings}>
      {GROUPS.map((group) => (
        <section className="set-group" key={group.id}>
          <h3>{group.title}</h3>
          {group.items.map((item) => (
            <Row key={item.key} item={item} value={settings[item.key]} onChange={(value) => set(item.key, value)} />
          ))}
        </section>
      ))}

      <section className="set-group">
        <h3>Your data</h3>
        <p className="set-note">{sessionCount} chat{sessionCount === 1 ? '' : 's'} loaded · {formatBytes(storageUsage())} stored in this browser</p>
        <div className="set-actions">
          <button type="button" className="outline-btn" onClick={() => onExport('markdown')} disabled={!sessionCount}><Download size={15} /> Export as Markdown</button>
          <button type="button" className="outline-btn" onClick={() => onExport('json')} disabled={!sessionCount}><Download size={15} /> Export as JSON</button>
          <button type="button" className={`outline-btn ${armed === 'clear' ? 'danger' : ''}`} disabled={!sessionCount} onClick={() => guarded('clear', onClearHistory)} onBlur={() => setArmed(null)}>
            <Trash2 size={15} /> {armed === 'clear' ? 'Click again to clear' : 'Clear history'}
          </button>
          <button type="button" className={`outline-btn ${armed === 'reset' ? 'danger' : ''}`} onClick={() => guarded('reset', onReset)} onBlur={() => setArmed(null)}>
            <RotateCcw size={15} /> {armed === 'reset' ? 'Click again to reset' : 'Reset settings'}
          </button>
        </div>
      </section>

      <section className="set-group">
        <h3>Keyboard shortcuts</h3>
        <ul className="shortcuts">
          {SHORTCUTS.map((shortcut) => (
            <li key={shortcut.label}><span>{shortcut.label}</span><span>{shortcut.keys.map((key) => <kbd key={key}>{key}</kbd>)}</span></li>
          ))}
        </ul>
      </section>
    </Drawer>
  );
}