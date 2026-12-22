import { useLayoutEffect, useRef } from 'react';
import gsap from 'gsap';

export default function Intro({ onDone }) {
  const root = useRef(null);
  const counter = useRef(null);

  useLayoutEffect(() => {
    const context = gsap.context(() => {
      const progress = { value: 0 };
      gsap.timeline({ onComplete: onDone })
        .from('.intro-word', { yPercent: 115, duration: 0.8, ease: 'power4.out', stagger: 0.07 })
        .to(progress, {
          value: 100,
          duration: 1.15,
          ease: 'power2.inOut',
          onUpdate: () => { counter.current.textContent = String(Math.round(progress.value)).padStart(3, '0'); },
        }, 0)
        .to('.intro-bar', { scaleX: 1, duration: 1.15, ease: 'power2.inOut' }, 0)
        .to(root.current, { yPercent: -100, duration: 0.85, ease: 'power4.inOut' }, '+=0.1');
    }, root);
    return () => context.revert();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="intro lcd" ref={root} role="presentation">
      <button type="button" className="intro-skip" onClick={onDone}>Skip</button>
      <div className="intro-title" aria-label="Research Assistant">
        <span className="intro-line"><span className="intro-word">Research</span></span>
        <span className="intro-line"><span className="intro-word">Assistant<i>.</i></span></span>
      </div>
      <div className="intro-foot">
        <span>Papers, web and ideas</span>
        <span ref={counter} className="intro-count">000</span>
      </div>
      <div className="intro-bar" />
    </div>
  );
}