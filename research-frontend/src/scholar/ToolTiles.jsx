import { ArrowUpRight } from 'lucide-react';
import { MODES } from './modes.js';

export default function ToolTiles({ onPick }) {
  const tools = MODES.filter((mode) => mode.scholar);
  return (
    <div className="tool-grid" role="list">
      {tools.map((mode, index) => {
        const Icon = mode.icon;
        return (
          <button type="button" role="listitem" className="tool-card" key={mode.id} onClick={() => onPick(mode.id)} data-cursor-text="Open">
            <span className="tool-top">
              <span className="tool-num">{String(index + 1).padStart(2, '0')}</span>
              <ArrowUpRight size={18} className="tool-arrow" />
            </span>
            <Icon size={22} className="tool-icon" />
            <strong>{mode.title}</strong>
            <small>{mode.description}</small>
          </button>
        );
      })}
    </div>
  );
}