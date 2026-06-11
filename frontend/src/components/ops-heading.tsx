"use client";

import type { ReactNode } from "react";

interface OpsHeadingProps {
  index: string;
  title: string;
  icon?: ReactNode;
  actions?: ReactNode;
  status?: string;
}

/** Module header: mono index + display title over a hairline rule. */
export function OpsHeading({ index, title, icon, actions, status }: OpsHeadingProps) {
  return (
    <div className="space-y-2">
      <div className="flex items-end justify-between gap-3">
        <div className="flex items-baseline gap-3 min-w-0">
          <span className="ops-value text-[11px] text-primary/70">{index}</span>
          <h3 className="font-display text-lg font-semibold tracking-wide uppercase flex items-center gap-2 truncate">
            {icon}
            {title}
          </h3>
          {status && <span className="ops-label hidden sm:inline text-primary/60">{status}</span>}
        </div>
        {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
      </div>
      <div className="h-px w-full bg-gradient-to-r from-primary/50 via-border to-transparent" />
    </div>
  );
}
