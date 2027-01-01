"use client";

import Image from "next/image";
import { useState } from "react";

import { deviceFor, type View } from "@/lib/devices";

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
  const loading = eager ? "eager" : "lazy";
  if (product.image_url && !failed) {
    return (
      <img
        src={product.image_url} alt={decorative ? "" : product.title} loading={loading} referrerPolicy="no-referrer"
        onError={() => setFailed(true)} className={`size-full object-contain p-[9%] mix-blend-multiply ${className}`}
      />
    );
  }
  return (
    <Image
      src={deviceFor(product.id)[view]} sizes={sizes} loading={loading} fetchPriority={eager ? "high" : undefined}
      alt={decorative ? "" : `Illustration of a phone, not a photograph of ${product.title}`}
      className={`size-full ${view === "detail" ? "object-cover object-top" : "object-contain"} ${className}`}
    />
  );
}

export const ILLUSTRATION_NOTE = "Pictures are illustrations, not photographs of the listed phones.";
