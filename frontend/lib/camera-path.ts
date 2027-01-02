import path from "@/assets/cinema/path.json";

export type Shape = keyof typeof path;

/** Frames between one stop and the next. The renders in assets/source/render_cinema.py use the same numbers. */
export const STEPS = 5;
export const TILTS = 13;
/** The slice of the wide picture that the tilt frames cover. */
export const TILT_CROP = [0.38, 0.95] as const;

/** The chair in the picture, which is in the catalogue. Its 3D model is from Amazon Berkeley Objects, CC BY 4.0. */
export const SUBJECT = "B07P5LMG21";

export const STOPS = [
  { name: "Chair", title: "The whole chair", note: "Drag, swipe or use the arrows to move closer." },
  { name: "Back", title: "The back", note: "Two rows of buttons, pulled deep into the leather." },
  { name: "Folds", title: "The folds", note: "Each button gathers the leather around it." },
  { name: "Grain", title: "The grain", note: "Up close, the surface is never one colour." },
] as const;
export const LAST = STOPS.length - 1;
/** Moving on from the last stop brings the camera back to the whole chair. */
export const HOME = LAST + 1;

/** The tour runs out along the camera's path and then back, so this turns tour progress into a distance along it. */
export const along = (at: number) => (at <= LAST ? Math.max(at, 0) : Math.max((HOME - at) * LAST, 0));

/** The first moments of the tour only fade the lettering away, over a chair that has not moved yet. */
const PAUSE = 0.12;
export const travelled = (at: number) => {
  const distance = along(at);
  return distance >= 1 ? distance : Math.max(distance - PAUSE, 0) / (1 - PAUSE);
};
/** How far that fade has got, from 0 to 1. */
export const faded = (at: number) => Math.min(along(at) / PAUSE, 1);

/** Where a swipe lets go: the nearest stop, or the next one if it was quick. */
export function settle(at: number, speed: number, from: number): number {
  const nearest = Math.round(at);
  const next = Math.abs(speed) > 0.0012 && nearest === from ? from + Math.sign(speed) : nearest;
  return Math.min(Math.max(next, 0), HOME);
}

export type Placed = { frame: number; x: number; y: number; scale: number; opacity: number };

/**
 * The two rendered frames around a point on the path, each scaled and shifted so its button lands in the same place.
 * That keeps the move smooth with few pictures. Positions are fractions of the picture.
 */
export function framesAt(shape: Shape, distance: number): Placed[] {
  const frames = path[shape];
  const exact = Math.min(distance * STEPS, frames.length - 1);
  const index = Math.min(Math.floor(exact), frames.length - 2);
  const part = exact - index;
  const [a, b] = [frames[index]!, frames[index + 1]!];
  const scale = a.scale * (b.scale / a.scale) ** part;
  const [x, y] = [a.x + (b.x - a.x) * part, a.y + (b.y - a.y) * part];
  const place = (frame: number, own: typeof a, opacity: number): Placed => {
    const size = scale / own.scale;
    return { frame, scale: size, x: x - own.x * size, y: y - own.y * size, opacity };
  };
  return part === 0 ? [place(index, a, 1)] : part === 1 ? [place(index + 1, b, 1)] : [place(index, a, 1), place(index + 1, b, part)];
}

const two = (value: number) => String(value).padStart(2, "0");
export const moveFile = (shape: Shape, frame: number) => `/cinema/${shape}/move-${two(frame)}.webp`;
export const tiltFile = (frame: number) => `/cinema/wide/tilt-${two(frame)}.webp`;
