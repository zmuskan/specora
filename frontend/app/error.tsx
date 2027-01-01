"use client";

import { MessagePanel } from "@/components/common/message-panel";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <div className="page py-10">
      <MessagePanel title="This page didn't load" actions={<button type="button" onClick={reset} className="button-primary">Try again</button>}>
        The shop may be temporarily unavailable.
      </MessagePanel>
    </div>
  );
}
