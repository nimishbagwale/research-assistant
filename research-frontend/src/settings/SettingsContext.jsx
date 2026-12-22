import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useState } from 'react';
import { DEFAULTS, sanitize } from './schema.js';

const STORAGE_KEY = 'ra.settings.v1';
const SettingsContext = createContext(null);

function load() {
  try {
    return sanitize(JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}'));
  } catch {
    return { ...DEFAULTS };
  }
}

function useMedia(query) {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const media = window.matchMedia(query);
    const update = () => setMatches(media.matches);
    media.addEventListener('change', update);
    return () => media.removeEventListener('change', update);
  }, [query]);
  return matches;
}

export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState(load);
  const systemDark = useMedia('(prefers-color-scheme: dark)');
  const systemReduced = useMedia('(prefers-reduced-motion: reduce)');

  const resolved = useMemo(
    () => ({
      theme: settings.theme === 'system' ? (systemDark ? 'dark' : 'light') : settings.theme,
      motion: settings.motion === 'system' ? (systemReduced ? 'reduced' : 'full') : settings.motion,
    }),
    [settings.theme, settings.motion, systemDark, systemReduced],
  );

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch {
      /* storage may be full or blocked */
    }
  }, [settings]);

  useLayoutEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = resolved.theme;
    root.dataset.motion = resolved.motion;
    root.dataset.accent = settings.accent;
    root.dataset.font = settings.font;
    root.dataset.density = settings.density;
    root.dataset.width = settings.width;
    root.dataset.contrast = settings.contrast;
    root.style.setProperty('--fs', String(settings.fontScale));
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', resolved.theme === 'dark' ? '#141413' : '#ebeae5');
  }, [settings, resolved]);

  const set = useCallback((key, value) => setSettings((previous) => sanitize({ ...previous, [key]: value })), []);
  const reset = useCallback(() => setSettings({ ...DEFAULTS }), []);

  const value = useMemo(() => ({ settings, resolved, set, reset }), [settings, resolved, set, reset]);
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings() {
  const context = useContext(SettingsContext);
  if (!context) throw new Error('useSettings must be used inside SettingsProvider');
  return context;
}