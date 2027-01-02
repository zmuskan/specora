import Link from "next/link";

/** Set in the interface typeface, spaced wide, with one serif italic letter as the signature. */
export function Wordmark() {
  return (
    <Link href="/" aria-label="Specora" className="inline-flex min-h-11 items-center text-[1.0625rem] font-semibold leading-none tracking-[0.2em]">
      <span aria-hidden="true">SPEC<span className="mr-[0.1em] inline-block font-serif text-[1.42em] font-normal italic leading-[0.5] tracking-normal">o</span>RA</span>
    </Link>
  );
}
