import Link from "next/link";

import { MessagePanel } from "@/components/common/message-panel";

export default function NotFound() {
  return (
    <div className="page pt-12">
      <MessagePanel title="We can't find that page" actions={<Link href="/search" className="button-primary">See everything</Link>}>
        The product may have left the catalogue, or the link may be mistyped.
      </MessagePanel>
    </div>
  );
}
