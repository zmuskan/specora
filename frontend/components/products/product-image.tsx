"use client";

import Image from "next/image";
import { useState } from "react";

import { DEVICE_SIZE, devicePicture, type View } from "@/lib/devices";
import { isIllustrated, type Pictured } from "@/lib/pictured";

type Props = {
  product: Pictured;
  /** Another picture of the same product, in place of its first. */
  src?: string;
  view?: View;
  sizes: string;
  /** Beside the product's own name the picture adds nothing to read out. */
  decorative?: boolean;
  eager?: boolean;
  className?: string;
};

/** The product's own picture. A sample phone has none, so it gets an illustration, named as one. */
export function ProductImage({ product, src, view = "back", sizes, decorative = false, eager = false, className = "" }: Props) {
  const [failed, setFailed] = useState<string | null>(null);
  const loading = eager ? "eager" : "lazy";
  const illustrated = isIllustrated(product);
  const picture = illustrated ? devicePicture(product, view) : (src ?? product.image_url);
  // The stage keeps its size and colour, so a picture that will not load leaves no broken icon.
  if (!picture || failed === picture) return <span className="flex size-full items-center justify-center p-3 text-center text-caption text-charcoal">{decorative ? "No picture" : `No picture of ${product.title}`}</span>;
  const shared = { src: picture, sizes, loading, fetchPriority: eager ? "high" : undefined, onError: () => setFailed(picture) } as const;
  if (illustrated) {
    return (
      <Image
        {...shared} {...DEVICE_SIZE} alt={decorative ? "" : `Illustration of a phone, not a photograph of ${product.title}`}
        className={`size-full ${view === "detail" ? "object-cover object-top" : "object-contain"} ${className}`}
      />
    );
  }
  // Catalogue pictures stand on white, which multiplying turns into the stage's own colour.
  return (
    <span className={`relative block size-full ${className}`}>
      <Image {...shared} fill alt={decorative ? "" : product.title} className="object-contain p-[8%] mix-blend-multiply" />
    </span>
  );
}
