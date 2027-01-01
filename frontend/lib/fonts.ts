import localFont from "next/font/local";

/** Interface text. */
const manrope = localFont({ src: "../assets/fonts/manrope.woff2", weight: "200 800", variable: "--font-manrope" });

/** Manrope keeps the rupee sign in a separate file. It comes first so no fallback font draws it. */
const rupee = localFont({
  src: "../assets/fonts/manrope-rupee.woff2",
  weight: "200 800",
  variable: "--font-rupee",
  adjustFontFallback: false,
  declarations: [{ prop: "unicode-range", value: "U+20B9" }],
});

/** Headlines and selected display moments only. */
const newsreader = localFont({
  src: [
    { path: "../assets/fonts/newsreader-display-normal.woff2", weight: "400", style: "normal" },
    { path: "../assets/fonts/newsreader-display-italic.woff2", weight: "400", style: "italic" },
  ],
  variable: "--font-newsreader",
  adjustFontFallback: "Times New Roman",
});

const serifRupee = localFont({
  src: [
    { path: "../assets/fonts/newsreader-rupee-normal.woff2", weight: "400", style: "normal" },
    { path: "../assets/fonts/newsreader-rupee-italic.woff2", weight: "400", style: "italic" },
  ],
  variable: "--font-serif-rupee",
  adjustFontFallback: false,
  preload: false,
  declarations: [{ prop: "unicode-range", value: "U+20B9" }],
});

export const fontVariables = `${serifRupee.variable} ${manrope.variable} ${rupee.variable} ${newsreader.variable}`;
