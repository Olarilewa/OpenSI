import type { Metadata } from "next";
import Header from "@/components/Header";
import "./globals.css";

export const metadata: Metadata = {
  title: "OpenSI · Open Safety Intelligence",
  description: "An open platform for independent evaluation of AI systems, investigation of AI failures, and plain-language AI safety education.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Header />
        {children}
        <footer className="bg-ink px-6 py-12 text-sm text-mist">
          <div className="mx-auto max-w-6xl">
            <p className="max-w-3xl">OpenSI is an open-source project (Apache-2.0) in early development. Evaluation results apply only to the conditions tested and are never a certification that an AI system is safe. This site makes no claims about statistics, partnerships or endorsements. <a className="underline" href="/status">What works today</a>.</p>
          </div>
        </footer>
      </body>
    </html>
  );
}
