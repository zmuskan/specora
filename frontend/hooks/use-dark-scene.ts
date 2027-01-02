"use client";

import { useEffect, useState } from "react";

type Scene = "top" | "over" | "none";

/** Whether the header is at the top of the home page's dark picture, further down it, or past it. */
export function useDarkScene(present: boolean): Scene {
  const [scene, setScene] = useState<Scene>("top");
  useEffect(() => {
    if (!present) return;
    const look = () => {
      const picture = document.querySelector("[data-dark-scene]")?.getBoundingClientRect();
      setScene(!picture || picture.bottom < 72 ? "none" : picture.top < -8 ? "over" : "top");
    };
    look();
    window.addEventListener("scroll", look, { passive: true });
    window.addEventListener("resize", look);
    return () => {
      window.removeEventListener("scroll", look);
      window.removeEventListener("resize", look);
    };
  }, [present]);
  return present ? scene : "none";
}
