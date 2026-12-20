import { getMode } from './modes.js';

export default function ScholarPanel({ modeId, running }) {
  const mode = getMode(modeId);
  const Icon = mode.icon;
  return (
    <div className="scholar-panel">
      <div className="scholar-panel-head">
        <span className="scholar-panel-icon"><Icon size={18} /></span>
        <div>
          <strong>{mode.title}</strong>
          <small>{running ? 'Working on it. This usually takes 10 to 30 seconds.' : mode.description}</small>
        </div>
      </div>
      <ol className="scholar-panel-steps">
        {(mode.howItWorks ?? []).map((step) => <li key={step}>{step}</li>)}
      </ol>
      <p className="scholar-panel-note">
        Paper data from PubMed, Semantic Scholar, OpenAlex and arXiv. Results are based on titles and abstracts, so check the papers before you rely on them.
      </p>
    </div>
  );
}
