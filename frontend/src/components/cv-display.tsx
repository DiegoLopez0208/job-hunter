"use client";

import { Badge } from "@/components/ui/badge";

function parseSkills(text: string): { category: string; skills: string[] }[] {
  const result: { category: string; skills: string[] }[] = [];
  const parts = text.split(/\s*\|\s*/);
  for (const part of parts) {
    const colon = part.indexOf(":");
    if (colon > 0) {
      const category = part.slice(0, colon).trim();
      const skills = part.slice(colon + 1).split(/,\s*/).map(s => s.trim()).filter(Boolean);
      if (skills.length > 0) result.push({ category, skills });
    } else if (part.trim()) {
      result.push({ category: "", skills: part.split(/,\s*/).map(s => s.trim()).filter(Boolean) });
    }
  }
  return result;
}

function parseBullets(text: string): string[] {
  return text.split("\n").filter(line => line.trim().startsWith("-")).map(line => line.trim().replace(/^-\s*/, ""));
}

function isSkillsSection(title: string): boolean {
  const t = title.toLowerCase().trim();
  return t.includes("skill") || t.includes("tecn") || t.includes("herramient") || t.includes("tools");
}

function renderSection(title: string, content: string) {
  const normalizedTitle = title.toLowerCase().trim().replace(/^#+\s*/, "");

  if (isSkillsSection(normalizedTitle)) {
    const categories = parseSkills(content);
    if (categories.length > 0) {
      return (
        <div key={title} className="mb-5">
          <div className="flex items-center gap-2 mb-2">
            <span className="ops-value text-primary/60 text-[10px]">▸</span>
            <h4 className="font-display text-sm font-semibold text-foreground tracking-wide uppercase">{title.replace(/^#+\s*/, "")}</h4>
          </div>
          <div className="space-y-2">
            {categories.map((cat, i) => (
              <div key={i}>
                {cat.category && <span className="text-xs font-medium text-primary">{cat.category}: </span>}
                <span className="text-xs text-muted-foreground">{cat.skills.join(", ")}</span>
              </div>
            ))}
          </div>
        </div>
      );
    }
  }

  const bullets = parseBullets(content);
  if (bullets.length > 0) {
    return (
      <div key={title} className="mb-5">
        <div className="flex items-center gap-2 mb-2">
          <span className="ops-value text-primary/60 text-[10px]">▸</span>
          <h4 className="font-display text-sm font-semibold text-foreground tracking-wide uppercase">{title.replace(/^#+\s*/, "")}</h4>
        </div>
        <ul className="space-y-1.5">
          {bullets.map((b, i) => (
            <li key={i} className="text-sm text-foreground/80 flex items-start gap-2 pl-1">
              <span className="text-primary mt-1.5 shrink-0">•</span>
              <span className="leading-relaxed">{b}</span>
            </li>
          ))}
        </ul>
      </div>
    );
  }

  return (
    <div key={title} className="mb-5">
      <div className="flex items-center gap-2 mb-2">
        <span className="ops-value text-primary/60 text-[10px]">▸</span>
        <h4 className="font-display text-sm font-semibold text-foreground tracking-wide uppercase">{title.replace(/^#+\s*/, "")}</h4>
      </div>
      <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">{content.trim()}</p>
    </div>
  );
}

export function CVDisplay({ markdown }: { markdown: string }) {
  if (!markdown || markdown.length < 10) return null;

  const lines = markdown.split("\n");
  const sections: { title: string; content: string }[] = [];
  let currentTitle = "";
  let currentContent: string[] = [];

  const isHeaderTitle = (t: string) => /^#\s/.test(t);

  for (const line of lines) {
    if (line.trim().startsWith("## ")) {
      if (currentTitle && (currentContent.length > 0 || isHeaderTitle(currentTitle))) {
        sections.push({ title: currentTitle, content: currentContent.join("\n") });
      }
      currentTitle = line.trim();
      currentContent = [];
    } else if (line.trim().startsWith("# ") && !currentTitle) {
      currentTitle = line.trim();
    } else if (currentTitle) {
      currentContent.push(line);
    }
  }
  if (currentTitle && (currentContent.length > 0 || isHeaderTitle(currentTitle))) {
    sections.push({ title: currentTitle, content: currentContent.join("\n") });
  }

  // Profile header: a leading "# Name" block with contact lines below it
  let header: { name: string; contact: string[] } | null = null;
  let body = sections;
  if (sections.length > 0 && isHeaderTitle(sections[0].title)) {
    header = {
      name: sections[0].title.replace(/^#\s*/, ""),
      contact: sections[0].content.split("\n").map(l => l.trim()).filter(Boolean),
    };
    body = sections.slice(1);
  }

  if (!header && body.length === 0) {
    return (
      <div className="panel hud-corners p-5">
        <p className="text-sm text-foreground/80 whitespace-pre-wrap leading-relaxed">{markdown}</p>
      </div>
    );
  }

  return (
    <div className="panel hud-corners p-5">
      {header && (
        <div className="text-center pb-4 mb-5 border-b border-border">
          <h2 className="font-display text-xl font-bold tracking-wide">{header.name}</h2>
          {header.contact.map((line, i) =>
            /@|\+\d|linkedin\.|github\.|www\./.test(line) ? (
              <p key={i} className="ops-value text-[11px] text-muted-foreground mt-1.5">{line}</p>
            ) : (
              <p key={i} className="font-display text-sm font-semibold text-primary tracking-wide mt-1">{line}</p>
            )
          )}
        </div>
      )}
      {body.map(({ title, content }) => renderSection(title, content))}
    </div>
  );
}
