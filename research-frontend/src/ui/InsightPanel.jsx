import { Check, ArrowUpRight } from 'lucide-react';
import ScholarPanel from '../scholar/ScholarPanel.jsx';
import { getMode } from '../scholar/modes.js';

export const STEP_ORDER = ['planning', 'researching', 'analyzing', 'tools', 'summarizing', 'critiquing'];

export const STEP_META = [
  { id: 'planning', label: 'Planning', description: 'Breaking down your question' },
  { id: 'researching', label: 'Researching', description: 'Searching the web and papers' },
  { id: 'analyzing', label: 'Analyzing', description: 'Reasoning over the evidence' },
  { id: 'tools', label: 'Using tools', description: 'Calculator, code, currency, time' },
  { id: 'summarizing', label: 'Writing', description: 'Compiling the answer' },
  { id: 'critiquing', label: 'Reviewing', description: 'Quality check, may send back' },
];

export default function InsightPanel({ running, modeId, stepsState, sources }) {
  const mode = getMode(modeId);
  const done = STEP_ORDER.filter((id) => stepsState[id] === 'done').length;
  return (
    <aside className="insight lcd" aria-label="Pipeline and sources">
      <div className="insight-head">
        <span className="label">{mode.scholar ? 'Research tool' : 'Live system'}</span>
        <span className={`status ${running ? 'on' : ''}`}><i /> {running ? 'Working' : 'Standby'}</span>
      </div>

      {mode.scholar ? (
        <ScholarPanel modeId={modeId} running={running} />
      ) : (
        <>
          <div className="counter" aria-live="polite">
            <strong>{String(done).padStart(2, '0')}</strong><span>/ {String(STEP_ORDER.length).padStart(2, '0')}</span>
          </div>
          <ol className="steps">
            {STEP_META.map((step, index) => {
              const state = stepsState[step.id];
              return (
                <li className={`step ${state}`} key={step.id}>
                  <span className="step-index">{state === 'done' ? <Check size={13} /> : String(index + 1).padStart(2, '0')}</span>
                  <span className="step-copy"><strong>{step.label}</strong><small>{step.description}</small></span>
                  <span className="step-state">{state === 'done' ? 'Done' : state === 'active' ? 'Now' : state === 'skipped' ? 'Skipped' : ''}</span>
                </li>
              );
            })}
          </ol>
        </>
      )}

      <div className="sources">
        <div className="sources-head"><span className="label">Sources</span><span>{sources.length ? String(sources.length).padStart(2, '0') : ''}</span></div>
        {sources.length === 0 && <p className="sources-empty">Sources from your research appear here.</p>}
        <ul>
          {sources.slice(0, 8).map((source, index) => (
            <li key={source.url}>
              <a href={source.url} target="_blank" rel="noreferrer" data-cursor-text="Open">
                <span className="source-num">{String(index + 1).padStart(2, '0')}</span>
                <span className="source-copy"><strong>{source.domain}</strong><small>{source.url.length > 44 ? `${source.url.slice(0, 44)}…` : source.url}</small></span>
                <ArrowUpRight size={15} />
              </a>
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}