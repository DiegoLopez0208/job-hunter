"use client";

import { Brain } from "@/components/icons/ai-icons";
import { Badge } from "@/components/ui/badge";

interface MissingSkill {
  skill: string;
  severity: "critical" | "important" | "nice_to_have";
}

interface SkillGapData {
  match_percentage: number;
  matched_skills: string[];
  missing_skills: MissingSkill[];
  top_gaps?: string[];
  quick_wins?: string[];
  market_insight?: string;
}

interface SkillGapGridProps {
  data: SkillGapData | null;
}

function severityBadge(severity: string) {
  switch (severity) {
    case "critical":
      return "border-destructive/30 text-destructive";
    case "important":
      return "border-amber-500/30 text-amber-400";
    case "nice_to_have":
      return "border-muted-foreground/30 text-muted-foreground";
    default:
      return "border-border text-muted-foreground";
  }
}

function severityLabel(severity: string) {
  switch (severity) {
    case "critical":
      return "Critical";
    case "important":
      return "Important";
    case "nice_to_have":
      return "Nice to Have";
    default:
      return severity;
  }
}

export function SkillGapGrid({ data }: SkillGapGridProps) {
  if (!data) {
    return (
      <div className="space-y-3">
        <div className="flex items-center gap-2">
          <Brain size={18} glow />
          <span className="font-display text-base font-semibold tracking-wide uppercase">Skill Gap Analysis</span>
        </div>
        <div className="panel p-6 text-center">
          <p className="text-sm text-muted-foreground">
            No skill gap data available
          </p>
        </div>
      </div>
    );
  }

  const {
    match_percentage,
    matched_skills,
    missing_skills,
    top_gaps,
    quick_wins,
    market_insight,
  } = data;

  const matchColor =
    match_percentage >= 70
      ? "text-primary bg-primary/10 border-primary/30"
      : match_percentage >= 40
        ? "text-amber-400 bg-amber-500/10 border-amber-500/30"
        : "text-destructive bg-destructive/10 border-destructive/30";

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Brain size={18} glow />
        <span className="font-display text-base font-semibold tracking-wide uppercase">Skill Gap Analysis</span>
        <Badge variant="outline" className={matchColor}>
          {match_percentage}%
        </Badge>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="panel p-4">
          <div className="flex items-center gap-2 mb-3">
            <span className="size-2 rounded-full bg-primary" />
            <span className="text-sm font-medium">
              Matched Skills ({matched_skills.length})
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {matched_skills.length === 0 ? (
              <p className="text-sm text-muted-foreground">None found</p>
            ) : (
              matched_skills.map((skill, i) => (
                <Badge
                  key={i}
                  variant="outline"
                  className="text-xs border-primary/30 text-primary"
                >
                  {skill}
                </Badge>
              ))
            )}
          </div>
        </div>

        <div className="panel p-4">
          <div className="flex items-center gap-2 mb-3">
            <span className="size-2 rounded-full bg-destructive" />
            <span className="text-sm font-medium">
              Missing Skills ({missing_skills.length})
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {missing_skills.length === 0 ? (
              <p className="text-sm text-muted-foreground">No gaps</p>
            ) : (
              missing_skills.map((s, i) => (
                <Badge
                  key={i}
                  variant="outline"
                  className={`text-xs ${severityBadge(s.severity)}`}
                >
                  {s.skill}
                </Badge>
              ))
            )}
          </div>
        </div>
      </div>

      {(top_gaps || quick_wins || market_insight) && (
        <div className="grid gap-4 md:grid-cols-2">
          {top_gaps && top_gaps.length > 0 && (
            <div className="panel p-4">
              <span className="text-sm font-medium block mb-3">Top Gaps</span>
              <ul className="space-y-1.5">
                {top_gaps.map((gap, i) => (
                  <li
                    key={i}
                    className="text-sm text-muted-foreground flex items-start gap-2"
                  >
                    <span className="text-destructive shrink-0 mt-0.5">
                      &#9656;
                    </span>
                    {gap}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {quick_wins && quick_wins.length > 0 && (
            <div className="panel p-4">
              <span className="text-sm font-medium block mb-3">Quick Wins</span>
              <ul className="space-y-1.5">
                {quick_wins.map((win, i) => (
                  <li
                    key={i}
                    className="text-sm text-muted-foreground flex items-start gap-2"
                  >
                    <span className="text-emerald-400 shrink-0 mt-0.5">
                      &#9656;
                    </span>
                    {win}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {market_insight && (
            <div className="panel p-4 md:col-span-2">
              <span className="text-sm font-medium block mb-2">
                Market Insight
              </span>
              <p className="text-sm text-muted-foreground leading-relaxed">
                {market_insight}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
