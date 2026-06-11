"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  DndContext, DragOverlay, PointerSensor, useSensor, useSensors,
  useDraggable, useDroppable, type DragStartEvent, type DragEndEvent,
} from "@dnd-kit/core";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import { CVDisplay } from "@/components/cv-display";
import {
  listApplications, getApplicationStats, updateApplication, deleteApplication,
  exportPDF, exportApplicationsCSV,
} from "@/lib/api";
import { timeAgo } from "@/lib/time";
import { toast } from "sonner";
import type { ApplicationRecord, ApplicationStatus } from "@/lib/types";
import {
  Kanban, Trash2, ExternalLink, MapPin, Copy, Check, Download, FileText,
  MessageSquareText, StickyNote, FileSpreadsheet, Loader2,
} from "lucide-react";
import { OpsHeading } from "@/components/ops-heading";

const COLUMNS: { id: ApplicationStatus; label: string; dot: string; top: string }[] = [
  { id: "saved", label: "Saved", dot: "bg-sky-400", top: "border-t-sky-400/60" },
  { id: "applied", label: "Applied", dot: "bg-primary", top: "border-t-primary/60" },
  { id: "interview", label: "Interview", dot: "bg-amber-400", top: "border-t-amber-400/60" },
  { id: "offer", label: "Offer", dot: "bg-emerald-400", top: "border-t-emerald-400/60" },
  { id: "rejected", label: "Rejected", dot: "bg-rose-400", top: "border-t-rose-400/60" },
];

function scoreColor(score: number) {
  if (score >= 70) return "bg-primary text-primary-foreground";
  if (score >= 40) return "bg-amber-500 text-white";
  return "bg-destructive text-white";
}

function AppCard({
  app, onOpen, onDelete, overlay = false,
}: {
  app: ApplicationRecord;
  onOpen?: () => void;
  onDelete?: () => void;
  overlay?: boolean;
}) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `app-${app.id}`,
    data: { app },
    disabled: overlay,
  });

  return (
    <div
      ref={overlay ? undefined : setNodeRef}
      {...(overlay ? {} : attributes)}
      {...(overlay ? {} : listeners)}
      onClick={onOpen}
      className={`bezel-outer cursor-grab active:cursor-grabbing ${isDragging ? "opacity-30" : ""} ${overlay ? "rotate-2 shadow-xl" : ""}`}
    >
      <div className="bezel-inner !p-3 space-y-1.5">
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-semibold leading-tight">{app.job_title}</p>
          {app.ats_score > 0 && (
            <span className={`text-xs font-bold px-1.5 py-0.5 rounded shrink-0 ${scoreColor(app.ats_score)}`}>
              {app.ats_score}%
            </span>
          )}
        </div>
        {app.company && <p className="text-xs text-muted-foreground">{app.company}</p>}
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          {app.location && (
            <span className="flex items-center gap-1 truncate">
              <MapPin className="size-3 shrink-0" />{app.location}
            </span>
          )}
          <span className="ml-auto shrink-0">{timeAgo(app.updated_at)}</span>
        </div>
        <div className="flex items-center gap-1 pt-0.5">
          {app.cover_letter && <MessageSquareText className="size-3 text-muted-foreground" />}
          {app.optimized_cv && <FileText className="size-3 text-muted-foreground" />}
          {app.notes && <StickyNote className="size-3 text-muted-foreground" />}
          <div className="flex-1" />
          {app.job_url && (
            <a href={app.job_url} target="_blank" rel="noopener noreferrer"
              onClick={e => e.stopPropagation()} onPointerDown={e => e.stopPropagation()}
              className="text-muted-foreground hover:text-foreground transition-colors">
              <ExternalLink className="size-3.5" />
            </a>
          )}
          {onDelete && (
            <button
              onClick={e => { e.stopPropagation(); onDelete(); }}
              onPointerDown={e => e.stopPropagation()}
              className="text-muted-foreground hover:text-destructive transition-colors">
              <Trash2 className="size-3.5" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function Column({
  col, apps, onOpen, onDelete,
}: {
  col: (typeof COLUMNS)[number];
  apps: ApplicationRecord[];
  onOpen: (a: ApplicationRecord) => void;
  onDelete: (a: ApplicationRecord) => void;
}) {
  const { setNodeRef, isOver } = useDroppable({ id: col.id });
  return (
    <div
      ref={setNodeRef}
      className={`flex flex-col gap-2 rounded-xl border border-t-2 p-2.5 min-h-[200px] transition-colors ${col.top} ${
        isOver ? "border-primary/60 bg-primary/5" : "border-border bg-muted/20"
      }`}
    >
      <div className="flex items-center gap-2 px-1">
        <span className={`size-2 rounded-full ${col.dot}`} />
        <p className="ops-label">{col.label}</p>
        <span className="ml-auto text-xs text-muted-foreground">{apps.length}</span>
      </div>
      {apps.map(a => (
        <AppCard key={a.id} app={a} onOpen={() => onOpen(a)} onDelete={() => onDelete(a)} />
      ))}
    </div>
  );
}

function NotesEditor({ app }: { app: ApplicationRecord }) {
  const qc = useQueryClient();
  const [notes, setNotes] = useState(app.notes ?? "");
  const dirty = notes !== (app.notes ?? "");

  const notesMut = useMutation({
    mutationFn: () => updateApplication(app.id, { notes }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications"] });
      toast.success("Notes saved");
    },
    onError: (e: Error) => toast.error("Save failed", { description: e.message }),
  });

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-semibold flex items-center gap-1.5">
        <StickyNote className="size-4 text-primary" /> Notes
      </h4>
      <Textarea
        value={notes}
        onChange={e => setNotes(e.target.value)}
        placeholder="Recruiter name, salary discussed, next steps, feedback..."
        className="bg-muted/50 border-border text-sm min-h-[80px]"
      />
      {dirty && (
        <button onClick={() => notesMut.mutate()} disabled={notesMut.isPending}
          className="inline-flex items-center gap-1.5 rounded-md bg-primary hover:bg-primary/90 disabled:opacity-50 text-primary-foreground text-xs font-medium h-8 px-3 transition-colors">
          {notesMut.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Check className="size-3.5" />}
          Save notes
        </button>
      )}
    </div>
  );
}

function DetailDialog({
  app, onClose, onCopy, copied,
}: {
  app: ApplicationRecord | null;
  onClose: () => void;
  onCopy: (text: string, id: string) => void;
  copied: string | null;
}) {
  return (
    <Dialog open={!!app} onOpenChange={o => !o && onClose()}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        {app && (
          <>
            <DialogHeader>
              <DialogTitle>{app.job_title}</DialogTitle>
              <DialogDescription>
                {[app.company, app.location].filter(Boolean).join(" · ")}
                {app.ats_score > 0 && ` · ATS ${app.ats_score}%`}
              </DialogDescription>
            </DialogHeader>
            {app.optimized_cv && (
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold flex items-center gap-1.5">
                    <FileText className="size-4 text-primary" /> Optimized CV
                  </h4>
                  <div className="flex gap-2">
                    <button onClick={() => onCopy(app.optimized_cv!, "tracker-cv")}
                      className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1 transition-colors">
                      {copied === "tracker-cv" ? <Check className="size-3.5" /> : <Copy className="size-3.5" />}
                      {copied === "tracker-cv" ? "Copied" : "Copy"}
                    </button>
                    <button onClick={() => exportPDF(app.optimized_cv!, "optimized_cv.pdf")}
                      className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1 transition-colors">
                      <Download className="size-3.5" /> PDF
                    </button>
                  </div>
                </div>
                <CVDisplay markdown={app.optimized_cv} />
              </div>
            )}
            {app.cover_letter && (
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold flex items-center gap-1.5">
                    <MessageSquareText className="size-4 text-primary" /> Cover Letter
                  </h4>
                  <div className="flex gap-2">
                    <button onClick={() => onCopy(app.cover_letter!, "tracker-cl")}
                      className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1 transition-colors">
                      {copied === "tracker-cl" ? <Check className="size-3.5" /> : <Copy className="size-3.5" />}
                      {copied === "tracker-cl" ? "Copied" : "Copy"}
                    </button>
                    <button onClick={() => exportPDF(app.cover_letter!, "cover_letter.pdf", "letter")}
                      className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1 transition-colors">
                      <Download className="size-3.5" /> PDF
                    </button>
                  </div>
                </div>
                <p className="text-sm text-muted-foreground whitespace-pre-wrap border border-border rounded-lg p-4 bg-muted/30">
                  {app.cover_letter}
                </p>
              </div>
            )}
            {!!app.interview_questions?.length && (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold">Interview Questions ({app.interview_questions.length})</h4>
                <div className="space-y-1.5">
                  {app.interview_questions.map((q, i) => (
                    <p key={i} className="text-sm text-muted-foreground">
                      <span className="text-foreground font-medium">{i + 1}.</span> {q.question}
                    </p>
                  ))}
                </div>
              </div>
            )}
            {!app.optimized_cv && !app.cover_letter && !app.interview_questions?.length && (
              <p className="text-sm text-muted-foreground">
                No documents attached. Run the ATS pipeline for this job and save the results to keep the optimized CV and cover letter here.
              </p>
            )}
            <NotesEditor key={app.id} app={app} />
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}

export function ApplicationTracker() {
  const qc = useQueryClient();
  const [active, setActive] = useState<ApplicationRecord | null>(null);
  const [detail, setDetail] = useState<ApplicationRecord | null>(null);
  const [copied, setCopied] = useState<string | null>(null);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  const { data: apps, isLoading } = useQuery({
    queryKey: ["applications"],
    queryFn: () => listApplications(),
  });
  const { data: stats } = useQuery({
    queryKey: ["application-stats"],
    queryFn: () => getApplicationStats(),
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["applications"] });
    qc.invalidateQueries({ queryKey: ["application-stats"] });
  };

  const moveMut = useMutation({
    mutationFn: ({ id, status }: { id: number; status: ApplicationStatus }) =>
      updateApplication(id, { status }),
    onMutate: async ({ id, status }) => {
      await qc.cancelQueries({ queryKey: ["applications"] });
      const prev = qc.getQueryData<ApplicationRecord[]>(["applications"]);
      qc.setQueryData<ApplicationRecord[]>(["applications"], old =>
        old?.map(a => (a.id === id ? { ...a, status } : a)) ?? []);
      return { prev };
    },
    onError: (e: Error, _vars, ctx) => {
      if (ctx?.prev) qc.setQueryData(["applications"], ctx.prev);
      toast.error("Move failed", { description: e.message });
    },
    onSettled: invalidate,
  });

  const deleteMut = useMutation({
    mutationFn: (id: number) => deleteApplication(id),
    onSuccess: () => { toast.success("Application removed"); invalidate(); },
    onError: (e: Error) => toast.error("Delete failed", { description: e.message }),
  });

  const onDragStart = (e: DragStartEvent) => {
    setActive((e.active.data.current?.app as ApplicationRecord) ?? null);
  };

  const onDragEnd = (e: DragEndEvent) => {
    setActive(null);
    const app = e.active.data.current?.app as ApplicationRecord | undefined;
    const target = e.over?.id as ApplicationStatus | undefined;
    if (app && target && target !== app.status && COLUMNS.some(c => c.id === target)) {
      moveMut.mutate({ id: app.id, status: target });
    }
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    toast.success("Copied!", { duration: 1500 });
    setTimeout(() => setCopied(null), 1500);
  };

  const statCards = [
    { label: "Total", value: stats?.total ?? 0, color: "text-foreground" },
    { label: "Interviews", value: stats?.interviews ?? 0, color: "text-amber-400" },
    { label: "Offers", value: stats?.offers ?? 0, color: "text-emerald-400" },
    { label: "Avg ATS", value: stats?.avg_ats_score ? `${stats.avg_ats_score}%` : "—", color: "text-primary" },
  ];

  return (
    <div className="space-y-5">
      <OpsHeading
        index="04"
        title="Application Tracker"
        icon={<Kanban className="text-primary size-[18px]" />}
        status={stats?.total ? `${stats.total} expedientes` : undefined}
        actions={!!apps?.length && (
          <button
            onClick={async () => {
              try { await exportApplicationsCSV(); toast.success("CSV downloaded"); }
              catch (e) { toast.error("Export failed", { description: (e as Error).message }); }
            }}
            className="inline-flex items-center gap-1.5 rounded-md text-sm text-muted-foreground hover:text-foreground border border-border bg-muted/50 hover:bg-muted h-8 px-3 transition-colors">
            <FileSpreadsheet className="size-3.5" /> Export CSV
          </button>
        )}
      />

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 max-w-2xl">
        {statCards.map(s => (
          <div key={s.label} className="panel hud-corners px-4 py-3">
            <p className="ops-label">{s.label}</p>
            <p className={`font-display text-xl font-bold mt-0.5 ${s.color}`}>{s.value}</p>
          </div>
        ))}
      </div>

      {/* Board */}
      {isLoading ? (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
          {COLUMNS.map(c => <Skeleton key={c.id} className="h-48 rounded-xl" />)}
        </div>
      ) : !apps?.length ? (
        <div className="text-center py-16 border border-dashed border-border rounded-xl">
          <Kanban className="size-12 text-muted-foreground/20 mx-auto mb-4" />
          <p className="text-base text-muted-foreground">No applications tracked yet</p>
          <p className="text-sm text-muted-foreground/70 mt-1">
            Save jobs from the Job Finder, or save pipeline results from the ATS Optimizer
          </p>
        </div>
      ) : (
        <DndContext sensors={sensors} onDragStart={onDragStart} onDragEnd={onDragEnd}>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3 items-start">
            {COLUMNS.map(col => (
              <Column
                key={col.id}
                col={col}
                apps={apps.filter(a => a.status === col.id)}
                onOpen={a => setDetail(a)}
                onDelete={a => deleteMut.mutate(a.id)}
              />
            ))}
          </div>
          <DragOverlay>{active && <AppCard app={active} overlay />}</DragOverlay>
        </DndContext>
      )}

      <DetailDialog app={detail} onClose={() => setDetail(null)} onCopy={copyToClipboard} copied={copied} />
    </div>
  );
}
