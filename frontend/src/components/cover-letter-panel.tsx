"use client";

import { SmartDoc } from "@/components/icons/ai-icons";
import { Textarea } from "@/components/ui/textarea";
import { Copy, Download, Check } from "lucide-react";

interface CoverLetterPanelProps {
  text: string;
  onCopy: () => void;
  copied: boolean;
  onExportPDF: () => void;
  onEdit?: (text: string) => void;
}

export function CoverLetterPanel({
  text,
  onCopy,
  copied,
  onExportPDF,
  onEdit,
}: CoverLetterPanelProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <SmartDoc size={18} glow />
          <span className="font-display text-base font-semibold tracking-wide uppercase">Cover Letter</span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={onCopy}
            className="inline-flex items-center gap-1 rounded-md border border-border bg-card/50 px-2.5 py-1 text-xs text-muted-foreground hover:text-foreground hover:border-primary/40 transition-colors"
          >
            {copied ? (
              <Check className="size-3 text-emerald-400" />
            ) : (
              <Copy className="size-3" />
            )}
            {copied ? "Copied" : "Copy"}
          </button>
          <button
            onClick={onExportPDF}
            className="inline-flex items-center gap-1 rounded-md border border-border bg-card/50 px-2.5 py-1 text-xs text-muted-foreground hover:text-foreground hover:border-primary/40 transition-colors"
          >
            <Download className="size-3" />
            PDF
          </button>
        </div>
      </div>

      <Textarea
        value={text}
        readOnly={!onEdit}
        onChange={(e) => onEdit?.(e.target.value)}
        className="bg-card/50 text-sm min-h-[140px] resize-y"
        placeholder="Your cover letter will appear here..."
      />
    </div>
  );
}
