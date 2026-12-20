import { useState } from 'react';
import { RotateCcw, ChevronLeft, ChevronRight } from 'lucide-react';
import { PaperRef } from './parts.jsx';

function Questions({ questions }) {
  const [answers, setAnswers] = useState({});
  const answered = Object.keys(answers).length;
  const score = questions.filter((question, index) => answers[index] === question.answer_index).length;

  return (
    <div className="sch-quiz">
      {questions.map((question, index) => {
        const chosen = answers[index];
        const done = chosen !== undefined;
        return (
          <fieldset className="sch-question" key={index}>
            <legend><span>{index + 1}</span>{question.question}</legend>
            <div className="sch-options">
              {question.options.map((option, optionIndex) => {
                let state = '';
                if (done && optionIndex === question.answer_index) state = 'correct';
                else if (done && optionIndex === chosen) state = 'wrong';
                else if (done) state = 'dim';
                return (
                  <button
                    type="button"
                    key={optionIndex}
                    className={`sch-option ${state}`}
                    disabled={done}
                    onClick={() => setAnswers((current) => ({ ...current, [index]: optionIndex }))}
                  >
                    {option}
                  </button>
                );
              })}
            </div>
            {done && (
              <p className={`sch-feedback ${chosen === question.answer_index ? 'good' : 'bad'}`}>
                <strong>{chosen === question.answer_index ? 'Correct.' : 'Not quite.'}</strong> {question.explanation}
              </p>
            )}
          </fieldset>
        );
      })}
      {answered === questions.length && (
        <div className="sch-score">
          <strong>You got {score} of {questions.length}</strong>
          <button type="button" className="rv-ghost" onClick={() => setAnswers({})}><RotateCcw size={13} /> Try again</button>
        </div>
      )}
    </div>
  );
}

function Flashcards({ cards }) {
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  if (!cards.length) return <p className="sch-empty">No flashcards were generated for this paper.</p>;
  const card = cards[index];
  const go = (step) => {
    setFlipped(false);
    setIndex((current) => (current + step + cards.length) % cards.length);
  };
  return (
    <div className="sch-flash">
      <button type="button" className={`sch-card-face ${flipped ? 'back' : 'front'}`} onClick={() => setFlipped((value) => !value)}>
        <small>{flipped ? 'Answer' : 'Question'}</small>
        <span>{flipped ? card.back : card.front}</span>
        <em>{flipped ? 'Click to see the question' : 'Click to reveal the answer'}</em>
      </button>
      <div className="sch-flash-nav">
        <button type="button" className="rv-ghost" onClick={() => go(-1)} aria-label="Previous card"><ChevronLeft size={15} /></button>
        <span>{index + 1} / {cards.length}</span>
        <button type="button" className="rv-ghost" onClick={() => go(1)} aria-label="Next card"><ChevronRight size={15} /></button>
      </div>
    </div>
  );
}

export default function QuizView({ data }) {
  const [tab, setTab] = useState('quiz');
  return (
    <div className="sch-body">
      <PaperRef paper={data.paper} />
      <div className="sch-tabs" role="tablist">
        <button type="button" role="tab" aria-selected={tab === 'quiz'} className={tab === 'quiz' ? 'active' : ''} onClick={() => setTab('quiz')}>Quiz ({data.questions.length})</button>
        <button type="button" role="tab" aria-selected={tab === 'cards'} className={tab === 'cards' ? 'active' : ''} onClick={() => setTab('cards')}>Flashcards ({data.flashcards.length})</button>
      </div>
      {tab === 'quiz' ? <Questions questions={data.questions} /> : <Flashcards cards={data.flashcards} />}
      <p className="sch-caveat-lite">Questions come from the paper's abstract, so they cover the main idea, not the full text.</p>
    </div>
  );
}
