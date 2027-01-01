import { getImageProps, type StaticImageData } from "next/image";

import tallPhone from "@/assets/cinema/tall-phone.webp";
import tallPlate from "@/assets/cinema/tall-plate.webp";
import widePhone from "@/assets/cinema/wide-phone.webp";
import widePlate from "@/assets/cinema/wide-plate.webp";
import { SearchField } from "@/components/search/search-field";
import { SearchShortcuts } from "@/components/search/search-shortcuts";

import { CameraTour } from "./camera-tour";
import styles from "./cinema.module.css";

/** One picture for wide screens and another, composed for it, for phones. The browser fetches only the one it needs. */
function Scene({ wide, tall, alt, className }: { wide: StaticImageData; tall: StaticImageData; alt: string; className: string }) {
  const common = { alt, sizes: "100vw", loading: "eager", fetchPriority: "high", quality: 90 } as const;
  const { props: { srcSet } } = getImageProps({ ...common, src: wide });
  const { props } = getImageProps({ ...common, src: tall });
  return (
    <picture>
      <source media="(min-width: 40rem)" srcSet={srcSet} sizes="100vw" width={wide.width} height={wide.height} />
      <img {...props} alt={alt} draggable={false} className={className} />
    </picture>
  );
}

export function Hero() {
  return (
    <CameraTour
      studio={<Scene wide={widePlate} tall={tallPlate} alt="" className={styles.layer!} />}
      scene={
        <>
          <p className={styles.type}><span>The right</span> <span>fit.</span></p>
          <Scene wide={widePhone} tall={tallPhone} alt="Illustration of an unbranded phone standing in a dark studio, seen from behind" className={`${styles.layer} ${styles.phone}`} />
        </>
      }
    >
      <p className="label text-porcelain/75">The smarter way to choose</p>
      <h1 className={styles.headline}>
        A phone that feels right. <em>A choice that makes sense.</em>
      </h1>
      <p className="mt-3 text-porcelain/80 max-sm:hidden">Tell us what matters. Explore the details. Find the phone that fits.</p>
      <div className="mt-5 text-ink sm:mt-6"><SearchField id="home-search" large tone="bright" /></div>
      <div className="on-dark mt-1.5"><SearchShortcuts /></div>
    </CameraTour>
  );
}
