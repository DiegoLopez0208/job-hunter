"use client";

import { useState, useRef, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useApp } from "@/context/cv-context";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Skeleton } from "@/components/ui/skeleton";
import { SidebarNav } from "@/components/sidebar-nav";
import { PipelineStepper } from "@/components/pipeline-stepper";
import { ATSScoreCard } from "@/components/ats-score-card";
import { JobCard } from "@/components/job-card";
import { CoverLetterPanel } from "@/components/cover-letter-panel";
import { InterviewCard } from "@/components/interview-card";
import { SkillGapGrid } from "@/components/skill-gap-grid";
import { CareerPathPanel } from "@/components/career-path-panel";
import { CVDisplay } from "@/components/cv-display";
import { CVPreviewDark } from "@/components/cv-preview-dark";
import { ApplicationTracker } from "@/components/application-tracker";
import {
  NeuralNetwork, Radar, CrosshairAI, NeuralWand,
  NeuralUpload,
} from "@/components/icons/ai-icons";
import { OpsHeading } from "@/components/ops-heading";
import { searchJobs, scoreJob, exportPDF, generateCV, generateCVPDF, createApplication } from "@/lib/api";
import { PDFDownloadMenu } from "@/components/pdf-download-menu";
import { toast } from "sonner";
import type { JobResult, CVDataStructured } from "@/lib/types";
import {
  Play, Loader2, RotateCw, Copy, Check,
  BookmarkPlus, BookmarkCheck,
} from "lucide-react";

// ─── AI CV Builder sub-component (kept inline as it's form-heavy) ───

function cvToPlainText(data: CVDataStructured): string {
  const lines: string[] = [];
  lines.push(data.name);
  const c: string[] = [];
  if (data.contact?.email) c.push(data.contact.email);
  if (data.contact?.phone) c.push(data.contact.phone);
  if (data.contact?.location) c.push(data.contact.location);
  if (c.length) lines.push(c.join(" | "));
  if (data.summary) { lines.push(""); lines.push("PROFESSIONAL SUMMARY"); lines.push(data.summary); }
  if (data.experience?.length) {
    lines.push(""); lines.push("EXPERIENCE");
    data.experience.forEach(e => {
      lines.push(`${e.title}${e.company ? ` | ${e.company}` : ""} (${e.dates})`);
      e.bullets?.forEach(b => lines.push(`- ${b}`));
    });
  }
  if (data.education?.length) {
    lines.push(""); lines.push("EDUCATION");
    data.education.forEach(e => lines.push(`${e.degree}${e.school ? ` | ${e.school}` : ""}${e.year ? ` (${e.year})` : ""}`));
  }
  if (data.skills) {
    lines.push(""); lines.push("SKILLS");
    if (Array.isArray(data.skills)) lines.push(data.skills.join(", "));
    else Object.entries(data.skills).forEach(([cat, items]) => lines.push(`${cat}: ${Array.isArray(items) ? items.join(", ") : items}`));
  }
  if (data.languages?.length) { lines.push(""); lines.push("LANGUAGES"); lines.push(data.languages.join(", ")); }
  if (data.certifications?.length) { lines.push(""); lines.push("CERTIFICATIONS"); data.certifications.forEach(c => lines.push(`- ${c}`)); }
  return lines.join("\n");
}

function CVBuilderForm() {
  const [form, setForm] = useState({
    name: "", email: "", phone: "", location: "", linkedin: "",
    role: "", years: "", skills: "", education: "", languages: "",
    experience: "", certifications: "",
  });
  const [cvData, setCvData] = useState<CVDataStructured | null>(null);
  const [generating, setGenerating] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [copied, setCopied] = useState(false);

  const gen = async () => {
    setGenerating(true); setCvData(null);
    try { const r = await generateCV(form); setCvData(r.cv_data); toast.success("CV generated!"); }
    catch (e: any) { toast.error("Generation failed", { description: e.message }); }
    finally { setGenerating(false); }
  };

  const dlPDF = async () => {
    if (!cvData) return; setDownloading(true);
    try { await generateCVPDF(form); toast.success("PDF downloaded!"); }
    catch (e: any) { toast.error("Download failed", { description: e.message }); }
    finally { setDownloading(false); }
  };

  const cp = () => {
    if (!cvData) return;
    navigator.clipboard.writeText(cvToPlainText(cvData));
    setCopied(true); toast.success("Copied!", { duration: 1500 });
    setTimeout(() => setCopied(false), 1500);
  };

  const fields: [string, string, number][] = [
    ["name", "Full name", 12], ["email", "Email", 12],
    ["phone", "Phone", 6], ["location", "City, Country", 6],
    ["linkedin", "LinkedIn URL", 12],
    ["role", "Target role", 6], ["years", "Years exp", 6],
    ["skills", "Skills (comma separated)", 12],
    ["education", "Degree & school", 12],
    ["languages", "Languages", 6], ["certifications", "Certifications", 6],
    ["experience", "Experience notes (companies, achievements)", 12],
  ];

  return (
    <div className="max-w-4xl space-y-5">
      <OpsHeading
        index="03"
        title="AI CV Builder"
        icon={<NeuralWand className="text-primary" size={18} />}
      />
      <p className="text-sm text-muted-foreground">Fill in your details. The AI generates a structured ATS CV with quantified achievements and action verbs.</p>
      <div className="grid grid-cols-12 gap-3">
        {fields.map(([k, l, span]) =>
          k === "experience" ? (
            <div key={k} style={{ gridColumn: `span ${span}` }}>
              <Textarea placeholder={l} value={(form as any)[k]}
                onChange={e => setForm({ ...form, [k]: e.target.value })}
                className="bg-muted/50 border-border text-sm backdrop-blur-sm min-h-[60px]" />
            </div>
          ) : (
            <Input key={k} placeholder={l} value={(form as any)[k]}
              onChange={e => setForm({ ...form, [k]: e.target.value })}
              style={{ gridColumn: `span ${span}` }}
              className="bg-muted/50 border-border text-sm h-10 backdrop-blur-sm" />
          )
        )}
      </div>
      <button onClick={gen} disabled={generating}
        className="inline-flex items-center gap-2 rounded-md bg-primary hover:bg-primary/90 disabled:opacity-50 text-primary-foreground text-sm font-medium h-10 px-5 transition-colors">
        {generating ? <Loader2 className="size-4 animate-spin" /> : <NeuralWand size={16} />} Generate CV
      </button>

      {generating && !cvData && (
        <div className="space-y-3 border border-border rounded-xl p-6 bg-muted/30">
          <Skeleton className="h-7 w-48 mb-3" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-3/4" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-6 w-32 mt-4" />
          <Skeleton className="h-4 w-2/3" />
          <Skeleton className="h-4 w-full" />
        </div>
      )}

      {cvData && <CVPreviewDark data={cvData} onDownload={dlPDF} onCopy={cp} copied={copied} downloading={downloading} />}
    </div>
  );
}

// ─── Main Page ───

export default function Home() {
  const {
    cv, uploadCV, selectedJob, setSelectedJob,
    jobs, setJobs, steps, isRunning, pipelineError,
    runPipeline, retryPipeline,
  } = useApp();

  const qc = useQueryClient();
  const [dragOver, setDragOver] = useState(false);
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("argentina");
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [sortBy, setSortBy] = useState<"freshness" | "score">("freshness");
  const [searching, setSearching] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [section, setSection] = useState<string>("finder");
  const [copied, setCopied] = useState<string | null>(null);
  const [jobLimit, setJobLimit] = useState(20);
  const [jobScores, setJobScores] = useState<Record<number, number>>({});
  const [minScore, setMinScore] = useState(0);
  const [numQuestions, setNumQuestions] = useState(5);
  const [language, setLanguage] = useState<string>("auto");
  const [coverEdit, setCoverEdit] = useState<string | null>(null);
  const [savedJobs, setSavedJobs] = useState<Set<number>>(new Set());
  const [savingApp, setSavingApp] = useState(false);
  const [appSaved, setAppSaved] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const invalidateTracker = () => {
    qc.invalidateQueries({ queryKey: ["applications"] });
    qc.invalidateQueries({ queryKey: ["application-stats"] });
  };

  // Restore the last search so a reload doesn't wipe the results
  useEffect(() => {
    try {
      const raw = sessionStorage.getItem("job-hunter-search");
      if (raw) {
        const s = JSON.parse(raw);
        if (s.query) setQuery(s.query);
        if (s.location) setLocation(s.location);
        if (typeof s.remoteOnly === "boolean") setRemoteOnly(s.remoteOnly);
        if (Array.isArray(s.jobs) && s.jobs.length && jobs.length === 0) setJobs(s.jobs);
      }
    } catch {}
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const dedupeJobs = (list: JobResult[]) => {
    const seen = new Set<string>();
    return list.filter(j => {
      const key = `${j.title}::${j.company}`.toLowerCase();
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  };

  const handleSearch = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const r = await searchJobs(query, location, remoteOnly, jobLimit);
      const unique = dedupeJobs(r.results);
      setJobs(unique);
      setSavedJobs(new Set());
      setJobScores({});
      try {
        sessionStorage.setItem("job-hunter-search", JSON.stringify({ query, location, remoteOnly, jobs: unique }));
      } catch {}
      const dupes = r.results.length - unique.length;
      toast.success(`Found ${unique.length} jobs`, dupes > 0 ? { description: `${dupes} duplicates removed` } : undefined);
    }
    catch (e: any) { toast.error("Search failed", { description: e.message }); }
    finally { setSearching(false); }
  };

  const handleRun = async () => {
    if (!cv) { toast.error("Upload your CV first"); return; }
    if (!selectedJob) { toast.error("Select a job first"); return; }
    setSection("ats");
    setAppSaved(false);
    await runPipeline(selectedJob.title || query || "developer", language, numQuestions);
  };

  const handleSaveJob = async (job: JobResult, idx: number) => {
    try {
      await createApplication({
        job_title: job.title,
        company: job.company,
        location: job.location,
        job_url: job.url,
        status: "saved",
        ats_score: jobScores[idx] || 0,
      });
      setSavedJobs(prev => new Set(prev).add(idx));
      invalidateTracker();
      toast.success("Saved to tracker", { description: job.title });
    } catch (e: any) {
      toast.error("Save failed", { description: e.message });
    }
  };

  const handleScoreJob = async (job: JobResult, idx: number) => {
    if (!cv || !job.description) return;
    try { const r = await scoreJob(job.description, cv.user_id); setJobScores(prev => ({ ...prev, [idx]: r.score })); }
    catch {}
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text); setCopied(id);
    toast.success("Copied!", { duration: 1500 }); setTimeout(() => setCopied(null), 1500);
  };

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        (document.querySelector("[data-search-input]") as HTMLInputElement)?.focus();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const completed = steps.filter(s => s.status === "completed").length;
  const atsStep = steps.find(s => s.name === "ATS Scorer");
  const optStep = steps.find(s => s.name === "CV Optimizer");
  const coverStep = steps.find(s => s.name === "Cover Letter");
  const interviewStep = steps.find(s => s.name === "Interview Prep");
  const skillGapStep = steps.find(s => s.name === "Skill Gap");
  const coachingStep = steps.find(s => s.name === "Career Path");

  const score = atsStep?.data?.ats_score ?? null;
  const breakdown = atsStep?.data?.ats_breakdown ?? null;
  const flags = atsStep?.data?.ats_flags ?? [];
  const matched = atsStep?.data?.ats_matched ?? [];
  const missing = atsStep?.data?.ats_missing ?? [];
  const weaknesses = atsStep?.data?.ats_weaknesses ?? [];
  const strengths = atsStep?.data?.ats_strengths ?? [];
  const optimizedCV = optStep?.data?.optimized_cv ?? "";
  const improvements = optStep?.data?.cv_diff?.improvements ?? [];
  const coverLetter = coverStep?.data?.cover_letter ?? "";
  const interviewQs = interviewStep?.data?.interview_questions ?? [];
  const skillGapData = skillGapStep?.data?.skill_gap ?? null;
  const coachingData = coachingStep?.data?.career_coaching ?? null;

  const displayCover = coverEdit !== null ? coverEdit : coverLetter;
  // Same rule as the backend: explicit setting wins, otherwise the CV's language.
  // PDF extraction often loses accents, so also check common Spanish words.
  const resolvedLang: "es" | "en" =
    language === "es" || language === "en"
      ? language
      : /[áéíóúñÁÉÍÓÚÑ]/.test(cv?.full_text || "") ||
        /\b(experiencia|educaci[oó]n|habilidades|laboral|resumen|conocimientos|a[ñn]os|pruebas|desarrollo)\b/i.test(cv?.full_text || "")
      ? "es" : "en";
  const hasResults = (score != null && score > 0) || !!optimizedCV || !!coverLetter;

  const handleSaveResults = async () => {
    if (!selectedJob) return;
    setSavingApp(true);
    try {
      await createApplication({
        job_title: selectedJob.title,
        company: selectedJob.company,
        location: selectedJob.location,
        job_url: selectedJob.url,
        status: "saved",
        ats_score: score ?? 0,
        cover_letter: displayCover || null,
        optimized_cv: optimizedCV || null,
        interview_questions: interviewQs.length ? interviewQs : null,
      });
      setAppSaved(true);
      invalidateTracker();
      toast.success("Saved to tracker", { description: "CV, cover letter and questions attached" });
    } catch (e: any) {
      toast.error("Save failed", { description: e.message });
    } finally {
      setSavingApp(false);
    }
  };

  return (
    <div className="flex h-screen bg-background text-foreground">
      {/* SIDEBAR */}
      <SidebarNav
        sidebarOpen={sidebarOpen} setSidebarOpen={setSidebarOpen}
        section={section} setSection={setSection}
        dragOver={dragOver} setDragOver={setDragOver}
        jobLimit={jobLimit} setJobLimit={setJobLimit}
        numQuestions={numQuestions} setNumQuestions={setNumQuestions}
        language={language} setLanguage={setLanguage}
        jobScores={jobScores} minScore={minScore} setMinScore={setMinScore}
        fileRef={fileRef}
      />

      {/* MAIN */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-12 border-b border-border flex items-center gap-3 px-4 shrink-0 bg-background/80 backdrop-blur-sm">
          <NeuralNetwork size={20} className="text-primary" />
          <span className="font-display font-bold tracking-[0.14em] uppercase text-sm text-primary">AI Job Hunter</span>
          <span className="ops-label hidden md:inline text-muted-foreground/60">
            <span className={`led mr-1.5 align-middle ${isRunning ? "led-live" : cv ? "led-green" : "led-dim"}`} />
            {isRunning ? "Pipeline running" : cv ? "CV loaded" : "Standby"}
          </span>
          <div className="flex-1" />
          {cv && section === "finder" && selectedJob && (
            <button onClick={handleRun} disabled={isRunning}
              className="inline-flex items-center gap-2 rounded-md bg-primary hover:bg-primary/90 disabled:opacity-50 text-primary-foreground text-sm font-medium h-9 px-4 transition-all duration-200">
              {isRunning ? <Loader2 className="size-4 animate-spin" /> : <Play className="size-4" />}
              Optimize CV
            </button>
          )}
          {section === "ats" && hasResults && !isRunning && selectedJob && (
            <button onClick={handleSaveResults} disabled={savingApp || appSaved}
              className={`inline-flex items-center gap-2 rounded-md text-sm font-medium h-9 px-4 transition-all duration-200 ${
                appSaved
                  ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 cursor-default"
                  : "bg-muted hover:bg-muted/70 text-foreground border border-border"
              }`}>
              {savingApp ? <Loader2 className="size-4 animate-spin" />
                : appSaved ? <BookmarkCheck className="size-4" />
                : <BookmarkPlus className="size-4" />}
              {appSaved ? "Saved" : "Save to Tracker"}
            </button>
          )}
          {pipelineError && section === "ats" && (
            <button onClick={retryPipeline}
              className="inline-flex items-center gap-2 rounded-md bg-destructive/10 hover:bg-destructive/20 text-destructive text-sm font-medium h-9 px-4 border border-destructive/30 transition-colors">
              <RotateCw className="size-4" /> Retry
            </button>
          )}
        </header>

        <div className="flex-1 overflow-auto p-6">
          {/* EMPTY STATE — No CV (only ATS requires one) */}
          {!cv && section === "ats" && (
            <div className="flex items-center justify-center h-full">
              <div className="text-center space-y-5 max-w-md">
                <div className="inline-flex size-24 items-center justify-center rounded-3xl bg-gradient-to-br from-primary/30 via-primary/15 to-primary/5">
                  <NeuralUpload size={48} className="text-primary" glow />
                </div>
                <h2 className="text-2xl font-bold">Upload your CV</h2>
                <p className="text-base text-muted-foreground">Drag & drop your resume PDF anywhere, or click to browse</p>
                <button onClick={() => fileRef.current?.click()}
                  className="inline-flex items-center gap-2 rounded-lg bg-primary hover:bg-primary/90 text-primary-foreground text-base font-medium h-11 px-6 transition-all duration-200 shadow-lg shadow-primary/20">
                  <NeuralUpload size={20} /> Browse Files
                </button>
                <p className="text-sm text-muted-foreground">Supports PDF format</p>
                <input ref={fileRef} type="file" accept=".pdf" className="hidden"
                  onChange={e => e.target.files?.[0] && uploadCV(e.target.files[0])} />
              </div>
            </div>
          )}

          {/* JOB FINDER */}
          {section === "finder" && (
            <div className="max-w-5xl space-y-5">
              <OpsHeading
                index="01"
                title="Job Finder"
                icon={<Radar className="text-primary" size={18} />}
                status={jobs.length > 0 ? `${jobs.length} señales` : undefined}
              />
              <div className="flex gap-2 flex-wrap items-center">
                <Input data-search-input placeholder="QA Automation, Python Developer..." value={query}
                  onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key === "Enter" && handleSearch()}
                  className="bg-muted/80 border-border text-sm h-10 max-w-sm backdrop-blur-sm" />
                <select value={location} onChange={e => setLocation(e.target.value)}
                  className="h-10 bg-muted/80 border border-border rounded-lg text-sm px-2 text-foreground focus:outline-none focus:border-primary/50">
                  <option value="argentina">Argentina</option>
                  <option value="latin america">LATAM</option>
                  <option value="spain">España</option>
                  <option value="united states">USA</option>
                  <option value="europe">Europa</option>
                  <option value="worldwide">Worldwide</option>
                </select>
                <label className="flex items-center gap-1.5 h-10 px-3 border border-border rounded-lg bg-muted/80 cursor-pointer select-none text-sm text-muted-foreground hover:text-foreground transition-colors">
                  <input type="checkbox" checked={remoteOnly} onChange={e => setRemoteOnly(e.target.checked)}
                    className="accent-[var(--primary)]" />
                  Remote
                </label>
                <button onClick={handleSearch} disabled={searching}
                  className="inline-flex items-center gap-2 rounded-md bg-primary hover:bg-primary/90 text-primary-foreground text-sm font-medium h-10 px-4 disabled:opacity-50 transition-all duration-200">
                  {searching ? <Loader2 className="size-4 animate-spin" /> : <Radar size={16} />} Search
                </button>
                {jobs.length > 0 && !searching && (
                  <>
                    <span className="ops-value text-xs text-muted-foreground ml-1">{jobs.length} results</span>
                    <select value={sortBy} onChange={e => setSortBy(e.target.value as "freshness" | "score")}
                      className="h-8 bg-muted/80 border border-border rounded-lg text-xs px-2 text-muted-foreground focus:outline-none focus:border-primary/50 ml-auto">
                      <option value="freshness">Newest first</option>
                      <option value="score">Best match first</option>
                    </select>
                  </>
                )}
              </div>

              {searching && (
                <div className="space-y-2">
                  {[1, 2, 3].map(i => (
                    <div key={i} className="border border-border rounded-lg p-4 bg-muted/30">
                      <Skeleton className="h-5 w-48 mb-2" />
                      <Skeleton className="h-4 w-32" />
                    </div>
                  ))}
                </div>
              )}

              {!cv && (
                <div className="flex items-center gap-3 border border-primary/20 bg-primary/5 rounded-lg px-4 py-3">
                  <NeuralUpload size={18} className="text-primary shrink-0" />
                  <p className="text-sm text-muted-foreground">
                    Upload your CV (sidebar) to unlock match scoring and the ATS pipeline. Searching works without it.
                  </p>
                </div>
              )}

              {!searching && jobs.length === 0 && (
                <div className="text-center py-16">
                  <div className="radar-ring inline-flex size-24 items-center justify-center mx-auto mb-5">
                    <Radar size={36} className="text-muted-foreground/40" />
                  </div>
                  <p className="text-base text-muted-foreground">Search for jobs to get started</p>
                  <p className="ops-label mt-2">Ctrl+K · focus search</p>
                </div>
              )}

              <div className="space-y-2">
                {jobs
                  .map((j, idx) => ({ job: j, idx }))
                  .filter(({ idx }) => (jobScores[idx] || 0) >= minScore)
                  .sort((a, b) => sortBy === "score"
                    ? (jobScores[b.idx] || 0) - (jobScores[a.idx] || 0)
                    : (b.job.freshness_score || 0) - (a.job.freshness_score || 0))
                  .map(({ job: j, idx: a }) => {
                    const sel = selectedJob?.title === j.title && selectedJob?.company === j.company;
                    return (
                      <JobCard
                        key={`${j.source}-${j.title}-${j.company}-${a}`}
                        job={j}
                        index={a}
                        selected={sel}
                        onSelect={() => setSelectedJob(sel ? null : j)}
                        score={jobScores[a] || 0}
                        onScore={cv && !jobScores[a] && j.description ? () => handleScoreJob(j, a) : undefined}
                        hasCV={!!cv}
                        onSave={() => handleSaveJob(j, a)}
                        saved={savedJobs.has(a)}
                      />
                    );
                  })}
              </div>
            </div>
          )}

          {/* ATS OPTIMIZER */}
          {cv && section === "ats" && (
            <div className="max-w-5xl space-y-6">
              <OpsHeading
                index="02"
                title="ATS Optimizer"
                icon={<CrosshairAI className="text-primary" size={18} />}
                status={selectedJob ? `Target: ${selectedJob.title.slice(0, 40)}` : undefined}
              />

              {/* Pipeline Stepper */}
              {steps.length > 0 && (
                <PipelineStepper
                  steps={steps}
                  isRunning={isRunning}
                  onRetry={retryPipeline}
                  pipelineError={pipelineError}
                />
              )}

              {/* ATS Score */}
              {score != null && score > 0 && (
                <ATSScoreCard
                  score={score}
                  breakdown={breakdown}
                  flags={flags}
                  matched={matched}
                  missing={missing}
                  weaknesses={weaknesses}
                  strengths={strengths}
                  language={resolvedLang}
                  onCopy={copyToClipboard}
                  copied={copied}
                />
              )}

              {/* Optimized CV */}
              {optimizedCV && (
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <NeuralWand size={18} className="text-primary" />
                      <h4 className="text-base font-semibold">Optimized CV</h4>
                    </div>
                    <div className="flex gap-2 items-center">
                      <button onClick={() => copyToClipboard(optimizedCV, "cv")}
                        className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1 transition-colors">
                        {copied === "cv" ? <Check className="size-4" /> : <Copy className="size-4" />}
                        {copied === "cv" ? "Copied" : "Copy"}
                      </button>
                      <PDFDownloadMenu
                        cvText={cv?.full_text || ""}
                        fallbackText={optimizedCV}
                        job={selectedJob}
                        keywords={missing}
                      />
                    </div>
                  </div>
                  <CVDisplay markdown={optimizedCV} />
                  {improvements.length > 0 && (
                    <div className="mt-3 space-y-1">
                      {improvements.map((imp: string, i: number) => (
                        <p key={i} className="text-sm text-emerald-400">&#9656; {imp.replace(/^[✓✔▶▸►●•·\s]+/, "")}</p>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Cover Letter */}
              {displayCover && !displayCover.startsWith("Unable") && (
                <CoverLetterPanel
                  text={displayCover}
                  onCopy={() => copyToClipboard(displayCover, "cl")}
                  copied={copied === "cl"}
                  onExportPDF={() => exportPDF(displayCover, "cover_letter.pdf", "letter")}
                  onEdit={setCoverEdit}
                />
              )}

              {/* Interview Prep */}
              {interviewQs.length > 0 && (
                <InterviewCard questions={interviewQs} />
              )}

              {/* Skill Gap */}
              {skillGapData && (skillGapData.match_percentage !== undefined) && (
                <SkillGapGrid data={skillGapData} />
              )}

              {/* Career Coaching */}
              {coachingData && (
                <CareerPathPanel data={coachingData} />
              )}

              {/* Empty pipeline state */}
              {!isRunning && completed === 0 && !pipelineError && (
                <div className="text-center py-20">
                  <div className="radar-ring inline-flex size-28 items-center justify-center mx-auto mb-5">
                    <CrosshairAI size={44} className="text-muted-foreground/40" />
                  </div>
                  <p className="text-base text-muted-foreground">Select a job in Job Finder and click "Optimize CV"</p>
                  <p className="ops-label mt-2.5">9-step AI pipeline · analyze / score / optimize</p>
                </div>
              )}
            </div>
          )}

          {/* CV BUILDER */}
          {section === "builder" && <CVBuilderForm />}

          {/* APPLICATION TRACKER */}
          {section === "tracker" && <ApplicationTracker />}
        </div>
      </div>
    </div>
  );
}
