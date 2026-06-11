"use client";

import { useState } from "react";
import { useApp } from "@/context/cv-context";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";
import {
  NeuralNetwork,
  NeuralUpload,
  AIVerified,
  NeuralLoader,
} from "@/components/icons/ai-icons";
import {
  PanelLeftClose,
  PanelLeft,
  Search,
  Target,
  Wand2,
  Kanban,
  ChevronDown,
  RefreshCw,
  Settings2,
} from "lucide-react";
import { LLMSelector } from "@/components/llm-selector";
import { STEPS, OPTIONAL_STEP_KEYS } from "@/components/pipeline-stepper";

interface SidebarNavProps {
  sidebarOpen: boolean;
  setSidebarOpen: (v: boolean) => void;
  section: string;
  setSection: (s: string) => void;
  dragOver: boolean;
  setDragOver: (v: boolean) => void;
  jobLimit: number;
  setJobLimit: (v: number) => void;
  numQuestions: number;
  setNumQuestions: (v: number) => void;
  language: string;
  setLanguage: (v: string) => void;
  jobScores: Record<number, number>;
  minScore: number;
  setMinScore: (v: number) => void;
  fileRef: React.RefObject<HTMLInputElement | null>;
}

const SLIDER_STYLE = { accentColor: "var(--primary)" } as const;

function Slider({
  label, value, display, min, max, step, onChange,
}: {
  label: string;
  value: number;
  display: string;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <p className="ops-label normal-case tracking-normal text-[11px]">{label}</p>
        <span className="ops-value text-xs text-primary font-medium">{display}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full cursor-pointer h-1.5"
        style={SLIDER_STYLE}
      />
    </div>
  );
}

export function SidebarNav({
  sidebarOpen,
  setSidebarOpen,
  section,
  setSection,
  dragOver,
  setDragOver,
  jobLimit,
  setJobLimit,
  numQuestions,
  setNumQuestions,
  language,
  setLanguage,
  jobScores,
  minScore,
  setMinScore,
  fileRef,
}: SidebarNavProps) {
  const {
    cv, uploading, uploadCV, clearCV, steps, selectedJob,
    includeCoaching, setIncludeCoaching,
  } = useApp();
  const [settingsOpen, setSettingsOpen] = useState(true);

  const completed = steps.filter((s) => s.status === "completed").length;
  const totalSteps = STEPS.length - (includeCoaching ? 0 : OPTIONAL_STEP_KEYS.length);
  const pct = (Math.min(completed, totalSteps) / totalSteps) * 100;

  const handleFile = (file: File) => {
    if (file.type === "application/pdf" || file.name.endsWith(".pdf")) {
      uploadCV(file);
    } else {
      toast.error("Only PDF files are supported");
    }
  };

  const navItems = [
    { id: "finder", num: "01", icon: Search, label: "Job Finder" },
    { id: "ats", num: "02", icon: Target, label: "ATS Optimizer" },
    { id: "builder", num: "03", icon: Wand2, label: "CV Builder" },
    { id: "tracker", num: "04", icon: Kanban, label: "Tracker" },
  ];

  return (
    <aside
      className={`${
        sidebarOpen ? "w-60" : "w-14"
      } shrink-0 border-r border-border flex flex-col transition-all duration-200 glass-sidebar`}
    >
      {/* ─── Header ─── */}
      <div className={`h-12 flex items-center border-b border-border shrink-0 ${sidebarOpen ? "gap-2 px-3" : "justify-center"}`}>
        {sidebarOpen && (
          <>
            <NeuralNetwork className="size-5 text-primary shrink-0" glow />
            <span className="font-display font-bold tracking-[0.12em] uppercase text-sm">AI Hunter</span>
            <div className="flex-1" />
          </>
        )}
        <button
          onClick={() => setSidebarOpen(!sidebarOpen)}
          title={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
          className="text-muted-foreground hover:text-foreground shrink-0"
        >
          {sidebarOpen ? (
            <PanelLeftClose className="size-4" />
          ) : (
            <PanelLeft className="size-4" />
          )}
        </button>
      </div>

      {/* ─── Body ─── */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden px-3 py-3 space-y-5">
        {/* CV Upload / Status */}
        {!cv ? (
          <div
            title="Upload CV (PDF)"
            className={`border-2 border-dashed rounded-lg text-center transition-all cursor-pointer ${
              sidebarOpen ? "p-4" : "p-2"
            } ${
              dragOver
                ? "border-primary bg-primary/5"
                : "border-border hover:border-primary/50 bg-muted/50"
            }`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              const f = e.dataTransfer.files[0];
              if (f) handleFile(f);
            }}
            onClick={() => fileRef.current?.click()}
          >
            {uploading ? (
              <NeuralLoader className="size-5 mx-auto animate-spin" glow />
            ) : (
              <NeuralUpload className="size-5 mx-auto text-muted-foreground" />
            )}
            {sidebarOpen && (
              <p className="text-xs mt-1.5 text-muted-foreground">
                {uploading ? "Analyzing..." : "Drop CV PDF"}
              </p>
            )}
            <input
              ref={fileRef}
              type="file"
              accept=".pdf"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </div>
        ) : (
          <div className="space-y-1.5">
            <div className="flex items-center gap-2">
              <AIVerified className="size-3.5 shrink-0" glow />
              {sidebarOpen && (
                <>
                  <span
                    className="text-primary font-medium truncate text-xs flex-1"
                    title={cv.filename}
                  >
                    {cv.filename}
                  </span>
                  <button
                    onClick={() => {
                      clearCV();
                      setTimeout(() => fileRef.current?.click(), 50);
                    }}
                    title="Replace CV"
                    className="text-muted-foreground hover:text-foreground shrink-0 transition-colors"
                  >
                    <RefreshCw className="size-3" />
                  </button>
                </>
              )}
            </div>
            {sidebarOpen && (
              <p className="ops-value text-[10px] text-muted-foreground">
                {[
                  cv.keywords?.length ? `${cv.keywords.length} keywords` : null,
                  cv.full_text ? `${Math.round(cv.full_text.length / 100) / 10}k chars` : null,
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </p>
            )}
            {selectedJob && sidebarOpen && (
              <div className="panel hud-corners p-2">
                <p className="ops-label text-[9px] text-primary/70 mb-0.5">Target</p>
                <p className="text-xs font-medium truncate">{selectedJob.title}</p>
                {selectedJob.company && (
                  <p className="text-xs text-muted-foreground truncate">
                    {selectedJob.company}
                  </p>
                )}
              </div>
            )}
            {/* hidden input still needed for "Replace CV" */}
            <input
              ref={fileRef}
              type="file"
              accept=".pdf"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </div>
        )}

        {/* Pipeline progress */}
        {steps.length > 0 && sidebarOpen && (
          <div className="space-y-1.5">
            <p className="ops-label">
              <span className={`led mr-1.5 align-middle ${completed >= totalSteps ? "led-green" : "led-live"}`} />
              Progress
            </p>
            <Progress
              value={pct}
              className="[&_[data-slot=progress-track]]:!h-1.5"
            />
            <p className="ops-value text-[11px] text-muted-foreground">
              {completed}/{totalSteps} steps
            </p>
          </div>
        )}

        {/* Navigation */}
        <div className="space-y-0.5">
          {sidebarOpen && (
            <p className="ops-label mb-1.5">Navigate</p>
          )}
          {navItems.map(({ id, num, icon: Icon, label }) => (
            <button
              key={id}
              onClick={() => setSection(id)}
              title={label}
              className={`group flex items-center gap-2 text-sm w-full px-2 py-1.5 rounded-md border transition-colors ${
                section === id
                  ? "border-primary/35 bg-primary/10 text-primary"
                  : "border-transparent text-muted-foreground hover:text-foreground hover:bg-muted"
              } ${sidebarOpen ? "" : "justify-center"}`}
            >
              {sidebarOpen && (
                <span className={`ops-value text-[10px] ${section === id ? "text-primary/80" : "text-muted-foreground/50 group-hover:text-muted-foreground"}`}>
                  {num}
                </span>
              )}
              <Icon className="size-3.5 shrink-0" />
              {sidebarOpen && label}
            </button>
          ))}
        </div>

        {/* Settings */}
        {sidebarOpen && (
          <div className="panel hud-corners">
            <button
              onClick={() => setSettingsOpen(!settingsOpen)}
              className="flex items-center gap-2 w-full px-3 py-2 ops-label hover:text-foreground transition-colors"
            >
              <Settings2 className="size-3.5" />
              Settings
              <ChevronDown
                className={`size-3.5 ml-auto transition-transform ${settingsOpen ? "" : "-rotate-90"}`}
              />
            </button>
            {settingsOpen && (
              <div className="px-3 pb-3 space-y-3">
                <Slider
                  label="Job limit"
                  value={jobLimit}
                  display={String(jobLimit)}
                  min={5}
                  max={50}
                  step={5}
                  onChange={setJobLimit}
                />
                {Object.values(jobScores).some((s) => s > 0) && (
                  <Slider
                    label="Match min"
                    value={minScore}
                    display={`${minScore}%`}
                    min={0}
                    max={100}
                    step={5}
                    onChange={setMinScore}
                  />
                )}
                <Slider
                  label="Interview Qs"
                  value={numQuestions}
                  display={String(numQuestions)}
                  min={5}
                  max={15}
                  step={5}
                  onChange={setNumQuestions}
                />

                <label className="flex items-center gap-2 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={includeCoaching}
                    onChange={(e) => setIncludeCoaching(e.target.checked)}
                    className="sr-only"
                  />
                  <div
                    className={`size-3.5 rounded border flex items-center justify-center shrink-0 transition-all ${
                      includeCoaching
                        ? "border-primary bg-primary"
                        : "border-border"
                    }`}
                  >
                    {includeCoaching && (
                      <svg
                        className="size-2.5 text-primary-foreground"
                        viewBox="0 0 10 10"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d="M2 5.5l2 2 4-4" />
                      </svg>
                    )}
                  </div>
                  <span className="text-xs text-muted-foreground">
                    Career coaching
                  </span>
                </label>

                <div className="space-y-1">
                  <p className="text-xs text-muted-foreground">Language</p>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="w-full bg-muted border border-border rounded-lg text-sm py-1.5 px-2 text-foreground focus:outline-none focus:border-primary/50"
                  >
                    <option value="auto">Auto-detect</option>
                    <option value="es">Español</option>
                    <option value="en">English</option>
                  </select>
                </div>

                <LLMSelector />
              </div>
            )}
          </div>
        )}
      </div>
    </aside>
  );
}
