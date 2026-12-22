import { MODES } from '../scholar/modes.js';

const option = (value, label) => ({ value, label });
const on = (key, label, hint, def = true) => ({ key, type: 'toggle', label, hint, default: def });

export const GROUPS = [
  {
    id: 'appearance',
    title: 'Appearance',
    items: [
      {
        key: 'theme', type: 'segmented', label: 'Theme', hint: 'System follows your device.', default: 'system',
        options: [option('system', 'System'), option('light', 'Light'), option('dark', 'Dark')],
      },
      {
        key: 'accent', type: 'swatches', label: 'Accent color', default: 'red',
        options: [
          { value: 'red', label: 'Signal red', color: '#e8281e' },
          { value: 'blue', label: 'Blue', color: '#2750d8' },
          { value: 'green', label: 'Green', color: '#1f7a4d' },
          { value: 'amber', label: 'Amber', color: '#c98a12' },
          { value: 'violet', label: 'Violet', color: '#6d3fd1' },
          { value: 'ink', label: 'Ink', color: 'linear-gradient(135deg, #0e0e0d 50%, #efeee8 50%)' },
        ],
      },
      {
        key: 'fontScale', type: 'segmented', label: 'Text size', default: 1,
        options: [option(0.9, 'Small'), option(1, 'Default'), option(1.12, 'Large'), option(1.25, 'Extra large')],
      },
      {
        key: 'font', type: 'segmented', label: 'Typeface', default: 'sans',
        options: [option('sans', 'Sans'), option('serif', 'Serif'), option('mono', 'Mono')],
      },
      {
        key: 'density', type: 'segmented', label: 'Density', default: 'comfortable',
        options: [option('comfortable', 'Comfortable'), option('compact', 'Compact')],
      },
      {
        key: 'width', type: 'segmented', label: 'Reading width', default: 'medium',
        options: [option('narrow', 'Narrow'), option('medium', 'Medium'), option('wide', 'Wide')],
      },
      {
        key: 'contrast', type: 'segmented', label: 'Contrast', default: 'normal',
        options: [option('normal', 'Normal'), option('high', 'High')],
      },
    ],
  },
  {
    id: 'motion',
    title: 'Motion and effects',
    items: [
      {
        key: 'motion', type: 'segmented', label: 'Animations', hint: 'System follows your device’s reduce-motion setting.', default: 'system',
        options: [option('system', 'System'), option('full', 'Full'), option('reduced', 'Reduced')],
      },
      on('cursor', 'Custom cursor', 'Desktop with a mouse only.'),
      on('intro', 'Intro animation', 'Plays once per browser session.'),
    ],
  },
  {
    id: 'research',
    title: 'Research',
    items: [
      {
        key: 'defaultTool', type: 'select', label: 'Open with', hint: 'The tool selected when the app starts.', default: 'web',
        options: MODES.map((mode) => option(mode.id, mode.label)),
      },
      {
        key: 'depth', type: 'segmented', label: 'Web research depth', hint: 'Deep checks more sources and takes longer.', default: 'deep',
        options: [option('quick', 'Quick'), option('deep', 'Deep')],
      },
      {
        key: 'papers', type: 'segmented', label: 'Scientific papers in answers', hint: 'Auto lets the planner decide when evidence needs papers.', default: 'auto',
        options: [option('auto', 'Auto'), option('always', 'Always'), option('off', 'Off')],
      },
      {
        key: 'language', type: 'segmented', label: 'Answer language', default: 'en',
        options: [option('en', 'English'), option('hinglish', 'Hinglish')],
      },
      {
        key: 'citationStyle', type: 'segmented', label: 'Default citation style', default: 'apa',
        options: [option('apa', 'APA'), option('ieee', 'IEEE')],
      },
      {
        key: 'explainLevel', type: 'segmented', label: 'Default explanation level', default: 'undergrad',
        options: [option('simple', 'Simple'), option('undergrad', 'Undergrad'), option('expert', 'Expert')],
      },
      {
        key: 'listSize', type: 'segmented', label: 'Default list size', hint: 'Papers in a learning path or related work, and questions in a quiz.', default: 5,
        options: [3, 4, 5, 6, 7].map((n) => option(n, String(n))),
      },
    ],
  },
  {
    id: 'chat',
    title: 'Chat',
    items: [
      {
        key: 'sendKey', type: 'segmented', label: 'Send with', default: 'enter',
        options: [option('enter', 'Enter'), option('ctrlenter', 'Ctrl + Enter')],
      },
      on('stream', 'Stream progress', 'Show each research step as it finishes.'),
      on('autoScroll', 'Auto-scroll to new answers'),
      on('timestamps', 'Show timestamps'),
      on('insightPanel', 'Show pipeline and sources panel', 'The dark panel on the right (desktop).'),
      on('confirmDelete', 'Confirm before deleting', 'Asks first when you delete chats.'),
    ],
  },
];

export const ITEMS = GROUPS.flatMap((group) => group.items);

export const DEFAULTS = Object.fromEntries(ITEMS.map((item) => [item.key, item.default]));

export function sanitize(input) {
  const next = {};
  for (const item of ITEMS) {
    const raw = input?.[item.key];
    if (item.type === 'toggle') {
      next[item.key] = typeof raw === 'boolean' ? raw : item.default;
    } else {
      const match = item.options.find((entry) => String(entry.value) === String(raw));
      next[item.key] = match ? match.value : item.default;
    }
  }
  return next;
}

export const SHORTCUTS = [
  { keys: ['Ctrl/⌘', 'K'], label: 'Open the command palette' },
  { keys: ['/'], label: 'Focus the input' },
  { keys: ['Alt', 'N'], label: 'New chat' },
  { keys: ['Alt', 'T'], label: 'Switch light and dark' },
  { keys: ['Alt', ','], label: 'Open settings' },
  { keys: ['Esc'], label: 'Close panels' },
];