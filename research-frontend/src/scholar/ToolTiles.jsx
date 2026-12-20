import { MODES } from './modes.js';

export default function ToolTiles({ onPick }) {
  return (
    <div className="tool-tiles" role="list">
      {MODES.filter((mode) => mode.scholar).map((mode) => {
        const Icon = mode.icon;
        return (
          <button type="button" role="listitem" className="tool-tile" key={mode.id} onClick={() => onPick(mode.id)}>
            <span className="tool-tile-icon"><Icon size={17} /></span>
            <strong>{mode.title}</strong>
            <small>{mode.description}</small>
          </button>
        );
      })}
    </div>
  );
}
