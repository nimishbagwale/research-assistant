import { useEffect } from 'react';
import { AlertCircle, Check, X } from 'lucide-react';

export default function Toast({ toast, onClose }) {
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(onClose, toast.tone === 'error' ? 6000 : 3200);
    return () => clearTimeout(timer);
  }, [toast, onClose]);
  if (!toast) return null;
  return (
    <div className={`toast ${toast.tone}`} role={toast.tone === 'error' ? 'alert' : 'status'}>
      {toast.tone === 'error' ? <AlertCircle size={17} /> : <Check size={17} />}
      <span>{toast.message}</span>
      <button type="button" onClick={onClose} aria-label="Dismiss"><X size={15} /></button>
    </div>
  );
}