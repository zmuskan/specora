import type { ReactNode } from "react";

/** One thin line weight for every icon. They are decoration; the control carries the name. */
function Icon({ children, className = "size-5" }: { children: ReactNode; className?: string }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.4" className={`shrink-0 ${className}`}>
      {children}
    </svg>
  );
}

type Props = { className?: string };
export const SearchIcon = (props: Props) => <Icon {...props}><circle cx="8.75" cy="8.75" r="5.5" /><path d="m12.9 12.9 4.1 4.1" /></Icon>;
export const CloseIcon = (props: Props) => <Icon {...props}><path d="m5 5 10 10M15 5 5 15" /></Icon>;
export const MenuIcon = (props: Props) => <Icon {...props}><path d="M2.5 7h15M2.5 13h15" /></Icon>;
export const ArrowIcon = (props: Props) => <Icon {...props}><path d="M3 10h13.5M11.5 5l5 5-5 5" /></Icon>;
export const ChevronIcon = (props: Props) => <Icon {...props}><path d="m5.5 8 4.5 4.5L14.5 8" /></Icon>;
export const PlusIcon = (props: Props) => <Icon {...props}><path d="M10 4.5v11M4.5 10h11" /></Icon>;
export const MinusIcon = (props: Props) => <Icon {...props}><path d="M4.5 10h11" /></Icon>;
/** Turns while a request is on its way. */
export const BusyIcon = ({ className = "size-5" }: Props) => <Icon className={`animate-spin ${className}`}><path d="M10 3.5a6.5 6.5 0 1 1-6.5 6.5" /></Icon>;
/** The signature in miniature. The centre fills when the product is chosen. */
export const FitIcon = ({ className = "size-4", on = false }: Props & { on?: boolean }) => (
  <Icon className={className}>
    <path d="M3 7V3h4M13 3h4v4M17 13v4h-4M7 17H3v-4" />
    <rect x="7" y="7" width="6" height="6" fill="currentColor" stroke="none" className={`origin-center transition-[scale,opacity] duration-300 [transform-box:fill-box] ${on ? "" : "scale-0 opacity-0"}`} />
  </Icon>
);
