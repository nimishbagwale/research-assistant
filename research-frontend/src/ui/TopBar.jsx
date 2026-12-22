import { useRef } from 'react';
import { Plus, History, Settings, Sun, Moon, Search } from 'lucide-react';
import { useMagnetic } from '../fx/motion.js';

export default function TopBar({ progress, indeterminate, dark, onNew, onHistory, onSettings, onTheme, onPalette }) {
  const newButton = useRef(null);
  useMagnetic(newButton, 0.3);
  const isMac = typeof navigator !== 'undefined' && /mac/i.test(navigator.platform);
  return (
    <header className="topbar">
      <a className="brand" href="/" aria-label="Research Assistant home">
        <span className="brand-mark" aria-hidden="true" />
        <span className="brand-name">Research Assistant</span>
      </a>
      <div className="topbar-actions">
        <button type="button" className="cmd-btn" onClick={onPalette} data-cursor-text="Search">
          <Search size={15} />
          <span>Search or run a command</span>
          <kbd>{isMac ? '⌘' : 'Ctrl'} K</kbd>
        </button>
        <button type="button" className="icon-btn" onClick={onHistory} aria-label="History" data-cursor-text="History"><History size={18} /></button>
        <button type="button" className="icon-btn" onClick={onTheme} aria-label={dark ? 'Switch to light theme' : 'Switch to dark theme'} data-cursor-text={dark ? 'Light' : 'Dark'}>{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
        <button type="button" className="icon-btn" onClick={onSettings} aria-label="Settings" data-cursor-text="Settings"><Settings size={18} /></button>
        <button type="button" className="solid-btn" ref={newButton} onClick={onNew} data-cursor-text="New"><Plus size={16} /> New chat</button>
      </div>
      <div className={`progress-rule ${indeterminate ? 'indeterminate' : ''} ${progress > 0 || indeterminate ? 'active' : ''}`} style={{ '--progress': `${progress}%` }} role="progressbar" aria-hidden={progress === 0 && !indeterminate} aria-valuenow={Math.round(progress)} aria-valuemin={0} aria-valuemax={100} />
    </header>
  );
}