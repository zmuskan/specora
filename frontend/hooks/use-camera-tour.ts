"use client";

import { useCallback, useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";

import { along, faded, framesAt, HOME, LAST, moveFile, settle, type Shape, STEPS, TILT_CROP, tiltFile, TILTS, travelled } from "@/lib/camera-path";

const WIDE = "(min-width: 40rem)";
const STILL = "(prefers-reduced-motion: reduce)";
const POINTER = "(hover: hover) and (pointer: fine)";
const matches = (query: string) => window.matchMedia(query).matches;
const smooth = (x: number) => { const t = Math.min(Math.max(x, 0), 1); return t * t * (3 - 2 * t); };
const ease = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2);

/** A copy of a picture that fades out at its edges, so the smaller of two blended frames shows no border. */
function soften(image: ImageBitmap, sheet: HTMLCanvasElement): HTMLCanvasElement {
  const width = 960, height = Math.round((width * image.height) / image.width);
  Object.assign(sheet, { width, height });
  const context = sheet.getContext("2d")!;
  context.drawImage(image, 0, 0, width, height);
  context.globalCompositeOperation = "destination-in";
  for (const [x, y] of [[width, 0], [0, height]] as const) {
    const fade = context.createLinearGradient(0, 0, x, y);
    for (const [stop, alpha] of [[0, 0], [0.16, 1], [0.84, 1], [1, 0]] as const) fade.addColorStop(stop, `rgb(0 0 0 / ${alpha})`);
    context.fillStyle = fade;
    context.fillRect(0, 0, width, height);
  }
  return sheet;
}

/**
 * Draws the camera's move and the chair's slight turn on one canvas above the still hero.
 * Nothing is fetched until someone points at the chair or asks to look closer.
 */
export function useCameraTour() {
  const root = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  /** The softened copy in use, kept until another frame needs one. */
  const soft = useRef<{ file: string; sheet: HTMLCanvasElement }>(null);
  const pictures = useRef(new Map<string, ImageBitmap>());
  const live = useRef({ at: 0, tilt: 0, aim: 0, frame: 0, shape: "wide" as Shape, move: null as null | { from: number; to: number; start: number; time: number } });
  const drag = useRef<null | { id: number; x: number; y: number; at: number; stop: number; held: boolean; last: number; when: number; speed: number }>(null);
  const asked = useRef(0);
  const [stop, setStop] = useState(0);
  const [touring, setTouring] = useState(false);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);

  const fetchPictures = useCallback((files: string[]) => Promise.all(files.map(async (file) => {
    if (pictures.current.has(file)) return;
    const answer = await fetch(file);
    if (!answer.ok) throw new Error(`${file}: ${answer.status}`);
    // Decoded once here, so drawing never waits for it.
    pictures.current.set(file, await createImageBitmap(await answer.blob()));
  })), []);

  const draw = useCallback(() => {
    const surface = canvas.current, section = root.current;
    const context = surface?.getContext("2d");
    if (!surface || !section || !context) return;
    const { at, tilt, shape } = live.current;
    const ratio = Math.min(window.devicePixelRatio || 1, 2, 1920 / Math.max(surface.clientWidth, 1));
    const [width, height] = [Math.round(surface.clientWidth * ratio), Math.round(surface.clientHeight * ratio)];
    if (surface.width !== width || surface.height !== height) Object.assign(surface, { width, height });
    context.clearRect(0, 0, width, height);
    const near = Math.min(at, HOME - at);
    section.style.setProperty("--closer", smooth(near / 0.35).toFixed(3));
    section.style.setProperty("--along", (along(at) / LAST).toFixed(4));
    let turned = false;
    if (at > 0 && at < HOME) {
      const distance = travelled(at);
      const exact = distance * STEPS;
      const placed = framesAt(shape, distance).filter((item) => pictures.current.has(moveFile(shape, item.frame)));
      // Until every frame is here, or without motion, show the nearest picture that is.
      if (!placed.length) {
        const stops = [0, 1, 2, 3].map((item) => item * STEPS).filter((frame) => pictures.current.has(moveFile(shape, frame)));
        const frame = stops.sort((a, b) => Math.abs(a - exact) - Math.abs(b - exact))[0];
        if (frame !== undefined) placed.push({ frame, x: 0, y: 0, scale: 1, opacity: 1 });
      }
      const show = smooth(faded(at));
      for (const [order, item] of placed.entries()) {
        context.globalAlpha = show * (order === 0 ? 1 : item.opacity);
        const file = moveFile(shape, item.frame);
        const image = pictures.current.get(file)!;
        // Soft edges give way to the whole picture as it takes over, so nothing jumps at the change.
        const blend = order > 0 && item.opacity <= 0.98;
        if (blend && soft.current?.file !== file) {
          soft.current = { file, sheet: soften(image, soft.current?.sheet ?? document.createElement("canvas")) };
        }
        const source = blend ? soft.current!.sheet : image;
        context.drawImage(source, item.x * width, item.y * height, item.scale * width, item.scale * height);
      }
    } else if (Math.abs(tilt) > 0.004) {
      const exact = ((tilt + 1) / 2) * (TILTS - 1);
      const index = Math.min(Math.floor(exact), TILTS - 2);
      const pair = [pictures.current.get(tiltFile(index)), pictures.current.get(tiltFile(index + 1))];
      if (pair[0] && pair[1]) {
        turned = true;
        const [left, right] = TILT_CROP;
        for (const [order, image] of pair.entries()) {
          context.globalAlpha = order === 0 ? 1 : exact - index;
          context.drawImage(image!, left * width, 0, (right - left) * width, height);
        }
      }
    }
    section.toggleAttribute("data-turned", turned);
  }, []);

  const wake = useCallback(() => {
    const now = live.current;
    if (now.frame) return;
    let before = performance.now();
    const step = (time: number) => {
      const gone = Math.min(time - before, 50);
      before = time;
      let busy = false;
      if (now.move) {
        const part = Math.min((time - now.move.start) / now.move.time, 1);
        now.at = now.move.from + (now.move.to - now.move.from) * ease(Math.max(part, 0));
        if (part < 1) busy = true;
        else {
          now.move = null;
          if (now.at >= HOME) now.at = 0;
        }
      }
      const gap = now.aim - now.tilt;
      if (Math.abs(gap) > 0.002) {
        now.tilt += gap * (1 - Math.exp(-gone / 160));
        busy = true;
      } else now.tilt = now.aim;
      draw();
      now.frame = busy ? requestAnimationFrame(step) : 0;
    };
    now.frame = requestAnimationFrame(step);
  }, [draw]);

  const load = useCallback(async () => {
    const shape: Shape = matches(WIDE) ? "wide" : "tall";
    live.current.shape = shape;
    const stops = [0, 1, 2, 3].map((item) => moveFile(shape, item * STEPS));
    const between = Array.from({ length: LAST * STEPS + 1 }, (_, frame) => moveFile(shape, frame));
    const needed = matches(STILL) ? stops : between;
    if (needed.every((file) => pictures.current.has(file))) return true;
    setLoading(true);
    try {
      await fetchPictures(stops);
      draw();
      await fetchPictures(needed);
      setFailed(false);
      return true;
    } catch {
      setFailed(true);
      return pictures.current.has(stops[1]!);
    } finally {
      setLoading(false);
      draw();
    }
  }, [draw, fetchPictures]);

  /** Moves to a stop. HOME, one past the last, returns to the whole chair. */
  const goTo = useCallback(async (to: number) => {
    const target = Math.min(Math.max(to, 0), HOME);
    const now = live.current;
    const arriving = target === HOME ? 0 : target;
    setTouring(arriving > 0);
    setStop(arriving);
    now.aim = 0;
    const turn = ++asked.current;
    const ready = arriving === 0 || (await load());
    // A later press, or a new drag, has taken over while the pictures were on their way.
    if (turn !== asked.current) return;
    if (!ready) {
      now.move = null;
      now.at = 0;
      setTouring(false);
      setStop(0);
      draw();
      return;
    }
    if (matches(STILL)) {
      now.move = null;
      now.at = arriving;
      now.tilt = 0;
      draw();
      return;
    }
    const distance = Math.abs(target - now.at);
    now.move = { from: now.at, to: target, start: performance.now(), time: 500 + 650 * Math.min(distance, 2) };
    wake();
  }, [draw, load, wake]);

  const pointer = {
    onPointerDown(event: ReactPointerEvent<HTMLElement>) {
      if (event.button !== 0 || (event.target as Element).closest("a, button, input, form")) return;
      const now = live.current;
      if (event.pointerType === "mouse") event.preventDefault();
      drag.current = { id: event.pointerId, x: event.clientX, y: event.clientY, at: now.at, stop, held: false, last: event.clientX, when: event.timeStamp, speed: 0 };
    },
    onPointerMove(event: ReactPointerEvent<HTMLElement>) {
      const held = drag.current, now = live.current;
      if (!held || held.id !== event.pointerId) return;
      const across = event.clientX - held.x;
      if (!held.held) {
        if (Math.abs(across) < 8 || Math.abs(across) < Math.abs(event.clientY - held.y)) return;
        held.held = true;
        asked.current += 1;
        now.move = null;
        now.aim = 0;
        event.currentTarget.setPointerCapture(event.pointerId);
        void load();
      }
      // Two fifths of the picture's width is one stop.
      const reach = Math.min(event.currentTarget.clientWidth * 0.4, 420);
      const time = Math.max(event.timeStamp - held.when, 1);
      held.speed = held.speed * 0.6 + (-(event.clientX - held.last) / reach / time) * 0.4;
      held.last = event.clientX;
      held.when = event.timeStamp;
      if (matches(STILL)) return;
      now.at = Math.min(Math.max(held.at - across / reach, 0), HOME);
      setTouring(now.at > 0.3 && now.at < HOME - 0.3);
      setStop(Math.round(along(now.at)));
      wake();
    },
    onPointerUp(event: ReactPointerEvent<HTMLElement>) {
      const held = drag.current;
      drag.current = null;
      if (!held?.held) return;
      const still = matches(STILL);
      const across = event.clientX - held.x;
      void goTo(still ? (Math.abs(across) > 40 ? held.stop - Math.sign(across) : held.stop) : settle(live.current.at, held.speed, held.stop));
    },
    onPointerCancel() {
      const held = drag.current;
      drag.current = null;
      if (held?.held) void goTo(held.stop);
    },
  };

  useEffect(() => {
    const section = root.current, now = live.current;
    if (!section) return;
    let asked = false;
    const turn = (event: PointerEvent) => {
      if (event.pointerType !== "mouse" || now.at > 0 || drag.current || !matches(POINTER) || matches(STILL) || !matches("(min-width: 64rem)")) return;
      if (!asked) {
        asked = true;
        fetchPictures(Array.from({ length: TILTS }, (_, frame) => tiltFile(frame))).then(wake, () => { /* The still picture stays. */ });
      }
      const box = section.getBoundingClientRect();
      now.aim = Math.min(Math.max(((event.clientX - box.left) / box.width - 0.5) * 1.6, -1), 1);
      wake();
    };
    const rest = () => { now.aim = 0; wake(); };
    const resize = new ResizeObserver(() => {
      const shape: Shape = matches(WIDE) ? "wide" : "tall";
      if (shape !== now.shape && now.at > 0) void load();
      else draw();
    });
    section.addEventListener("pointermove", turn);
    section.addEventListener("pointerleave", rest);
    resize.observe(section);
    return () => {
      section.removeEventListener("pointermove", turn);
      section.removeEventListener("pointerleave", rest);
      resize.disconnect();
      cancelAnimationFrame(now.frame);
      now.frame = 0;
    };
  }, [draw, fetchPictures, load, wake]);

  return { root, canvas, stop, touring, loading, failed, goTo, pointer };
}
