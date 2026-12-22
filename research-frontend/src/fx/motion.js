import { useEffect, useLayoutEffect } from 'react';
import gsap from 'gsap';

export const motionOn = () => document.documentElement.dataset.motion !== 'reduced';

export const finePointer = () => window.matchMedia('(hover: hover) and (pointer: fine)').matches;

export function rise(targets, { y = 22, stagger = 0.07, duration = 0.7, delay = 0 } = {}) {
  const items = gsap.utils.toArray(targets);
  if (!items.length || !motionOn()) return null;
  return gsap.fromTo(
    items,
    { y, opacity: 0 },
    { y: 0, opacity: 1, duration, stagger, delay, ease: 'power3.out', clearProps: 'transform,opacity' },
  );
}

export function useRise(ref, selector, deps = [], options) {
  useLayoutEffect(() => {
    const root = ref.current;
    if (!root) return undefined;
    const context = gsap.context(() => rise(root.querySelectorAll(selector), options), root);
    return () => context.revert();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

export function useMagnetic(ref, strength = 0.32) {
  useEffect(() => {
    const element = ref.current;
    if (!element || !finePointer()) return undefined;
    const moveX = gsap.quickTo(element, 'x', { duration: 0.5, ease: 'power3' });
    const moveY = gsap.quickTo(element, 'y', { duration: 0.5, ease: 'power3' });
    const onMove = (event) => {
      if (!motionOn()) return;
      const box = element.getBoundingClientRect();
      moveX((event.clientX - (box.left + box.width / 2)) * strength);
      moveY((event.clientY - (box.top + box.height / 2)) * strength);
    };
    const onLeave = () => { moveX(0); moveY(0); };
    element.addEventListener('pointermove', onMove);
    element.addEventListener('pointerleave', onLeave);
    return () => {
      element.removeEventListener('pointermove', onMove);
      element.removeEventListener('pointerleave', onLeave);
      gsap.set(element, { x: 0, y: 0 });
    };
  }, [ref, strength]);
}