"use client";

import { AnimatedCircularProgressBar } from "@/components/ui/animated-circular-progress-bar";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { CheckCircle, AlertTriangle, Check } from "lucide-react";

interface ATSScoreCardProps {
  score: number;
  breakdown: Record<string, number> | null;
  flags: string[];
  matched: string[];
  missing: string[];
  weaknesses: string[];
  strengths?: string[];
  language?: "es" | "en";
  onCopy: (text: string, id: string) => void;
  copied: string | null;
}

// Points each category contributes to the 100-point total
const CATEGORY_WEIGHT: Record<string, number> = {
  keywords: 30, format: 15, action_verbs: 10, metrics: 10, structure: 10,
  skills_depth: 10, contact: 5, dates: 5, length: 5,
};

const UI = {
  es: {
    score_label: "Compatibilidad ATS",
    score_desc: "Probabilidad de que tu CV pase los filtros automáticos antes de que lo lea un humano.",
    verdict_high: "Sólido — pasa la mayoría de los filtros ATS",
    verdict_mid: "Mejorable — riesgo en filtros estrictos",
    verdict_low: "Riesgo alto de rechazo automático",
    breakdown: "Desglose del puntaje",
    breakdown_desc: "Cada barra muestra cuánto cumplís en esa categoría. El peso indica cuántos puntos aporta al total de 100.",
    matched_title: "Keywords encontradas",
    matched_desc: "Términos del aviso que ya están en tu CV — es lo primero que filtra un ATS. Click para copiar.",
    missing_title: "Keywords a agregar",
    missing_desc: "Aparecen en el aviso pero no en tu CV. Sumalas solo si realmente tenés esa experiencia.",
    strengths: "Fortalezas",
    strengths_desc: "Lo que tu CV ya hace bien frente a este aviso",
    recs: "Recomendaciones",
    recs_desc: "Cambios concretos para subir el puntaje",
    add_cv: "Agregá a tu CV:",
    none: "Ninguna",
    no_jd_title: "Sin keywords del aviso",
    no_jd: "Este aviso no trajo descripción ni requisitos legibles, así que el match por keywords no se evaluó (esa categoría quedó en neutro, 15/30 pts). Abrí el aviso original con el botón ↗ de la card para ver los requisitos reales, o elegí un aviso con descripción para un análisis completo.",
    no_strengths: "Sin fortalezas detectadas todavía",
    no_issues: "Sin problemas detectados",
    pts: "pts",
    cats: {
      keywords: ["Keywords", "Coincidencia con los términos del aviso"],
      format: ["Formato", "Secciones estándar: experiencia, educación, skills, resumen"],
      action_verbs: ["Verbos de acción", "Bullets que arrancan con verbos fuertes (Lideré, Automaticé…)"],
      metrics: ["Métricas", "Logros con números: porcentajes, montos, cantidades"],
      structure: ["Estructura", "Viñetas y secciones claras que el ATS pueda parsear"],
      skills_depth: ["Skills", "Cantidad de habilidades en una sección dedicada"],
      contact: ["Contacto", "Email, teléfono, LinkedIn y portfolio detectables"],
      dates: ["Fechas", "Rangos explícitos en la experiencia (2022 – Actualidad)"],
      length: ["Extensión", "Largo adecuado: ni muy corto ni inflado"],
    } as Record<string, [string, string]>,
  },
  en: {
    score_label: "ATS Compatibility",
    score_desc: "How likely your CV is to pass automated filters before a human reads it.",
    verdict_high: "Solid — passes most ATS filters",
    verdict_mid: "Improvable — at risk with strict filters",
    verdict_low: "High risk of automated rejection",
    breakdown: "Score breakdown",
    breakdown_desc: "Each bar shows how well you meet that category. The weight is how many points it adds to the 100 total.",
    matched_title: "Keywords found",
    matched_desc: "JD terms already present in your CV — the first thing an ATS filters by. Click to copy.",
    missing_title: "Keywords to add",
    missing_desc: "Present in the JD but not in your CV. Add them only if you truly have that experience.",
    strengths: "Strengths",
    strengths_desc: "What your CV already does well for this posting",
    recs: "Recommendations",
    recs_desc: "Concrete changes to raise the score",
    add_cv: "Add to your CV:",
    none: "None",
    no_jd_title: "No JD keywords",
    no_jd: "This posting had no readable description or requirements, so the keyword match wasn't evaluated (that category was scored neutral, 15/30 pts). Open the original posting with the ↗ button on the job card to check real requirements, or pick a posting with a description for a full analysis.",
    no_strengths: "No strengths detected yet",
    no_issues: "No issues detected",
    pts: "pts",
    cats: {
      keywords: ["Keywords", "Match against the job posting's terms"],
      format: ["Format", "Standard sections: experience, education, skills, summary"],
      action_verbs: ["Action verbs", "Bullets starting with strong verbs (Led, Automated…)"],
      metrics: ["Metrics", "Achievements with numbers: percentages, amounts, counts"],
      structure: ["Structure", "Bullet points and clear sections an ATS can parse"],
      skills_depth: ["Skills", "Number of skills in a dedicated section"],
      contact: ["Contact", "Detectable email, phone, LinkedIn and portfolio"],
      dates: ["Dates", "Explicit ranges in experience (2022 – Present)"],
      length: ["Length", "Right length: not too short, not bloated"],
    } as Record<string, [string, string]>,
  },
};

export function ATSScoreCard({
  score,
  breakdown,
  flags,
  matched,
  missing,
  weaknesses,
  strengths = [],
  language = "es",
  onCopy,
  copied,
}: ATSScoreCardProps) {
  const t = UI[language] ?? UI.es;

  // Flags and weaknesses overlap (both warn about verbs/metrics) — dedupe by topic
  const seen = new Set<string>();
  const recommendations = [...flags, ...weaknesses].filter((r) => {
    const topic = r.toLowerCase().replace(/[^a-záéíóúñ ]/gi, "").slice(0, 18);
    if (seen.has(topic)) return false;
    seen.add(topic);
    return true;
  });

  const gaugeColor =
    score >= 70 ? "oklch(0.76 0.16 65)" : score >= 40 ? "#f59e0b" : "oklch(0.65 0.2 25)";
  const verdict = score >= 70 ? t.verdict_high : score >= 40 ? t.verdict_mid : t.verdict_low;
  const verdictCls = score >= 70 ? "text-primary" : score >= 40 ? "text-amber-400" : "text-destructive";

  return (
    <div className="space-y-4">
      {/* Score + Breakdown row */}
      <div className="grid grid-cols-2 gap-4">
        <div className="flex flex-col items-center justify-center gap-3 panel hud-corners p-6">
          <AnimatedCircularProgressBar
            value={score}
            gaugePrimaryColor={gaugeColor}
            gaugeSecondaryColor="oklch(0.25 0.01 285)"
            className="score-glow"
          />
          <div className="text-center space-y-1.5">
            <p className="ops-label">{t.score_label}</p>
            <p className={`font-display text-sm font-semibold ${verdictCls}`}>{verdict}</p>
            <p className="text-xs text-muted-foreground leading-relaxed max-w-[26ch] mx-auto">
              {t.score_desc}
            </p>
          </div>
        </div>

        <div className="panel hud-corners p-4">
          <p className="ops-label mb-1">{t.breakdown}</p>
          <p className="text-[11px] text-muted-foreground mb-3 leading-snug">{t.breakdown_desc}</p>
          <div className="space-y-2">
            {breakdown ? (
              Object.entries(breakdown).map(([key, val]) => {
                const [label, desc] = t.cats[key] ?? [key, ""];
                const pct = Math.min(Math.max(val, 0), 100);
                return (
                  <div key={key} title={desc}>
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="text-xs text-foreground/90">{label}</span>
                      <span className="ops-value text-[10px] text-muted-foreground">
                        {Math.round(pct)}% · {CATEGORY_WEIGHT[key] ?? ""} {t.pts}
                      </span>
                    </div>
                    <p className="text-[10px] text-muted-foreground/70 leading-snug mb-1">{desc}</p>
                    <Progress value={pct} className="h-1.5 [&>div]:bg-primary" />
                  </div>
                );
              })
            ) : (
              <p className="text-xs text-muted-foreground">—</p>
            )}
          </div>
        </div>
      </div>

      {/* Keywords row — collapses to one informative panel when the JD gave us nothing */}
      {matched.length === 0 && missing.length === 0 ? (
        <div className="panel hud-corners p-4 mt-4 border-amber-500/30">
          <div className="flex items-center gap-2 mb-1.5">
            <AlertTriangle className="size-4 text-amber-400" />
            <p className="text-sm font-medium text-amber-400">{t.no_jd_title}</p>
          </div>
          <p className="text-sm text-muted-foreground leading-relaxed">{t.no_jd}</p>
        </div>
      ) : (
      <div className="grid grid-cols-2 gap-4 mt-4">
        <div className="panel hud-corners p-4">
          <div className="flex items-center gap-2 mb-1">
            <CheckCircle className="size-4 text-emerald-400" />
            <p className="text-sm font-medium text-emerald-400">
              {t.matched_title} ({matched.length})
            </p>
          </div>
          <p className="text-[11px] text-muted-foreground mb-3 leading-snug">{t.matched_desc}</p>
          <div className="flex flex-wrap gap-1.5">
            {matched.length === 0 ? (
              <p className="text-xs text-muted-foreground">{t.none}</p>
            ) : (
              matched.map((k, i) => (
                <button key={i} onClick={() => onCopy(k, `m-${i}`)} className="group cursor-pointer">
                  <Badge
                    variant="outline"
                    className="text-xs py-0.5 px-2 border-emerald-400/30 text-emerald-400 hover:bg-emerald-400/10 transition-colors"
                  >
                    {copied === `m-${i}` ? <Check className="size-2.5 mr-0.5" /> : null}
                    {k}
                  </Badge>
                </button>
              ))
            )}
          </div>
        </div>

        <div className="panel hud-corners p-4">
          <div className="flex items-center gap-2 mb-1">
            <AlertTriangle className="size-4 text-amber-400" />
            <p className="text-sm font-medium text-amber-400">
              {t.missing_title} ({missing.length})
            </p>
          </div>
          <p className="text-[11px] text-muted-foreground mb-3 leading-snug">{t.missing_desc}</p>
          <div className="flex flex-wrap gap-1.5">
            {missing.length === 0 ? (
              <p className="text-xs text-muted-foreground">{t.none}</p>
            ) : (
              missing.map((k, i) => (
                <button key={i} onClick={() => onCopy(k, `k-${i}`)} className="group cursor-pointer">
                  <Badge
                    variant="outline"
                    className="text-xs py-0.5 px-2 border-amber-400/30 text-amber-400 hover:bg-amber-400/10 transition-colors"
                  >
                    {copied === `k-${i}` ? <Check className="size-2.5 mr-0.5" /> : null}
                    {k}
                  </Badge>
                </button>
              ))
            )}
          </div>
        </div>
      </div>
      )}

      {/* Strengths + Recommendations */}
      <div className="mt-4 grid grid-cols-2 gap-4">
        <div className="panel hud-corners p-5">
          <p className="ops-label mb-1 text-emerald-400">{t.strengths}</p>
          <p className="text-[11px] text-muted-foreground mb-3 leading-snug">{t.strengths_desc}</p>
          {strengths.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t.no_strengths}</p>
          ) : (
            <ul className="space-y-2">
              {strengths.map((s, i) => (
                <li key={`str-${i}`} className="flex items-start gap-2 text-sm text-muted-foreground">
                  <span className="text-emerald-400 shrink-0 mt-0.5">{"▸"}</span>
                  {s}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="panel hud-corners p-5">
          <p className="ops-label mb-1">{t.recs}</p>
          <p className="text-[11px] text-muted-foreground mb-3 leading-snug">{t.recs_desc}</p>
          {recommendations.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t.no_issues}</p>
          ) : (
            <ul className="space-y-2">
              {recommendations.map((r, i) => (
                <li key={`rec-${i}`} className="flex items-start gap-2 text-sm text-muted-foreground">
                  <span className="text-primary shrink-0 mt-0.5">{"▶"}</span>
                  {r}
                </li>
              ))}
            </ul>
          )}
          {missing.length > 0 && (
            <p className="mt-4 text-sm text-muted-foreground">
              <span className="text-primary font-medium">{t.add_cv} </span>
              {missing.slice(0, 5).join(", ")}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
