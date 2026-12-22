import { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { finePointer } from './motion.js';

const INTERACTIVE = 'a, button, select, summary, [role="button"], [role="option"]';

export default function Cursor({ enabled }) {
  const dot = useRef(null);
  const label = useRef(null);

  useEffect(() => {
    if (!enabled || !finePointer()) return undefined;
    const element = dot.current;
    gsap.set(element, { xPercent: -50, yPercent: -50, x: -100, y: -100 });
    const moveX = gsap.quickTo(element, 'x', { duration: 0.2, ease: 'power3' });
    const moveY = gsap.quickTo(element, 'y', { duration: 0.2, ease: 'power3' });
    document.documentElement.classList.add('has-cursor');

    const onMove = (event) => {
      moveX(event.clientX);
      moveY(event.clientY);
      const target = event.target instanceof Element ? event.target : null;
      const tagged = target?.closest('[data-cursor-text]');
      if (tagged) {
        label.current.textContent = tagged.dataset.cursorText;
        element.dataset.state = 'label';
      } else if (target?.closest(INTERACTIVE)) {
        element.dataset.state = 'hover';
      } else {
        element.dataset.state = 'idle';
      }
    };
    const onLeave = () => { element.dataset.state = 'hidden'; };
    window.addEventListener('pointermove', onMove);
    document.addEventListener('pointerleave', onLeave);
    return () => {
      window.removeEventListener('pointermove', onMove);
      document.removeEventListener('pointerleave', onLeave);
      document.documentElement.classList.remove('has-cursor');
    };
  }, [enabled]);

  if (!enabled) return null;
  return (
    <div className="cursor" ref={dot} data-state="hidden" aria-hidden="true">
      <span ref={label} />
    </div>
  );
}