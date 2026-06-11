"use client";

import { useState, useEffect } from "react";
import { NeuralNetwork } from "@/components/icons/ai-icons";

const SPLASH_KEY = "job-hunter-splash-seen";

export function AppShell({ children }: { children: React.ReactNode }) {
  // Skip the splash entirely after the first load of the session
  const [stage, setStage] = useState<"pending" | "entering" | "showing" | "done">("pending");

  useEffect(() => {
    if (sessionStorage.getItem(SPLASH_KEY)) {
      setStage("done");
      return;
    }
    sessionStorage.setItem(SPLASH_KEY, "1");
    setStage("entering");
    const t1 = setTimeout(() => setStage("showing"), 150);
    const t2 = setTimeout(() => setStage("done"), 1300);
    return () => { clearTimeout(t1); clearTimeout(t2); };
  }, []);

  if (stage === "pending") {
    return <div className="h-screen bg-background" />;
  }

  if (stage !== "done") {
    return (
      <div className="flex items-center justify-center h-screen bg-background overflow-hidden relative">
        <div className={`text-center space-y-7 relative z-10 transition-all duration-500 ${stage === "entering" ? "opacity-0 translate-y-4" : "opacity-100"}`}>
          <div className="radar-ring inline-flex size-24 items-center justify-center mx-auto">
            <NeuralNetwork size={40} glow className="text-primary" />
          </div>

          <div className="space-y-1.5">
            <h1 className="font-display text-2xl font-bold tracking-[0.18em] uppercase">
              AI Job Hunter
            </h1>
            <p className="ops-label">
              <span className="led led-live mr-2 align-middle" />
              Iniciando consola de caza…
            </p>
          </div>

          <div className="w-48 h-px bg-muted mx-auto overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-primary/40 via-primary to-primary/40 transition-all duration-[1100ms] ease-out"
              style={{ width: stage === "entering" ? "0%" : "100%" }}
            />
          </div>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
