"use client";

import { cn } from "@/lib/utils";

interface IconProps {
  className?: string;
  glow?: boolean;
  size?: number;
}

function BaseIcon({ children, className, glow, size = 24, viewBox = "0 0 24 24" }: IconProps & { children: React.ReactNode; viewBox?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox={viewBox}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn(
        "shrink-0 transition-all duration-300",
        glow && "drop-shadow-[0_0_6px_var(--tw-shadow-color)] shadow-primary/50",
        className
      )}
      style={{ "--tw-shadow-color": "oklch(0.76 0.16 65 / 0.5)" } as React.CSSProperties}
    >
      {children}
    </svg>
  );
}

// ─── Neural Network (replaces Sparkles) ───
export function NeuralNetwork({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <circle cx="12" cy="6" r="1.5" className={cn("fill-primary", glow && "animate-pulse")} />
      <circle cx="7" cy="12" r="1.5" className={cn("fill-primary/80", glow && "animate-pulse")} style={{ animationDelay: "0.2s" }} />
      <circle cx="17" cy="12" r="1.5" className={cn("fill-primary/80", glow && "animate-pulse")} style={{ animationDelay: "0.4s" }} />
      <circle cx="12" cy="18" r="1.5" className={cn("fill-primary/60", glow && "animate-pulse")} style={{ animationDelay: "0.6s" }} />
      <line x1="12" y1="7.5" x2="7.8" y2="10.8" className="stroke-primary/60" strokeWidth="1" />
      <line x1="12" y1="7.5" x2="16.2" y2="10.8" className="stroke-primary/60" strokeWidth="1" />
      <line x1="7" y1="13.5" x2="11.2" y2="16.8" className="stroke-primary/40" strokeWidth="1" />
      <line x1="17" y1="13.5" x2="12.8" y2="16.8" className="stroke-primary/40" strokeWidth="1" />
      <line x1="8.5" y1="11.2" x2="15.5" y2="11.2" className="stroke-primary/30" strokeWidth="0.8" />
    </BaseIcon>
  );
}

// ─── Crosshair AI (replaces Target) ───
export function CrosshairAI({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <circle cx="12" cy="12" r="9" className="stroke-primary/20" strokeWidth="1" />
      <circle cx="12" cy="12" r="6" className="stroke-primary/30" strokeWidth="1" />
      <circle cx="12" cy="12" r="3" className="stroke-primary/50" strokeWidth="1" />
      <circle cx="12" cy="12" r="1.5" className={cn("fill-primary", glow && "animate-pulse")} />
      <line x1="12" y1="2" x2="12" y2="7" className="stroke-primary/50" strokeWidth="1" />
      <line x1="12" y1="17" x2="12" y2="22" className="stroke-primary/50" strokeWidth="1" />
      <line x1="2" y1="12" x2="7" y2="12" className="stroke-primary/50" strokeWidth="1" />
      <line x1="17" y1="12" x2="22" y2="12" className="stroke-primary/50" strokeWidth="1" />
    </BaseIcon>
  );
}

// ─── Neural Wand (replaces Wand2) ───
export function NeuralWand({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M4 2l3 3" className="stroke-primary/40" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M14 19l6 3" className="stroke-primary/70" strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="18" cy="2" r="1" className={cn("fill-primary/60", glow && "animate-pulse")} />
      <circle cx="7" cy="4" r="1" className={cn("fill-primary/40", glow && "animate-pulse")} style={{ animationDelay: "0.3s" }} />
      <circle cx="20" cy="8" r="1" className={cn("fill-primary/50", glow && "animate-pulse")} style={{ animationDelay: "0.15s" }} />
      <path d="M18 6c-1 2-2 0-1 3" className="stroke-primary/40" strokeWidth="1" />
      <rect x="8" y="12" width="9" height="7" rx="1.5" className={cn("stroke-primary", glow && "drop-shadow-[0_0_4px_var(--primary)]")} strokeWidth="1.5" fill="none" />
      <line x1="12.5" y1="14" x2="12.5" y2="17" className="stroke-primary/60" strokeWidth="1" />
      <line x1="10" y1="15.5" x2="15" y2="15.5" className="stroke-primary/60" strokeWidth="1" />
    </BaseIcon>
  );
}

// ─── SmartDoc (replaces FileText) ───
export function SmartDoc({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M6 2h8l6 6v14a1.5 1.5 0 01-1.5 1.5h-13A1.5 1.5 0 015 22V3.5A1.5 1.5 0 016.5 2z" className="stroke-primary/40" strokeWidth="1.5" fill="none" />
      <path d="M14 2v6h6" className="stroke-primary/30" strokeWidth="1.5" fill="none" />
      <line x1="9" y1="11" x2="13" y2="11" className="stroke-primary/60" strokeWidth="1" />
      <line x1="9" y1="14" x2="15" y2="14" className="stroke-primary/50" strokeWidth="1" />
      <line x1="9" y1="17" x2="12" y2="17" className="stroke-primary/40" strokeWidth="1" />
      <circle cx="15" cy="17" r="3" className={cn("stroke-primary", glow && "animate-pulse")} strokeWidth="1" fill="none" />
      <path d="M15 15.5v1.5l1 1" className="stroke-primary/60" strokeWidth="1" strokeLinecap="round" />
    </BaseIcon>
  );
}

// ─── Radar (replaces Search) ───
export function Radar({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <circle cx="12" cy="12" r="9" className="stroke-primary/15" strokeWidth="1" fill="none" />
      <circle cx="12" cy="12" r="6" className="stroke-primary/20" strokeWidth="1" fill="none" />
      <circle cx="12" cy="12" r="3" className="stroke-primary/30" strokeWidth="1" fill="none" />
      <path d="M12 3v18" className="stroke-primary/25" strokeWidth="0.8" />
      <path d="M3 12h18" className="stroke-primary/25" strokeWidth="0.8" />
      <path d="M12 12l-4-3" className={cn("stroke-primary", glow && "animate-pulse")} strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="8" cy="9" r="1.5" className="fill-primary" />
    </BaseIcon>
  );
}

// ─── Neural Upload (replaces Upload) ───
export function NeuralUpload({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M12 16V4" className={cn("stroke-primary", glow && "animate-pulse")} strokeWidth="2" strokeLinecap="round" />
      <path d="M8 8l4-4 4 4" className="stroke-primary" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M4 16v4h16v-4" className="stroke-primary/40" strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="19" cy="19" r="1" className="fill-primary/30" />
      <circle cx="5" cy="19" r="1" className="fill-primary/30" />
    </BaseIcon>
  );
}

// ─── AI Verified (replaces CheckCircle) ───
export function AIVerified({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <circle cx="12" cy="12" r="10" className={cn("stroke-primary", glow && "drop-shadow-[0_0_6px_var(--primary)]")} strokeWidth="1.5" fill="none" />
      <path d="M7 12l3 3 7-7" className={cn("stroke-primary", glow && "drop-shadow-[0_0_4px_var(--primary)]")} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </BaseIcon>
  );
}

// ─── Neural Loader (replaces Loader2) ───
export function NeuralLoader({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <circle cx="12" cy="4" r="1.2" className="fill-primary animate-pulse" />
      <circle cx="19" cy="8" r="1.2" className="fill-primary/80 animate-pulse" style={{ animationDelay: "0.15s" }} />
      <circle cx="20" cy="14" r="1.2" className="fill-primary/60 animate-pulse" style={{ animationDelay: "0.3s" }} />
      <circle cx="16" cy="20" r="1.2" className="fill-primary/50 animate-pulse" style={{ animationDelay: "0.45s" }} />
      <circle cx="8" cy="20" r="1.2" className="fill-primary/40 animate-pulse" style={{ animationDelay: "0.6s" }} />
      <circle cx="4" cy="14" r="1.2" className="fill-primary/30 animate-pulse" style={{ animationDelay: "0.75s" }} />
      <circle cx="5" cy="8" r="1.2" className="fill-primary/20 animate-pulse" style={{ animationDelay: "0.9s" }} />
    </BaseIcon>
  );
}

// ─── Alert AI (replaces AlertTriangle) ───
export function AlertAI({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M12 4L3 20h18L12 4z" className="stroke-destructive" strokeWidth="1.5" fill="none" />
      <path d="M12 10v4" className="stroke-destructive" strokeWidth="2" strokeLinecap="round" />
      <circle cx="12" cy="17" r="0.8" className="fill-destructive" />
    </BaseIcon>
  );
}

// ─── Spark (replaces Zap / premium indicator) ───
export function Spark({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M13 2L6 13h5l-2 9 8-12h-5l3-8z" className={cn("stroke-primary", glow && "drop-shadow-[0_0_8px_var(--primary)]")} strokeWidth="1.5" fill="none" strokeLinejoin="round" />
    </BaseIcon>
  );
}

// ─── Chip AI (hardware/technology) ───
export function ChipAI({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <rect x="4" y="4" width="16" height="16" rx="3" className={cn("stroke-primary", glow && "drop-shadow-[0_0_4px_var(--primary)]")} strokeWidth="1.5" fill="none" />
      <rect x="8" y="8" width="8" height="8" rx="1.5" className="stroke-primary/30" strokeWidth="1" fill="none" />
      <line x1="4" y1="10" x2="8" y2="10" className="stroke-primary/60" strokeWidth="1" />
      <line x1="4" y1="14" x2="8" y2="14" className="stroke-primary/60" strokeWidth="1" />
      <line x1="16" y1="10" x2="20" y2="10" className="stroke-primary/40" strokeWidth="1" />
      <line x1="16" y1="14" x2="20" y2="14" className="stroke-primary/40" strokeWidth="1" />
      <line x1="10" y1="4" x2="10" y2="8" className="stroke-primary/60" strokeWidth="1" />
      <line x1="14" y1="4" x2="14" y2="8" className="stroke-primary/60" strokeWidth="1" />
      <line x1="10" y1="16" x2="10" y2="20" className="stroke-primary/40" strokeWidth="1" />
      <line x1="14" y1="16" x2="14" y2="20" className="stroke-primary/40" strokeWidth="1" />
      <circle cx="12" cy="12" r="1" className={cn("fill-primary", glow && "animate-pulse")} />
    </BaseIcon>
  );
}

// ─── Brain (AI intelligence / coaching) ───
export function Brain({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M12 4c-2.5 0-4 1.5-4 3.5C8 9 9 10 11 11c-2 0-4 1.5-4 4s1.5 5 4 5c1.5 0 2.5-.5 3-1.5.5 1 1.5 1.5 3 1.5 2.5 0 4-2.5 4-5s-2-4-4-4c2-1 3-2 3-3.5C16 5.5 14.5 4 12 4z" className={cn("stroke-primary", glow && "drop-shadow-[0_0_8px_var(--primary)]")} strokeWidth="1.5" fill="none" />
      <path d="M9 12c-1 1-1 3 0 4" className="stroke-primary/40" strokeWidth="1" />
      <path d="M15 12c1 1 1 3 0 4" className="stroke-primary/40" strokeWidth="1" />
    </BaseIcon>
  );
}

// ─── Download AI (replaces Download) ───
export function DownloadAI({ className, glow, size }: IconProps) {
  return (
    <BaseIcon className={className} glow={glow} size={size}>
      <path d="M12 4v12" className={cn("stroke-primary", glow && "drop-shadow-[0_0_4px_var(--primary)]")} strokeWidth="2" strokeLinecap="round" />
      <path d="M7 12l5 5 5-5" className="stroke-primary" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M4 18v2h16v-2" className="stroke-primary/40" strokeWidth="1.5" strokeLinecap="round" />
    </BaseIcon>
  );
}
