"use client";

import { MessagePanel } from "@/components/common/message-panel";
import { TryAgain } from "@/components/common/try-again";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <div className="page pt-12">
      <MessagePanel title="This page didn't load" actions={<TryAgain reset={reset} />}>
        The shop may be temporarily unavailable.
      </MessagePanel>
    </div>
  );
}
