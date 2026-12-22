import { useRef } from 'react';
import { ArrowUp, Activity } from 'lucide-react';
import ModePicker from '../scholar/ModePicker.jsx';
import { getMode } from '../scholar/modes.js';
import { useMagnetic } from '../fx/motion.js';

export default function Composer({ value, onChange, onSubmit, running, modeId, onMode, tool, onTool, inputRef, sendKey }) {
  const send = useRef(null);
  useMagnetic(send, 0.35);
  const mode = getMode(modeId);

  function onKeyDown(event) {
    if (event.key !== 'Enter') return;
    const wantsSend = sendKey === 'ctrlenter' ? event.ctrlKey || event.metaKey : !event.shiftKey && !event.ctrlKey && !event.metaKey;
    if (wantsSend) { event.preventDefault(); onSubmit(); }
  }

  return (
    <div className="composer-wrap">
      <form className="composer" onSubmit={(event) => { event.preventDefault(); onSubmit(); }}>
        <div className="composer-bar">
          <ModePicker modeId={modeId} onMode={onMode} settings={tool} onSettings={onTool} disabled={running} />
        </div>
        <div className="composer-row">
          <textarea
            ref={inputRef}
            value={value}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={onKeyDown}
            placeholder={mode.placeholder}
            rows={2}
            aria-label="Your question"
          />
          <button type="submit" className="send-btn" ref={send} disabled={!value.trim() || running} aria-label="Send" data-cursor-text="Send">
            {running ? <Activity size={20} /> : <ArrowUp size={20} />}
          </button>
        </div>
      </form>
      <p className="composer-hint">
        {sendKey === 'ctrlenter' ? 'Ctrl + Enter to send · Enter for a new line' : 'Enter to send · Shift + Enter for a new line'}
      </p>
    </div>
  );
}