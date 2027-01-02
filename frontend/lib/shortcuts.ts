/** Ready-made searches. Each is an ordinary query, read by the same search as anything typed. */
export const SHORTCUTS = ["Bluetooth speakers", "Coffee machine for a small kitchen", "Desk under 120 cm wide", "Warm LED bulbs"];

export const queryHref = (text: string) => (text ? `/search?q=${encodeURIComponent(text)}` : "/search");
