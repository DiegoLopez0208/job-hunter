"use client";

import { useState } from "react";
import { Spark } from "@/components/icons/ai-icons";
import { Badge } from "@/components/ui/badge";
import { ChevronDown } from "lucide-react";
import { categoryColor } from "@/lib/time";
import { cn } from "@/lib/utils";

interface InterviewQuestion {
  category: "technical" | "behavioral" | "culture_fit";
  question: string;
  model_answer: string;
}

interface InterviewCardProps {
  questions: InterviewQuestion[];
}

export function InterviewCard({ questions }: InterviewCardProps) {
  const [expanded, setExpanded] = useState<number | null>(null);

  const toggle = (index: number) => {
    setExpanded((prev) => (prev === index ? null : index));
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Spark size={18} glow />
        <span className="font-display text-base font-semibold tracking-wide uppercase">Interview Prep</span>
        <Badge variant="secondary" className="ml-1">
          {questions.length}
        </Badge>
      </div>

      <div className="space-y-2">
        {questions.map((q, i) => (
          <div
            key={i}
            className="bg-card/50 border border-border rounded-lg overflow-hidden"
          >
            <button
              onClick={() => toggle(i)}
              className="w-full flex items-center gap-3 p-3 text-left hover:bg-muted/30 transition-colors"
            >
              <Badge
                variant="outline"
                className={cn("shrink-0 text-xs", categoryColor(q.category))}
              >
                {q.category === "culture_fit"
                  ? "Culture Fit"
                  : q.category.charAt(0).toUpperCase() + q.category.slice(1)}
              </Badge>
              <span className="text-sm flex-1 min-w-0 truncate">
                {q.question}
              </span>
              <ChevronDown
                className={cn(
                  "size-4 shrink-0 text-muted-foreground transition-transform duration-200",
                  expanded === i && "rotate-180"
                )}
              />
            </button>

            {expanded === i && (
              <div className="border-t border-border p-3">
                <p className="text-sm text-muted-foreground leading-relaxed">
                  {q.model_answer}
                </p>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
