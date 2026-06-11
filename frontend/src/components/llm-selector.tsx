"use client";

import { useState, useEffect } from "react";
import { Cpu, Zap, Wifi, WifiOff } from "lucide-react";

interface ModelInfo {
  id: string;
  name: string;
  provider: string;
  tier: string;
  available: boolean;
}

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const KEY = "job-hunter-llm";

export function LLMSelector() {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [modelId, setModelId] = useState("z-ai/glm-5.1");
  const [activeModel, setActiveModel] = useState("z-ai/glm-5.1");
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem(KEY);
    if (saved) setModelId(saved);

    fetch(`${API}/models`)
      .then(r => r.json())
      .then(data => {
        if (data.models) setModels(data.models);
        if (data.active) setActiveModel(data.active);
        setLoaded(true);
      })
      .catch(() => setLoaded(true));
  }, []);

  const handleChange = (id: string) => {
    setModelId(id);
    localStorage.setItem(KEY, id);
  };

  const current = models.find(m => m.id === modelId);

  const freeModels = models.filter(m => m.tier === "free");
  const premiumModels = models.filter(m => m.tier === "premium");

  return (
    <div className="space-y-1">
      <label className="ops-label">Model</label>
      {!loaded ? (
        <div className="text-xs text-muted-foreground animate-pulse">Loading models...</div>
      ) : models.length > 0 ? (
        <select
          value={modelId}
          onChange={e => handleChange(e.target.value)}
          className="w-full bg-muted border border-border rounded-lg text-xs py-1.5 px-2 text-foreground focus:outline-none focus:border-primary/50"
        >
          {freeModels.length > 0 && (
            <optgroup label="Free Tier">
              {freeModels.map(m => (
                <option key={m.id} value={m.id} disabled={!m.available}>
                  {m.name} {!m.available && "(no key)"}
                </option>
              ))}
            </optgroup>
          )}
          {premiumModels.length > 0 && (
            <optgroup label="Premium">
              {premiumModels.map(m => (
                <option key={m.id} value={m.id} disabled={!m.available}>
                  {m.name} ✨ {!m.available && "(no key)"}
                </option>
              ))}
            </optgroup>
          )}
        </select>
      ) : (
        <select
          value={modelId}
          onChange={e => handleChange(e.target.value)}
          className="w-full bg-muted border border-border rounded-lg text-xs py-1.5 px-2 text-foreground focus:outline-none focus:border-primary/50"
        >
          <optgroup label="Free Tier">
            <option value="z-ai/glm-5.1">GLM-5.1</option>
            <option value="qwen/qwen3.5-122b-a10b">Qwen 3.5 122B</option>
          </optgroup>
          <optgroup label="Premium">
            <option value="deepseek-v4-pro">DeepSeek V4 Pro ✨</option>
          </optgroup>
        </select>
      )}
      <p className="text-xs text-muted-foreground flex items-center gap-1">
        {current?.tier === "premium" ? (
          <><Zap className="size-2.5 text-primary" /> DeepSeek API</>
        ) : (
          <><Cpu className="size-2.5 text-cyan-400" /> NVIDIA NIM (Free)</>
        )}
        {current && (
          current.available
            ? <Wifi className="size-2 text-emerald-400 ml-1" />
            : <WifiOff className="size-2 text-destructive ml-1" />
        )}
      </p>
    </div>
  );
}
