"use client";

import { useState } from "react";
import { adaptCVPDF, exportPDF } from "@/lib/api";
import { toast } from "sonner";
import type { JobResult } from "@/lib/types";
import { Download, Loader2, ChevronDown } from "lucide-react";

interface PDFDownloadMenuProps {
  /** Original full CV text — best source for the adaptation */
  cvText: string;
  /** Optimized CV markdown, used as fallback source / plain export */
  fallbackText: string;
  job: JobResult | null;
  keywords: string[];
}

const LANG_LABEL = { es: "Español", en: "English" } as const;

/**
 * Single "Download PDF" action: generates the job-tailored CV in the chosen
 * language (translating if needed). Replaces the old separate Download /
 * Adapted PDF buttons, which did nearly the same thing.
 */
export function PDFDownloadMenu({ cvText, fallbackText, job, keywords }: PDFDownloadMenuProps) {
  const [open, setOpen] = useState(false);
  const [generating, setGenerating] = useState<"es" | "en" | null>(null);

  const run = async (langs: ("es" | "en")[]) => {
    setOpen(false);
    const modelId = typeof window !== "undefined"
      ? localStorage.getItem("job-hunter-llm") || undefined
      : undefined;

    // Without a selected job there is nothing to tailor — plain export
    if (!job) {
      try {
        await exportPDF(fallbackText, "optimized_cv.pdf");
        toast.success("PDF downloaded");
      } catch (e) {
        toast.error("PDF failed", { description: (e as Error).message });
      }
      return;
    }

    for (const lg of langs) {
      setGenerating(lg);
      toast.info(`Generando PDF ${LANG_LABEL[lg]}…`, {
        description: "La adaptación con IA puede tardar ~1 minuto",
      });
      try {
        await adaptCVPDF({
          cv_text: cvText || fallbackText,
          job_title: job.title,
          company: job.company,
          jd_keywords: keywords,
          job_description: job.description || "",
          language: lg,
          optimized_summary: "",
          model_id: modelId,
        });
        toast.success(`PDF ${LANG_LABEL[lg]} listo`);
      } catch (e) {
        toast.error(`PDF ${LANG_LABEL[lg]} failed`, { description: (e as Error).message });
      }
    }
    setGenerating(null);
  };

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        disabled={generating !== null}
        className="inline-flex items-center gap-1.5 rounded-md bg-primary hover:bg-primary/90 disabled:opacity-60 text-primary-foreground text-sm font-medium h-8 px-3 transition-all duration-200"
      >
        {generating ? (
          <>
            <Loader2 className="size-4 animate-spin" />
            {LANG_LABEL[generating]}…
          </>
        ) : (
          <>
            <Download className="size-4" />
            Download PDF
            <ChevronDown className={`size-3.5 transition-transform ${open ? "rotate-180" : ""}`} />
          </>
        )}
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 top-full mt-1.5 z-50 min-w-44 py-1 rounded-lg border border-border bg-popover shadow-xl">
            <p className="ops-label px-3 py-1.5">Idioma del CV</p>
            <button
              onClick={() => run(["es"])}
              className="flex items-center gap-2 w-full px-3 py-1.5 text-sm text-left text-foreground hover:bg-muted transition-colors"
            >
              <span className="ops-value text-[10px] text-primary/70">ES</span> Español
            </button>
            <button
              onClick={() => run(["en"])}
              className="flex items-center gap-2 w-full px-3 py-1.5 text-sm text-left text-foreground hover:bg-muted transition-colors"
            >
              <span className="ops-value text-[10px] text-primary/70">EN</span> English
            </button>
            <button
              onClick={() => run(["es", "en"])}
              className="flex items-center gap-2 w-full px-3 py-1.5 text-sm text-left text-foreground hover:bg-muted transition-colors border-t border-border"
            >
              <span className="ops-value text-[10px] text-primary/70">2×</span> Ambos (ES + EN)
            </button>
          </div>
        </>
      )}
    </div>
  );
}
