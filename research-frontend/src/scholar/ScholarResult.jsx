import { Lightbulb, Route, BookOpen, ListChecks, FileText, Loader2 } from 'lucide-react';
import { CardHeader, Caveat, CopyButton, Inline, PaperRef } from './parts.jsx';
import QuizView from './QuizView.jsx';
import { LEVELS, getMode } from './modes.js';

const VERDICT_CLASS = { likely_novel: 'good', partially_explored: 'warn', well_explored: 'bad', unknown: 'muted' };

function Section({ title, children }) {
  return <section className="sch-section"><h4>{title}</h4>{children}</section>;
}

function Bullets({ items }) {
  return <ul className="sch-bullets">{items.map((item) => <li key={item}>{item}</li>)}</ul>;
}

function NoveltyView({ data }) {
  return (
    <div className="sch-body">
      <div className={`sch-verdict ${VERDICT_CLASS[data.verdict] ?? 'muted'}`}>{data.verdict_label}</div>
      <p className="sch-lead">{data.summary}</p>
      {data.closest_work.length > 0 && (
        <Section title="Closest prior work">
          <ul className="sch-list">
            {data.closest_work.map((item) => (
              <li key={item.paper.title}>
                <div className="sch-list-top"><PaperRef paper={item.paper} /><span className={`sch-pill ${item.overlap}`}>{item.overlap} overlap</span></div>
                <p><strong>Overlaps:</strong> {item.overlaps}</p>
                <p><strong>Differs:</strong> {item.differs}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}
      {data.gaps.length > 0 && <Section title="What looks open"><Bullets items={data.gaps} /></Section>}
      {data.next_steps.length > 0 && <Section title="To sharpen the idea"><Bullets items={data.next_steps} /></Section>}
      {data.queries?.length > 0 && (
        <div className="sch-queries"><span>Searched for</span>{data.queries.map((query) => <code key={query}>{query}</code>)}</div>
      )}
      <Caveat text={data.caveat} />
    </div>
  );
}

function PathView({ data }) {
  return (
    <div className="sch-body">
      <ol className="sch-steps">
        {data.steps.map((step) => (
          <li key={step.order}>
            <span className="sch-step-num">{step.order}</span>
            <div>
              <div className="sch-list-top"><PaperRef paper={step.paper} /><span className={`sch-pill level-${step.level}`}>{step.level}</span></div>
              <p>{step.summary}</p>
              {step.why && <p className="sch-why"><strong>Why now:</strong> {step.why}</p>}
            </div>
          </li>
        ))}
      </ol>
      {data.ordered_by === 'citations' && <p className="sch-caveat-lite">The order here is based on citations and year, because the model could not rank them.</p>}
      <Caveat text={data.note} />
    </div>
  );
}

function ExplainView({ data, onLevel, busy }) {
  return (
    <div className="sch-body">
      <PaperRef paper={data.paper} />
      <div className="sch-levels" role="group" aria-label="Explanation level">
        {LEVELS.map((level) => (
          <button
            type="button"
            key={level.id}
            className={data.level === level.id ? 'active' : ''}
            disabled={busy || data.level === level.id}
            onClick={() => onLevel?.(level.id)}
          >
            {level.label}
          </button>
        ))}
      </div>
      {data.one_line && <p className="sch-lead">{data.one_line}</p>}
      <div className="sch-text">{data.explanation.split(/\n{2,}/).map((paragraph) => <p key={paragraph}>{paragraph}</p>)}</div>
      {data.key_terms.length > 0 && (
        <Section title="Key terms">
          <dl className="sch-terms">{data.key_terms.map((term) => <div key={term.term}><dt>{term.term}</dt><dd>{term.meaning}</dd></div>)}</dl>
        </Section>
      )}
      {data.why_it_matters && <Section title="Why it matters"><p>{data.why_it_matters}</p></Section>}
      <p className="sch-caveat-lite">Based on the abstract only. Read the paper for methods and results.</p>
    </div>
  );
}

function RelatedView({ data }) {
  const others = data.papers.filter((paper) => !paper.cited);
  return (
    <div className="sch-body">
      <div className="sch-paragraph">{data.paragraph}</div>
      <Section title={`References (${data.style.toUpperCase()})`}>
        <ol className="sch-refs">{data.references.map((reference) => <li key={reference}><Inline text={reference} /></li>)}</ol>
      </Section>
      {others.length > 0 && (
        <details className="sch-more">
          <summary>{others.length} more related paper{others.length === 1 ? '' : 's'} found, not cited</summary>
          <ul className="sch-list">{others.map((paper) => <li key={paper.title}><PaperRef paper={paper} /></li>)}</ul>
        </details>
      )}
      <Caveat text={data.note} />
    </div>
  );
}

const META = {
  novelty: { icon: Lightbulb, title: 'Novelty check', subtitle: (d) => `${d.papers_checked} papers compared` },
  learning_path: { icon: Route, title: 'Learning path', subtitle: (d) => `${d.topic} · ${d.count} papers` },
  explain: { icon: BookOpen, title: 'Paper explained', subtitle: (d) => `${d.level} level` },
  quiz: { icon: ListChecks, title: 'Quiz', subtitle: (d) => `${d.questions.length} questions` },
  related_work: { icon: FileText, title: 'Related work', subtitle: (d) => `${d.cited_papers.length} papers cited` },
};

function actions(data) {
  if (data.tool === 'related_work') {
    return (
      <>
        <CopyButton text={data.paragraph} label="Copy text" />
        <CopyButton text={data.references.join('\n').replace(/\*/g, '')} label="Copy references" />
      </>
    );
  }
  if (data.tool === 'explain') return <CopyButton text={`${data.one_line}\n\n${data.explanation}`} />;
  return null;
}

export default function ScholarResult({ data, onLevel, busy }) {
  const meta = META[data.tool];
  if (!meta) return <div className="message-text">{data.markdown}</div>;
  return (
    <div className="rv-card sch-card">
      <CardHeader icon={meta.icon} title={meta.title} subtitle={meta.subtitle(data)}>{actions(data)}</CardHeader>
      {data.tool === 'novelty' && <NoveltyView data={data} />}
      {data.tool === 'learning_path' && <PathView data={data} />}
      {data.tool === 'explain' && <ExplainView data={data} onLevel={onLevel} busy={busy} />}
      {data.tool === 'quiz' && <QuizView data={data} />}
      {data.tool === 'related_work' && <RelatedView data={data} />}
    </div>
  );
}

export function ScholarLoading({ modeId }) {
  const mode = getMode(modeId);
  return (
    <div className="rv-card sch-card sch-loading" role="status">
      <Loader2 size={16} className="sch-spin" />
      <div><strong>{mode.title ?? mode.label}</strong><small>Searching papers and reading abstracts. This usually takes 10 to 30 seconds.</small></div>
    </div>
  );
}
