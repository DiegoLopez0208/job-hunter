"use client";

import { AIVerified, NeuralLoader, AlertAI } from "@/components/icons/ai-icons";
import { cn } from "@/lib/utils";
import { useApp } from "@/context/cv-context";
import type { PipelineStep } from "@/lib/types";
import { RotateCw, Clock, CircleOff } from "lucide-react";

export const STEPS = [
  { key: "job_search", label: "Job Search", runningText: "Searching jobs..." },
  { key: "jd_parser", label: "JD Parser", runningText: "Parsing description..." },
  { key: "cv_analyzer", label: "CV Analyzer", runningText: "Analyzing CV..." },
  { key: "ats_scorer", label: "ATS Scorer", runningText: "Calculating score..." },
  { key: "cv_optimizer", label: "CV Optimizer", runningText: "Optimizing CV..." },
  { key: "cover_letter", label: "Cover Letter", runningText: "Writing letter..." },
  { key: "interview_prep", label: "Interview Prep", runningText: "Preparing questions..." },
  { key: "skill_gap", label: "Skill Gap", runningText: "Analyzing skills..." },
  { key: "career_coaching", label: "Career Path", runningText: "Mapping career..." },
];

/** Steps that only run when the "Career coaching" setting is enabled. */
export const OPTIONAL_STEP_KEYS = ["skill_gap", "career_coaching"];

type StepStatus = PipelineStep["status"] | "pending" | "skipped" | "queued";

interface PipelineStepperProps {
  steps: PipelineStep[];
  isRunning: boolean;
  onRetry?: () => void;
  pipelineError?: string | null;
}

export function PipelineStepper({ steps, isRunning, onRetry, pipelineError }: PipelineStepperProps) {
  const { includeCoaching } = useApp();
  // Backend only streams "completed" events; while running, the next step is the live one
  const maxReported = steps.reduce((m, s) => Math.max(m, s.step), 0);
  const liveStep = isRunning ? maxReported + 1 : 0;

  return (
    <div className="panel hud-corners p-5">
      <p className="ops-label mb-4">
        <span className={`led mr-1.5 align-middle ${isRunning ? "led-live" : "led-green"}`} />
        Pipeline · 9 módulos
      </p>
      <style>{`
        @keyframes connectorFlow {
          0% { background-position: 0% 0%; }
          100% { background-position: 0% 200%; }
        }
        @keyframes runningPulse {
          0%, 100% { box-shadow: 0 0 0 0 oklch(0.76 0.16 65 / 0.5); }
          50% { box-shadow: 0 0 0 6px oklch(0.76 0.16 65 / 0); }
        }
        @keyframes shimmerText {
          0% { background-position: -200% 0; }
          100% { background-position: 200% 0; }
        }
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(8px); }
          to { opacity: 1; transform: translateY(0); }
        }
      `}</style>

      <div className="flex flex-col">
        {STEPS.map(({ key, label, runningText }, i) => {
          const stepNum = i + 1;
          const s = steps.find((st) => st.step === stepNum);
          let status: StepStatus = s?.status ?? "pending";
          if (!s) {
            if (OPTIONAL_STEP_KEYS.includes(key) && !includeCoaching) status = "skipped";
            else if (isRunning && stepNum === liveStep) status = "running";
            else if (isRunning && stepNum > liveStep) status = "queued";
          }
          const isLast = i === STEPS.length - 1;

          return (
            <div
              key={i}
              className="flex items-stretch"
              style={{
                animation: "fadeInUp 400ms cubic-bezier(0.22, 1, 0.36, 1) both",
                animationDelay: `${i * 80}ms`,
              }}
            >
              <div className="flex flex-col items-center">
                <div
                  className={cn(
                    "size-8 rounded-full flex items-center justify-center shrink-0 transition-all duration-500",
                    status === "completed" && "bg-emerald-500/20 text-emerald-400",
                    status === "running" && "bg-primary/20 text-primary",
                    status === "error" && "bg-destructive/20 text-destructive",
                    status === "queued" && "bg-muted text-muted-foreground",
                    status === "skipped" && "bg-transparent border border-dashed border-border text-muted-foreground/40",
                    status === "pending" && "bg-muted text-muted-foreground"
                  )}
                  style={
                    status === "running"
                      ? { animation: "runningPulse 2s ease-in-out infinite" }
                      : undefined
                  }
                >
                  {status === "completed" && <AIVerified size={14} glow />}
                  {status === "running" && <NeuralLoader size={16} glow />}
                  {status === "error" && <AlertAI size={14} glow />}
                  {status === "queued" && <Clock className="size-3.5" />}
                  {status === "skipped" && <CircleOff className="size-3.5" />}
                  {status === "pending" && (
                    <span className="ops-value text-[10px] font-medium">{String(stepNum).padStart(2, "0")}</span>
                  )}
                </div>

                {!isLast && (
                  <div
                    className={cn(
                      "w-px flex-1 min-h-[28px] transition-colors duration-500",
                      status === "completed" && "bg-emerald-500/50",
                      status === "error" && "bg-destructive/30",
                      status === "skipped" && "bg-border/40",
                      (status === "pending" || status === "queued") && "bg-border"
                    )}
                    style={
                      status === "running"
                        ? {
                            background:
                              "linear-gradient(to bottom, transparent, oklch(0.76 0.16 65 / 0.6), transparent)",
                            backgroundSize: "100% 200%",
                            animation: "connectorFlow 1.5s linear infinite",
                          }
                        : undefined
                    }
                  />
                )}
              </div>

              <div className="flex flex-col justify-start ml-3 pt-0.5 min-h-[32px]">
                <span
                  className={cn(
                    "font-display text-sm tracking-wide transition-colors duration-300",
                    status === "completed" && "text-foreground",
                    status === "running" && "text-primary font-medium",
                    status === "error" && "text-destructive",
                    status === "skipped" && "text-muted-foreground/40 line-through decoration-border",
                    (status === "pending" || status === "queued") && "text-muted-foreground"
                  )}
                >
                  {label}
                </span>
                {status !== "pending" && (
                  <span
                    className={cn(
                      "text-xs mt-0.5",
                      status === "completed" && "text-muted-foreground",
                      status === "queued" && "text-muted-foreground/60",
                      status === "skipped" && "text-muted-foreground/40",
                      status === "error" && "text-destructive/80"
                    )}
                  >
                    {status === "completed" && "Done"}
                    {status === "queued" && "Queued"}
                    {status === "skipped" && "Off — enable Career coaching"}
                    {status === "running" && (
                      <span
                        className="inline-block"
                        style={{
                          background:
                            "linear-gradient(90deg, oklch(0.76 0.16 65 / 0.4), oklch(0.8 0.15 70), oklch(0.76 0.16 65 / 0.4))",
                          backgroundSize: "200% 100%",
                          animation: "shimmerText 1.8s ease-in-out infinite",
                          WebkitBackgroundClip: "text",
                          WebkitTextFillColor: "transparent",
                        }}
                      >
                        {runningText}
                      </span>
                    )}
                    {status === "error" && (s?.error || "Step failed")}
                  </span>
                )}
                {!isLast && <div className="flex-1" />}
              </div>
            </div>
          );
        })}
      </div>

      {pipelineError && (
        <div className="flex items-center gap-2 mt-4 text-sm text-destructive bg-destructive/5 rounded-lg px-3 py-2 border border-destructive/20">
          <AlertAI size={14} />
          <span className="flex-1">{pipelineError}</span>
          {onRetry && (
            <button
              onClick={onRetry}
              className="flex items-center gap-1 text-destructive/80 hover:text-destructive transition-colors shrink-0"
            >
              <RotateCw className="size-3.5" /> Retry
            </button>
          )}
        </div>
      )}
    </div>
  );
}
