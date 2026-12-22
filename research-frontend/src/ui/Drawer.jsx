import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

export default function Drawer({ open, title, icon: Icon, onClose, children, actions }) {
  const panel = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const previous = document.activeElement;
    panel.current?.focus();
    const onKey = (event) => { if (event.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      if (previous instanceof HTMLElement) previous.focus();
    };
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="drawer-root">
      <div className="drawer-backdrop" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-modal="true" aria-label={title} ref={panel} tabIndex={-1}>
        <header className="drawer-head">
          <h2>{Icon && <Icon size={18} />}{title}</h2>
          <div className="drawer-actions">
            {actions}
            <button type="button" className="icon-btn" onClick={onClose} aria-label="Close" data-cursor-text="Close"><X size={18} /></button>
          </div>
        </header>
        <div className="drawer-body">{children}</div>
      </aside>
    </div>
  );
}