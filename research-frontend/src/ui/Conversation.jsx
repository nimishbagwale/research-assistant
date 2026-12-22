import { useRef } from 'react';
import { Sparkles } from 'lucide-react';
import AnswerView from '../ResultViews.jsx';
import ScholarResult, { ScholarLoading } from '../scholar/ScholarResult.jsx';
import { useRise } from '../fx/motion.js';

function Body({ message, running, onLevel }) {
  if (message.isError) return <div className="turn-error" role="alert">{message.text}</div>;
  if (message.scholarPending) return <ScholarLoading modeId={message.scholarPending} />;
  if (message.scholar) return <ScholarResult data={message.scholar} busy={running} onLevel={(level) => onLevel(message, level)} />;
  if (message.sender === 'agent' && message.isReport) return <AnswerView text={message.text} isStreaming={message.isStreaming} />;
  return <div className="message-text">{message.text || (running ? <span className="typing"><i /><i /><i /></span> : '')}</div>;
}

export default function Conversation({ messages, running, timestamps, onLevel }) {
  const list = useRef(null);
  useRise(list, '.turn:last-child', [messages.length], { y: 18, duration: 0.6 });
  return (
    <div className={`turns ${timestamps ? '' : 'no-time'}`} ref={list}>
      {messages.map((message) => (
        <article className={`turn ${message.sender}`} key={message.id}>
          <div className="turn-label">
            {message.sender === 'user' ? 'You' : <><Sparkles size={13} /> Research Desk</>}
            {message.time && <span className="turn-time">{message.time}</span>}
          </div>
          {message.sender === 'user'
            ? <h2 className="turn-question">{message.text}</h2>
            : <Body message={message} running={running} onLevel={onLevel} />}
        </article>
      ))}
    </div>
  );
}