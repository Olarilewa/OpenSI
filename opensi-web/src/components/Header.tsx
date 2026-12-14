"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import Logo from "@/components/Logo";

const PRIMARY: [string, string][] = [["/", "Overview"], ["/evaluate", "Evaluate AI"], ["/incidents", "AI Incidents"], ["/reports", "Reports"], ["/principal", "AI Principal Evaluation"], ["/assistant", "Assistant"]];
const MORE: [string, string][] = [["/benchmarks", "Benchmarks"], ["/redteam", "Red Team Lab"], ["/systems", "AI Systems"], ["/research", "Research & Knowledge"], ["/organizations", "Organizations"], ["/community", "Community"]];

export default function Header() {
  const path = usePathname();
  const [menu, setMenu] = useState(false), [more, setMore] = useState(false);
  const moreRef = useRef<HTMLLIElement>(null);
  const active = (h: string) => (h === "/" ? path === "/" : path === h || path.startsWith(h + "/") || (h === "/principal" && path.startsWith("/register")));

  useEffect(() => { setMenu(false); setMore(false); }, [path]);
  useEffect(() => {
    const down = (e: MouseEvent) => { if (moreRef.current && !moreRef.current.contains(e.target as Node)) setMore(false); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") { setMore(false); setMenu(false); } };
    document.addEventListener("mousedown", down); document.addEventListener("keydown", key);
    return () => { document.removeEventListener("mousedown", down); document.removeEventListener("keydown", key); };
  }, []);

  const link = (h: string, t: string) => (
    <Link href={h} aria-current={active(h) ? "page" : undefined} className={`whitespace-nowrap border-b-2 py-1 ${active(h) ? "border-rust text-ink" : "border-transparent text-graphite hover:border-rust"}`}>{t}</Link>
  );
  return (
    <header className="border-b border-stone bg-ivory">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-6 px-6 py-4">
        <Link href="/" aria-label="OpenSI home" className="shrink-0"><Logo /></Link>
        <nav aria-label="Main">
          <ul className="hidden items-center gap-x-6 text-[13px] lg:flex">
            {PRIMARY.map(([h, t]) => <li key={h}>{link(h, t)}</li>)}
            <li ref={moreRef} className="relative">
              <button type="button" aria-expanded={more} aria-haspopup="true" onClick={() => setMore(!more)}
                className={`whitespace-nowrap border-b-2 py-1 ${MORE.some(([h]) => active(h)) ? "border-rust text-ink" : "border-transparent text-graphite hover:border-rust"}`}>More <span aria-hidden="true">▾</span></button>
              {more && (
                <ul className="absolute right-0 top-full z-50 mt-2 w-56 rounded-sm border border-stone bg-ivory py-2 shadow-lg">
                  {MORE.map(([h, t]) => <li key={h}><Link href={h} aria-current={active(h) ? "page" : undefined} className={`block px-4 py-2 text-[13px] hover:bg-stone/60 ${active(h) ? "font-medium text-ink" : "text-graphite"}`}>{t}</Link></li>)}
                </ul>
              )}
            </li>
          </ul>
          <button type="button" aria-expanded={menu} aria-controls="mobile-nav" onClick={() => setMenu(!menu)} className="rounded-sm border border-ink/30 px-3 py-1.5 text-[13px] lg:hidden">{menu ? "Close" : "Menu"}</button>
        </nav>
      </div>
      {menu && (
        <div id="mobile-nav" className="border-t border-stone lg:hidden">
          <ul className="mx-auto grid max-w-6xl grid-cols-2 gap-x-6 gap-y-1 px-6 py-4 text-sm">
            {[...PRIMARY, ...MORE].map(([h, t]) => <li key={h}><Link href={h} aria-current={active(h) ? "page" : undefined} className={`block py-2 ${active(h) ? "font-medium text-ink" : "text-graphite"}`}>{t}</Link></li>)}
          </ul>
        </div>
      )}
    </header>
  );
}
