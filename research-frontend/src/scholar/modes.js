import { Globe2, Lightbulb, Route, BookOpen, ListChecks, FileText } from 'lucide-react';

export const LEVELS = [
  { id: 'simple', label: 'Simple' },
  { id: 'undergrad', label: 'Undergrad' },
  { id: 'expert', label: 'Expert' },
];

export const STYLES = [
  { id: 'apa', label: 'APA' },
  { id: 'ieee', label: 'IEEE' },
];

const PAPER_INPUT = 'Paste an arXiv or DOI link, a paper title, or an abstract';

export const MODES = [
  {
    id: 'web',
    label: 'Web research',
    icon: Globe2,
    scholar: false,
    description: 'Ask anything. Searches the web, and papers when the question needs evidence.',
    placeholder: 'What would you like to understand?',
  },
  {
    id: 'novelty',
    tool: 'novelty',
    label: 'Novelty check',
    icon: Lightbulb,
    scholar: true,
    title: 'Is my idea novel?',
    description: 'Compare your idea with published papers and see the closest prior work.',
    placeholder: 'Describe your research idea in a few sentences, or paste your abstract',
    options: [],
    howItWorks: [
      'Turns your idea into search queries',
      'Searches PubMed, Semantic Scholar, OpenAlex and arXiv',
      'Compares the closest papers and shows what overlaps and what is open',
    ],
  },
  {
    id: 'learning_path',
    tool: 'learning_path',
    label: 'Learning path',
    icon: Route,
    scholar: true,
    title: 'Learn a topic',
    description: 'A reading order of papers, from the basics to advanced work.',
    placeholder: 'Enter a topic, for example diffusion models',
    options: ['count'],
    count: { min: 3, max: 7, default: 5 },
    howItWorks: [
      'Finds surveys, foundational and recent papers on the topic',
      'Orders them from basics to advanced',
      'Summarises each from its abstract and says why to read it at that point',
    ],
  },
  {
    id: 'explain',
    tool: 'explain',
    label: 'Explain a paper',
    icon: BookOpen,
    scholar: true,
    title: 'Explain a paper',
    description: 'Get a paper explained at a level that suits you.',
    placeholder: PAPER_INPUT,
    options: ['level'],
    howItWorks: [
      'Finds the paper from a link, a title, or pasted text',
      'Reads its abstract',
      'Explains it at the level you pick and lists the key terms',
    ],
  },
  {
    id: 'quiz',
    tool: 'quiz',
    label: 'Quiz me',
    icon: ListChecks,
    scholar: true,
    title: 'Quiz me on a paper',
    description: 'Check your understanding with questions and flashcards.',
    placeholder: PAPER_INPUT,
    options: ['count'],
    count: { min: 3, max: 8, default: 5 },
    howItWorks: [
      'Finds the paper and reads its abstract',
      'Writes questions that test understanding, not trivia',
      'Gives instant feedback, plus flashcards for revision',
    ],
  },
  {
    id: 'related_work',
    tool: 'related_work',
    label: 'Related work',
    icon: FileText,
    scholar: true,
    title: 'Draft related work',
    description: 'A cited related-work paragraph with a formatted reference list.',
    placeholder: 'Describe your project or paper in a few sentences',
    options: ['style', 'count'],
    count: { min: 3, max: 10, default: 6 },
    howItWorks: [
      'Finds papers close to your work',
      'Writes one paragraph that cites only those papers',
      'Builds the reference list from the paper records in APA or IEEE',
    ],
  },
];

export const DEFAULT_MODE = 'web';

export const getMode = (id) => MODES.find((mode) => mode.id === id) ?? MODES[0];

export function toolDefaults(preferences = {}) {
  const size = Number(preferences.listSize) || 5;
  return {
    level: preferences.explainLevel ?? 'undergrad',
    style: preferences.citationStyle ?? 'apa',
    counts: Object.fromEntries(
      MODES.filter((mode) => mode.count).map((mode) => [mode.id, Math.max(mode.count.min, Math.min(mode.count.max, size))]),
    ),
  };
}

export function payloadFor(mode, query, settings, sessionId, userId) {
  return {
    tool: mode.tool,
    input: query,
    level: settings.level,
    style: settings.style,
    count: mode.count ? settings.counts[mode.id] : undefined,
    session_id: sessionId,
    user_id: userId,
  };
}