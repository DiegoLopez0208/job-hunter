import type { Metadata } from "next";
import { Chakra_Petch, IBM_Plex_Sans, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/providers";
import { AppProvider } from "@/context/cv-context";
import { AppShell } from "@/components/app-shell";

const display = Chakra_Petch({
    subsets: ["latin"],
    weight: ["400", "500", "600", "700"],
    variable: "--font-chakra",
});
const sans = IBM_Plex_Sans({
    subsets: ["latin"],
    weight: ["400", "500", "600"],
    variable: "--font-plex",
});
const mono = JetBrains_Mono({
    subsets: ["latin"],
    weight: ["400", "500", "700"],
    variable: "--font-jet",
});

export const metadata: Metadata = {
    title: "AI Job Hunter — Consola de caza",
    description: "CV optimization, ATS scoring & job matching with AI",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="es" className={`dark ${display.variable} ${sans.variable} ${mono.variable}`} suppressHydrationWarning>
            <body className="antialiased bg-background text-foreground overflow-hidden ops-body">
                <Providers>
                    <AppProvider>
                        <AppShell>{children}</AppShell>
                    </AppProvider>
                </Providers>
            </body>
        </html>
    );
}
