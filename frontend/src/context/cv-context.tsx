"use client";

import {
  createContext, useContext, useState, useCallback, useEffect, type ReactNode,
} from "react";
import { toast } from "sonner";
import type { CVData, JobResult, PipelineStep } from "@/lib/types";
import { uploadCV as apiUpload, runPipeline as apiPipeline } from "@/lib/api";

const CV_STORAGE_KEY = "job-hunter-cv";

interface AppCtx {
  cv: CVData | null;
  uploading: boolean;
  uploadError: string | null;
  uploadCV: (f: File) => Promise<void>;
  clearCV: () => void;
  selectedJob: JobResult | null;
  setSelectedJob: (j: JobResult | null) => void;
  jobs: JobResult[];
  setJobs: (j: JobResult[]) => void;
  steps: PipelineStep[];
  isRunning: boolean;
  pipelineError: string | null;
  includeCoaching: boolean;
  setIncludeCoaching: (v: boolean) => void;
  runPipeline: (role: string, language?: string, numQuestions?: number) => Promise<void>;
  retryPipeline: () => Promise<void>;
  clearSteps: () => void;
}

const Ctx = createContext<AppCtx | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [cv, setCV] = useState<CVData | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedJob, setSelectedJob] = useState<JobResult | null>(null);
  const [jobs, setJobs] = useState<JobResult[]>([]);
  const [steps, setSteps] = useState<PipelineStep[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [pipelineError, setPipelineError] = useState<string | null>(null);
  const [includeCoaching, setIncludeCoaching] = useState(false);
  const [lastParams, setLastParams] = useState<{ role: string; language?: string; numQuestions?: number } | null>(null);

  // Restore the last uploaded CV so a page reload doesn't lock the app
  // behind the upload screen again.
  useEffect(() => {
    try {
      const raw = localStorage.getItem(CV_STORAGE_KEY);
      if (raw) setCV(JSON.parse(raw));
    } catch {
      localStorage.removeItem(CV_STORAGE_KEY);
    }
  }, []);

  const uploadCV = useCallback(async (file: File) => {
    setUploading(true);
    setUploadError(null);
    try {
      const data = await apiUpload(file);
      setCV(data);
      try { localStorage.setItem(CV_STORAGE_KEY, JSON.stringify(data)); } catch {}
      toast.success("CV uploaded!", { description: `${data.keywords?.length || 0} keywords detected` });
    } catch (e: any) {
      const msg = e.message || "Upload failed";
      setUploadError(msg);
      toast.error("Upload failed", { description: msg });
    } finally {
      setUploading(false);
    }
  }, []);

  const clearCV = useCallback(() => {
    setCV(null);
    localStorage.removeItem(CV_STORAGE_KEY);
  }, []);

  const run = useCallback(async (role: string, language?: string, numQuestions?: number) => {
    setIsRunning(true);
    setSteps([]);
    setPipelineError(null);
    setLastParams({ role, language, numQuestions });
    toast.info("Pipeline started", { description: `Optimizing for: ${role}` });

    const modelId = typeof window !== "undefined" ? localStorage.getItem("job-hunter-llm") || "" : "";

    try {
      const collected: PipelineStep[] = [];
      await apiPipeline({
        role,
        user_id: cv?.user_id,
        cv_text: cv?.full_text || "",
        language,
        num_questions: numQuestions || 5,
        model_id: modelId,
        include_coaching: includeCoaching,
        selected_job: selectedJob ?? undefined,
      }, (step) => {
        if (step.status === "error") {
          setPipelineError(step.error || "Pipeline step failed");
          toast.error(`Step ${step.step} failed`, { description: step.error });
        }
        collected.push(step);
        setSteps([...collected]);
      });
      const completed = collected.filter(s => s.status === "completed").length;
      const hasError = collected.some(s => s.status === "error");
      if (!hasError && completed > 0) {
        toast.success("Pipeline complete!", { description: `${completed} steps completed` });
      }
    } catch (e: any) {
      const msg = e.name === "AbortError"
        ? "Pipeline timed out (15 min). The free-tier LLM can be slow — try again or switch model."
        : (e.message || "Pipeline failed");
      setPipelineError(msg);
      toast.error("Pipeline error", { description: msg });
    } finally {
      setIsRunning(false);
    }
  }, [cv?.user_id, cv?.full_text, includeCoaching, selectedJob]);

  const retryPipeline = useCallback(async () => {
    if (!lastParams) return;
    await run(lastParams.role, lastParams.language, lastParams.numQuestions);
  }, [lastParams, run]);

  return (
    <Ctx.Provider value={{
      cv, uploading, uploadError, uploadCV, clearCV,
      selectedJob, setSelectedJob,
      jobs, setJobs,
      steps, isRunning, pipelineError, includeCoaching, setIncludeCoaching,
      runPipeline: run, retryPipeline,
      clearSteps: () => { setSteps([]); setPipelineError(null); },
    }}>
      {children}
    </Ctx.Provider>
  );
}

export function useApp() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useApp must be used within AppProvider");
  return c;
}
