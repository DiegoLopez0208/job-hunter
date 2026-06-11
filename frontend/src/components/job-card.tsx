"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { timeAgo, sourceColor } from "@/lib/time";
import { MapPin, ExternalLink, BookmarkPlus, BookmarkCheck, ChevronDown } from "lucide-react";

interface JobCardProps {
  job: {
    title: string;
    company: string;
    location: string;
    source: string;
    posting_date: string;
    freshness_score: number;
    url: string;
    requirements: string[];
    description?: string;
  };
  index: number;
  selected: boolean;
  onSelect: () => void;
  score?: number;
  onScore?: () => void;
  hasCV: boolean;
  onSave?: () => void;
  saved?: boolean;
}

export function JobCard({
  job,
  selected,
  onSelect,
  score,
  onScore,
  hasCV,
  onSave,
  saved,
}: JobCardProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      className={`bezel-outer cursor-pointer ${selected ? "bezel-apply" : ""}`}
      onClick={onSelect}
    >
      <div className="bezel-inner">
        <div className="flex items-center justify-between gap-3">
          <div className="min-w-0 flex-1">
            <p className="font-display text-sm font-semibold text-foreground tracking-wide">
              {job.title}
            </p>
            <p className="text-xs text-muted-foreground">{job.company}</p>
            <div className="ops-value flex items-center gap-2 mt-1.5 text-[11px] text-muted-foreground flex-wrap">
              <span className="flex items-center gap-1">
                <MapPin className="size-3" />
                {job.location}
              </span>
              <span className="text-border">/</span>
              <Badge
                variant="outline"
                className={`ops-value text-[10px] uppercase tracking-wider py-0 px-1.5 ${sourceColor(job.source)}`}
              >
                {job.source}
              </Badge>
              <span className="text-border">/</span>
              <span
                className={`led ${
                  job.freshness_score > 80
                    ? "led-green"
                    : job.freshness_score > 30
                      ? ""
                      : "led-dim"
                }`}
              />
              {job.posting_date && (
                <span>{timeAgo(job.posting_date)}</span>
              )}
            </div>
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            {score != null && score > 0 && (
              <div
                className={`${
                  score >= 70
                    ? "bg-primary text-primary-foreground"
                    : score >= 40
                      ? "bg-amber-500 text-black"
                      : "bg-destructive text-white"
                } ops-value text-xs font-bold px-2 py-0.5 rounded-sm`}
              >
                {score}%
              </div>
            )}
            {hasCV && (!score || score === 0) && job.description && onScore && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onScore();
                }}
                className="text-xs text-muted-foreground hover:text-primary px-2 py-1 border border-border rounded transition-colors"
              >
                Score
              </button>
            )}
            {onSave && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  if (!saved) onSave();
                }}
                title={saved ? "Saved to tracker" : "Save to tracker"}
                className={`transition-colors ${
                  saved
                    ? "text-primary cursor-default"
                    : "text-muted-foreground hover:text-primary"
                }`}
              >
                {saved ? (
                  <BookmarkCheck className="size-3.5" />
                ) : (
                  <BookmarkPlus className="size-3.5" />
                )}
              </button>
            )}
            {job.url && (
              <a
                href={job.url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                <ExternalLink className="size-3.5" />
              </a>
            )}
            {selected && (
              <Badge className="bg-primary text-primary-foreground text-xs py-0 px-1.5">
                Selected
              </Badge>
            )}
            {job.description && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  setExpanded(!expanded);
                }}
                title={expanded ? "Hide description" : "Show description"}
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                <ChevronDown
                  className={`size-3.5 transition-transform ${expanded ? "rotate-180" : ""}`}
                />
              </button>
            )}
          </div>
        </div>
        {expanded && job.description && (
          <div
            onClick={(e) => e.stopPropagation()}
            className="mt-3 pt-3 border-t border-border text-xs text-muted-foreground whitespace-pre-line max-h-56 overflow-y-auto leading-relaxed"
          >
            {job.description}
          </div>
        )}
      </div>
    </div>
  );
}
