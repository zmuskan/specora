"use client";

import Link from "next/link";
import { useEffect, useRef, type KeyboardEvent, type ReactNode } from "react";

import { ArrowIcon, BusyIcon, CloseIcon, FitIcon } from "@/components/common/icons";
import { useCameraTour } from "@/hooks/use-camera-tour";
import { HOME, LAST, STOPS, SUBJECT } from "@/lib/camera-path";

import styles from "./cinema.module.css";

const ROUND = "inline-flex size-11 shrink-0 items-center justify-center rounded-[2px] border border-white/30 transition-colors hover:border-white hover:bg-white/10";

/** The dark hero. Its chair can be explored by dragging, swiping, arrow keys or the buttons. */
export function CameraTour({ studio, scene, children }: { studio: ReactNode; scene: ReactNode; children: ReactNode }) {
  const { root, canvas, stop, touring, loading, failed, goTo, pointer } = useCameraTour();
  const opener = useRef<HTMLButtonElement>(null);
  const next = useRef<HTMLButtonElement>(null);
  const controls = useRef<HTMLDivElement>(null);
  const was = useRef(false);
  const pressed = useRef(false);
  const here = STOPS[stop]!;

  // The open button and the controls replace each other, so keyboard focus moves between them.
  // Opening it with a drag leaves focus alone.
  useEffect(() => {
    if (was.current === touring) return;
    was.current = touring;
    const lost = document.activeElement === document.body || controls.current?.contains(document.activeElement);
    if (touring ? pressed.current : lost) (touring ? next : opener).current?.focus({ preventScroll: true });
    pressed.current = false;
  }, [touring]);

  function keys(event: KeyboardEvent) {
    const to = { ArrowRight: stop + 1, ArrowLeft: stop - 1, Home: 0, End: LAST, Escape: 0 }[event.key];
    if (to === undefined || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    void goTo(to);
  }

  return (
    <div className={styles.room}>
      <section ref={root} data-dark-scene data-touring={touring || undefined} aria-label="Find what fits" className={`on-dark ${styles.cinema}`}>
        <div className={styles.art} {...pointer}>
          {studio}
          <div className={styles.stage}>
            {scene}
            <canvas ref={canvas} aria-hidden="true" className={styles.canvas} />
          </div>
        </div>
        <div className={styles.copy}>{children}</div>
        <div className={styles.open} inert={touring}>
          <button ref={opener} type="button" onClick={() => { pressed.current = true; void goTo(1); }} className="inline-flex min-h-11 items-center gap-2.5 rounded-[2px] border border-white/35 bg-studio/40 px-4 text-sm font-semibold transition-colors hover:border-white hover:bg-studio/70">
            <FitIcon /> Look closer
          </button>
          <p className="mt-2.5 text-caption text-porcelain/75" role="status">{failed ? "The close-ups didn’t load. Please try again." : <Link href={`/products/${SUBJECT}`} className="underline decoration-white/30 underline-offset-4 transition-colors hover:text-white hover:decoration-white">Leila leather armchair<span className="max-lg:hidden">, by Stone &amp; Beam</span></Link>}</p>
        </div>
        <div ref={controls} role="group" aria-label="Camera close-up" inert={!touring} onKeyDown={keys} className={styles.controls}>
          <div aria-live="polite" className="min-w-0">
            {touring && <><p className="font-serif text-2xl leading-tight tracking-[-0.01em]">{here.title}</p><p className="mt-0.5 text-sm text-porcelain/80">{failed ? "Some close-ups didn’t load. Try again in a moment." : here.note}</p><p className="mt-1 text-caption text-porcelain/75">A render of its 3D model, not a photograph.</p></>}
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" aria-label="Move back" onClick={() => void goTo(stop - 1)} className={ROUND}><ArrowIcon className="size-5 rotate-180" /></button>
            <ol className={styles.steps}>
              {STOPS.map((item, index) => (
                <li key={item.name}>
                  <button type="button" aria-label={item.title} aria-current={index === stop ? "step" : undefined} onClick={() => void goTo(index)}>{item.name}</button>
                </li>
              ))}
            </ol>
            <button ref={next} type="button" aria-label={stop === LAST ? "Return to the whole chair" : "Move closer"} aria-busy={loading} onClick={() => void goTo(stop === LAST ? HOME : stop + 1)} className={ROUND}>
              {loading ? <BusyIcon /> : <ArrowIcon />}
            </button>
            <button type="button" onClick={() => void goTo(0)} aria-label="Close the close-up" className={ROUND}><CloseIcon /></button>
          </div>
        </div>
      </section>
    </div>
  );
}
