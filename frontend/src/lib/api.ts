import type {
  JobResult, CVData, PipelineStep, CVDataStructured,
  ApplicationRecord, ApplicationStats, ApplicationStatus, InterviewQA,
} from "./types";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

export async function searchJobs(role: string, location = "argentina", remote = false, max = 20) {
  const r = await fetch(`${API}/jobs/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role, location, remote, max_results: max }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ results: JobResult[]; total: number }>;
}

export async function uploadCV(file: File): Promise<CVData> {
  const fd = new FormData();
  fd.append("file", file);
  const r = await fetch(`${API}/cv/upload`, { method: "POST", body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function scoreJob(jdText: string, userId: string) {
  const r = await fetch(`${API}/score/score`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jd_text: jdText, user_id: userId }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ score: number; matched: string[]; missing: string[] }>;
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 100);
}

export async function exportPDF(text: string, filename = "cv.pdf", docType: "cv" | "letter" = "cv") {
  const r = await fetch(`${API}/cv/export-pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, filename, doc_type: docType }),
  });
  if (!r.ok) throw new Error(await r.text());
  downloadBlob(await r.blob(), filename);
}

export async function generateCV(params: {
  name: string; email: string; phone: string; location: string; linkedin: string;
  role: string; years: string; skills: string;
  education: string; languages: string; experience: string; certifications: string;
  model_id?: string;
}): Promise<{ cv_data: CVDataStructured }> {
  const r = await fetch(`${API}/cv/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function generateCVPDF(params: {
  name: string; email: string; phone: string; location: string; linkedin: string;
  role: string; years: string; skills: string;
  education: string; languages: string; experience: string; certifications: string;
  model_id?: string;
}): Promise<void> {
  const r = await fetch(`${API}/cv/generate-pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!r.ok) throw new Error(await r.text());
  downloadBlob(await r.blob(), "cv_ats.pdf");
}

export async function adaptCVPDF(params: {
  cv_text: string;
  job_title: string;
  company?: string;
  jd_keywords?: string[];
  job_description?: string;
  language?: "es" | "en" | "";
  optimized_summary?: string;
  model_id?: string;
}): Promise<void> {
  const r = await fetch(`${API}/cv/adapt-pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!r.ok) throw new Error(await r.text());
  const suffix = params.language ? `_${params.language}` : "";
  downloadBlob(await r.blob(), `cv_${params.job_title.replace(/\s+/g, "_").slice(0, 30)}${suffix}.pdf`);
}

// ─── Applications (tracker) ───

export async function listApplications(userId = "default"): Promise<ApplicationRecord[]> {
  const r = await fetch(`${API}/applications/?user_id=${encodeURIComponent(userId)}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function getApplicationStats(userId = "default"): Promise<ApplicationStats> {
  const r = await fetch(`${API}/applications/stats?user_id=${encodeURIComponent(userId)}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function createApplication(params: {
  user_id?: string;
  job_title: string;
  company?: string;
  location?: string;
  job_url?: string;
  status?: ApplicationStatus;
  ats_score?: number;
  cover_letter?: string | null;
  optimized_cv?: string | null;
  interview_questions?: InterviewQA[] | null;
}): Promise<ApplicationRecord> {
  const r = await fetch(`${API}/applications/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: "default", ...params }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function updateApplication(
  id: number,
  params: { status?: ApplicationStatus; ats_score?: number; cover_letter?: string | null; notes?: string | null },
): Promise<ApplicationRecord> {
  const r = await fetch(`${API}/applications/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function deleteApplication(id: number): Promise<void> {
  const r = await fetch(`${API}/applications/${id}`, { method: "DELETE" });
  if (!r.ok && r.status !== 204) throw new Error(await r.text());
}

export async function exportApplicationsCSV(userId = "default"): Promise<void> {
  const r = await fetch(`${API}/applications/export.csv?user_id=${encodeURIComponent(userId)}`);
  if (!r.ok) throw new Error(await r.text());
  downloadBlob(await r.blob(), "applications.csv");
}

export async function runPipeline(
  params: { role: string; user_id?: string; cv_text?: string; language?: string; num_questions?: number; model_id?: string; include_coaching?: boolean; selected_job?: JobResult },
  onStep: (step: PipelineStep) => void,
): Promise<void> {
  const ctrl = new AbortController();
  const timeout = setTimeout(() => ctrl.abort(), 900_000);
  const r = await fetch(`${API}/pipeline/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
    signal: ctrl.signal,
  });
  if (!r.ok) { clearTimeout(timeout); throw new Error(await r.text()); }

  const reader = r.body!.getReader();
  const dec = new TextDecoder();
  let buf = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const lines = buf.split("\n");
      buf = lines.pop() || "";
      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const d = JSON.parse(line.slice(6));
            if (d.status === "done") { clearTimeout(timeout); return; }
            if (d.status === "heartbeat") continue;
            onStep(d as PipelineStep);
          } catch {}
        }
      }
    }
  } finally {
    clearTimeout(timeout);
  }
}
