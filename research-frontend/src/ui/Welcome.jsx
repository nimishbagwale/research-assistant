import { useRef } from 'react';
import ToolTiles from '../scholar/ToolTiles.jsx';
import Marquee from '../fx/Marquee.jsx';
import { useRise } from '../fx/motion.js';

const SOURCES = ['PubMed', 'Semantic Scholar', 'OpenAlex', 'arXiv', 'The open web', 'Novelty check', 'Learning paths', 'Quizzes', 'Related work'];

export default function Welcome({ started, title, onPick }) {
  const root = useRef(null);
  useRise(root, '[data-rise]', [started], { stagger: 0.09 });

  if (started) {
    return (
      <div className="session-head" ref={root}>
        <span className="eyebrow">Research session</span>
        <h1 data-rise>{title}</h1>
      </div>
    );
  }
  return (
    <div className="welcome" ref={root}>
      <span className="eyebrow" data-rise>Agentic research workspace</span>
      <h1 className="hero-title" data-rise>What are we<br />researching<i>.</i></h1>
      <p className="hero-sub" data-rise>
        Ask anything and get a cited answer, or use a tool built for papers: check an idea, plan your reading, understand a paper, test yourself, draft related work.
      </p>
      <div data-rise><ToolTiles onPick={onPick} /></div>
      <div data-rise><Marquee items={SOURCES} /></div>
    </div>
  );
}