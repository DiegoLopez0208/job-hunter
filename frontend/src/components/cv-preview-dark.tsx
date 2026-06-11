"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Copy, Download, Loader2 } from "lucide-react";

interface CVPreviewDarkProps {
  data: {
    name: string;
    contact: { email: string; phone: string; location: string; linkedin: string };
    summary: string;
    experience: { title: string; company: string; location?: string; dates: string; bullets: string[] }[];
    education: { degree: string; school: string; year: string; details: string }[];
    skills: string[] | Record<string, string[]>;
    languages: string[];
    certifications: string[];
  };
  onDownload: () => void;
  onCopy: () => void;
  copied: boolean;
  downloading: boolean;
}

export function CVPreviewDark({
  data,
  onDownload,
  onCopy,
  copied,
  downloading,
}: CVPreviewDarkProps) {
  const { name, contact, summary, experience, education, skills, languages, certifications } = data;

  const contactItems = [
    contact.email,
    contact.phone,
    contact.location,
    contact.linkedin,
  ].filter(Boolean);

  const isSkillsMap = skills && !Array.isArray(skills);

  return (
    <div className="bg-card border border-border rounded-xl overflow-hidden shadow-lg">
      <div className="bg-gradient-to-r from-card to-primary/10 px-6 py-5 text-center">
        <h1 className="text-xl font-bold text-foreground">{name}</h1>
        <div className="flex flex-wrap justify-center gap-x-2 text-sm text-muted-foreground mt-1">
          {contactItems.map((item, i) => (
            <span key={i} className="flex items-center gap-2">
              {i > 0 && <span className="text-border">|</span>}
              {item === contact.linkedin ? (
                <span className="text-primary">{item}</span>
              ) : (
                <span>{item}</span>
              )}
            </span>
          ))}
        </div>
      </div>

      <div className="px-6 py-5 space-y-5">
        {summary && (
          <section>
            <h3 className="ops-label text-primary border-b border-border pb-1.5 mb-2">
              Summary
            </h3>
            <p className="text-sm text-foreground/80 leading-relaxed">{summary}</p>
          </section>
        )}

        {experience.length > 0 && (
          <section>
            <h3 className="ops-label text-primary border-b border-border pb-1.5 mb-2">
              Experience
            </h3>
            <div className="space-y-4">
              {experience.map((exp, i) => (
                <div key={i}>
                  <div className="flex justify-between items-baseline">
                    <span className="text-sm font-bold text-foreground">
                      {exp.title} — {exp.company}
                    </span>
                    <span className="text-xs text-muted-foreground shrink-0 ml-2">{exp.dates}</span>
                  </div>
                  {exp.location && (
                    <p className="text-xs text-muted-foreground mt-0.5">{exp.location}</p>
                  )}
                  <ul className="mt-1.5 space-y-1">
                    {exp.bullets.map((bullet, j) => (
                      <li key={j} className="text-sm text-foreground/70 flex items-start gap-2">
                        <span className="w-1 h-1 rounded-full bg-primary mt-2 shrink-0" />
                        <span>{bullet}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        )}

        {education.length > 0 && (
          <section>
            <h3 className="ops-label text-primary border-b border-border pb-1.5 mb-2">
              Education
            </h3>
            <div className="space-y-3">
              {education.map((edu, i) => (
                <div key={i}>
                  <p className="text-sm font-bold text-foreground">{edu.degree}</p>
                  <p className="text-xs text-muted-foreground">
                    {edu.school}{edu.year ? ` — ${edu.year}` : ""}
                  </p>
                  {edu.details && (
                    <p className="text-sm text-foreground/70 mt-1">{edu.details}</p>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {skills && (Array.isArray(skills) ? skills.length > 0 : Object.keys(skills).length > 0) && (
          <section>
            <h3 className="ops-label text-primary border-b border-border pb-1.5 mb-2">
              Skills
            </h3>
            {isSkillsMap ? (
              <div className="space-y-2">
                {(Object.entries(skills as Record<string, string[]>) as [string, string[]][]).map(
                  ([category, items]) => (
                    <div key={category}>
                      <span className="text-xs font-medium text-primary">{category}: </span>
                      <span className="text-xs text-muted-foreground">{items.join(", ")}</span>
                    </div>
                  )
                )}
              </div>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {(skills as string[]).map((skill, i) => (
                  <Badge
                    key={i}
                    variant="secondary"
                    className="bg-muted text-foreground/80 rounded"
                  >
                    {skill}
                  </Badge>
                ))}
              </div>
            )}
          </section>
        )}

        {languages.length > 0 && (
          <section>
            <h3 className="ops-label text-primary border-b border-border pb-1.5 mb-2">
              Languages
            </h3>
            <p className="text-sm text-muted-foreground">{languages.join(" | ")}</p>
          </section>
        )}

        {certifications.length > 0 && (
          <section>
            <h3 className="ops-label text-primary border-b border-border pb-1.5 mb-2">
              Certifications
            </h3>
            <ul className="space-y-1">
              {certifications.map((cert, i) => (
                <li key={i} className="text-sm text-foreground/70 flex items-start gap-2">
                  <span className="w-1 h-1 rounded-full bg-primary mt-2 shrink-0" />
                  <span>{cert}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>

      <div className="bg-muted/50 border-t border-border px-6 py-3 flex gap-3">
        <Button onClick={onDownload} disabled={downloading} variant="default">
          {downloading ? <Loader2 className="animate-spin" /> : <Download />}
          {downloading ? "Downloading..." : "Download PDF"}
        </Button>
        <Button onClick={onCopy} variant="outline">
          <Copy />
          {copied ? "Copied" : "Copy"}
        </Button>
      </div>
    </div>
  );
}
