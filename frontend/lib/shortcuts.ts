/** Ready-made searches. Each is an ordinary query, read by the same search as anything typed. */
export const SHORTCUTS = ["Under ₹25,000", "Best battery", "256GB with 5G", "Lightweight phones"];

export const queryHref = (text: string) => (text ? `/search?q=${encodeURIComponent(text)}` : "/search");
