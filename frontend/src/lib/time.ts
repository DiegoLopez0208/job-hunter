export function timeAgo(dateStr: string): string {
  if (!dateStr) return "";
  try {
    const date = new Date(dateStr);
    const now = new Date();
    const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);
    if (seconds < 60) return "just now";
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    if (days < 7) return `${days}d ago`;
    const weeks = Math.floor(days / 7);
    if (weeks < 4) return `${weeks}w ago`;
    const months = Math.floor(days / 30);
    if (months < 12) return `${months}mo ago`;
    return `${Math.floor(months / 12)}y ago`;
  } catch {
    return "";
  }
}

export function sourceColor(source: string): string {
  switch (source.toLowerCase()) {
    case "linkedin": return "src-linkedin";
    case "bumeran": return "src-bumeran";
    case "computrabajo": return "src-computrabajo";
    case "remotive": return "src-remotive";
    case "greenhouse": return "src-greenhouse";
    case "lever": return "src-lever";
    default: return "src-default";
  }
}

export function categoryColor(cat: string): string {
  switch (cat) {
    case "technical": return "bg-cyan-500/10 text-cyan-400 border-cyan-500/30";
    case "behavioral": return "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
    case "culture_fit": return "bg-primary/10 text-primary border-primary/30";
    default: return "bg-muted text-muted-foreground border-border";
  }
}
