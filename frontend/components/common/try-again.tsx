"use client";

import { useRouter } from "next/navigation";
import { startTransition, useTransition } from "react";

/** Asks the server for this page again. A link to the same address would show the failed copy. */
export function TryAgain({ reset }: { reset?: () => void }) {
  const router = useRouter();
  const [trying, startTrying] = useTransition();
  const again = () =>
    startTrying(() => {
      router.refresh();
      if (reset) startTransition(reset);
    });
  return <button type="button" className="button-primary" onClick={again} disabled={trying} aria-busy={trying}>{trying ? "Trying…" : "Try again"}</button>;
}
