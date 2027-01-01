"use client";

import { useState } from "react";

/** Shows a real product image or nothing. There is no stand-in drawing that could pass for one. */
export function ProductImage({ src, alt, className = "" }: { src: string | null; alt: string; className?: string }) {
  const [failed, setFailed] = useState(false);
  if (!src || failed) return null;
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
      className={`w-full bg-white object-contain ${className}`}
    />
  );
}
