"use client";

import { useEffect, useRef, type ReactNode } from "react";

import { CloseIcon } from "./icons";

type Props = { open: boolean; onClose: () => void; side: "left" | "right"; label: string; children: ReactNode; footer?: ReactNode };

/** A modal panel from the edge of the screen. The browser handles focus, Escape and the backdrop. */
export function Drawer({ open, onClose, side, label, children, footer }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) element.showModal();
    if (!open && element.open) element.close();
  }, [open]);
  return (
    <dialog
      ref={dialog} aria-label={label} onClose={onClose}
      onClick={(event) => event.target === event.currentTarget && onClose()}
      className={`drawer w-[min(25rem,calc(100vw-2.5rem))] ${side === "left" ? "drawer-left" : "drawer-right"}`}
    >
      <div className="flex h-full flex-col">
        <div className="flex items-center justify-between border-b border-hairline py-2 pl-5 pr-2">
          <p className="label">{label}</p>
          <button type="button" aria-label={`Close ${label.toLowerCase()}`} onClick={onClose} className="inline-flex size-11 items-center justify-center hover:text-forest"><CloseIcon /></button>
        </div>
        <div className="flex-1 overflow-y-auto overscroll-contain px-5 py-6">{children}</div>
        {footer && <div className="border-t border-hairline p-4">{footer}</div>}
      </div>
    </dialog>
  );
}
