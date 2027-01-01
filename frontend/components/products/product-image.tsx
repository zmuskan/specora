"use client";

import Image from "next/image";
import { useState } from "react";

import { DEVICE_SIZE, devicePicture, type View } from "@/lib/devices";

type Props = {
  product: { id: string; title: string; image_url?: string | null };
  view?: View;
  sizes: string;
  /** Beside the product's own name the picture adds nothing to read out. */
  decorative?: boolean;
  eager?: boolean;
  className?: string;
};

/** The product's own picture when the catalogue has one. Otherwise an illustration, named as one. */
export function ProductImage({ product, view = "back", sizes, decorative = false, eager = false, className = "" }: Props) {
  const [failed, setFailed] = useState(false);
  const [missing, setMissing] = useState(false);
  const loading = eager ? "eager" : "lazy";
  if (product.image_url && !failed) {
    return (
      <img
        src={product.image_url} alt={decorative ? "" : product.title} loading={loading} referrerPolicy="no-referrer"
        onError={() => setFailed(true)} className={`size-full object-contain p-[9%] mix-blend-multiply ${className}`}
      />
    );
  }
  // The stage keeps its size and colour, so a picture that will not load leaves no broken icon.
  if (missing) return <span className={`flex size-full items-center justify-center p-2 text-center text-caption text-charcoal ${decorative ? "sr-only" : ""}`}>No picture of {product.title}</span>;
  return (
    <Image
      src={devicePicture(product, view)} {...DEVICE_SIZE} sizes={sizes} loading={loading} fetchPriority={eager ? "high" : undefined} onError={() => setMissing(true)}
      alt={decorative ? "" : `Illustration of a phone, not a photograph of ${product.title}`}
      className={`size-full ${view === "detail" ? "object-cover object-top" : "object-contain"} ${className}`}
    />
  );
}

export const ILLUSTRATION_NOTE = "Pictures are illustrations, not photographs of the listed phones.";
