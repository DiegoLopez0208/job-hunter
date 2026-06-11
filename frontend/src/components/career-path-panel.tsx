"use client";

import { Brain } from "@/components/icons/ai-icons";

interface CareerPathPanelProps {
  data: {
    next_step?: string[];
    roadmap?: string[];
    quick_wins?: string[];
    free_courses?: string[];
    niches?: string[];
    alerts?: string[];
    raw?: string;
  } | null;
}

export function CareerPathPanel({ data }: CareerPathPanelProps) {
  if (!data) return null;

  const hasContent = [
    data.next_step,
    data.roadmap,
    data.quick_wins,
    data.free_courses,
    data.niches,
    data.alerts,
  ].some((arr) => arr && arr.length > 0);

  if (!hasContent) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Brain size={18} glow />
        <span className="font-display text-base font-semibold tracking-wide uppercase">Career Path</span>
      </div>

      <div className="space-y-2.5">
        {data.next_step && data.next_step.length > 0 && (
          <div className="panel border-primary/30 hud-corners p-4">
            <span className="ops-label text-primary">
              Next Step This Week
            </span>
            {data.next_step.map((item, i) => (
              <p key={i} className="text-sm text-foreground mt-1">
                {item}
              </p>
            ))}
          </div>
        )}

        {data.roadmap && data.roadmap.length > 0 && (
          <div className="panel p-4">
            <span className="ops-label">
              Learning Roadmap
            </span>
            <ol className="mt-1 space-y-0.5">
              {data.roadmap.map((item, i) => (
                <li
                  key={i}
                  className="text-sm text-foreground/80"
                >{`${i + 1}. ${item}`}</li>
              ))}
            </ol>
          </div>
        )}

        {data.quick_wins && data.quick_wins.length > 0 && (
          <div className="panel p-4">
            <span className="ops-label">
              Quick Wins
            </span>
            <ul className="mt-1 space-y-0.5">
              {data.quick_wins.map((item, i) => (
                <li
                  key={i}
                  className="text-sm text-foreground/80 flex items-start gap-1.5"
                >
                  <span className="shrink-0">⚡</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {data.free_courses && data.free_courses.length > 0 && (
          <div className="panel p-4">
            <span className="ops-label">
              Free Courses
            </span>
            <ul className="mt-1 space-y-0.5">
              {data.free_courses.map((item, i) => (
                <li
                  key={i}
                  className="text-sm text-foreground/80 flex items-start gap-1.5"
                >
                  <span className="shrink-0">•</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {data.niches && data.niches.length > 0 && (
          <div className="panel p-4">
            <span className="ops-label">
              Market Niches
            </span>
            <ul className="mt-1 space-y-0.5">
              {data.niches.map((item, i) => (
                <li
                  key={i}
                  className="text-sm text-foreground/80 flex items-start gap-1.5"
                >
                  <span className="shrink-0">🎯</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {data.alerts && data.alerts.length > 0 && (
          <div className="panel border-amber-500/30 p-4">
            <span className="ops-label text-amber-400">
              Alerts
            </span>
            <ul className="mt-1 space-y-0.5">
              {data.alerts.map((item, i) => (
                <li
                  key={i}
                  className="text-sm text-foreground/70 flex items-start gap-1.5"
                >
                  <span className="shrink-0">⚠</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
