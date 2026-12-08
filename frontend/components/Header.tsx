'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { AnimatePresence } from 'framer-motion';
import { AlertTriangle, BookOpen, ChevronDown, FileCheck2, GraduationCap, History, Upload } from 'lucide-react';
import LlmDialog, { isReady, notReadyReason, PROVIDER_LABELS, type LlmInfo } from './LlmDialog';
import { API_URL } from '@/lib/api';

const SECTIONS = [
  { href: '/', label: 'Calificar', icon: Upload },
  { href: '/evaluaciones', label: 'Evaluaciones', icon: History },
  { href: '/soluciones', label: 'Soluciones', icon: FileCheck2 },
];

function NavLinks({ className = '' }: { className?: string }) {
  const pathname = usePathname();
  return (
    <div className={`flex items-center gap-1 ${className}`}>
      {SECTIONS.map(({ href, label, icon: Icon }) => {
        const active = href === '/' ? pathname === '/' : pathname.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? 'page' : undefined}
            className={`flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
              active ? 'bg-accent-50 text-accent-700' : 'text-ink-500 hover:bg-paper-100 hover:text-ink'
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        );
      })}
    </div>
  );
}

export default function Header() {
  const [llm, setLlm] = useState<LlmInfo | null>(null);
  const [offline, setOffline] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const closeDialog = useCallback(() => setDialogOpen(false), []);

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((data) => setLlm(data.llm))
      .catch(() => setOffline(true));
  }, []);

  const ready = llm ? isReady(llm) : false;
  const dot = offline || (llm && !ready) ? 'bg-low' : ready ? 'bg-good' : 'bg-paper-300';
  const providerName = llm ? PROVIDER_LABELS[llm.provider] ?? llm.provider : '';
  const label = offline
    ? 'API no disponible'
    : llm
    ? `${providerName} · ${llm.model}${ready ? '' : llm.status === 'missing_key' ? ' (sin key)' : ' (sin conexión)'}`
    : 'Conectando…';

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-paper-200 bg-paper/85 backdrop-blur">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-6">
            <Link href="/" className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-600 text-white">
                <GraduationCap className="h-[18px] w-[18px]" />
              </div>
              <span className="font-display text-lg font-semibold tracking-tight">Corrector</span>
            </Link>
            <NavLinks className="hidden md:flex" />
          </div>

          <div className="flex items-center gap-2 sm:gap-4">
            <button
              onClick={() => setDialogOpen(true)}
              disabled={offline}
              className="flex items-center gap-2 rounded-full border border-paper-200 bg-white px-3 py-1 text-xs font-medium text-ink-700 transition-colors hover:border-paper-300 hover:bg-paper-100 disabled:cursor-default disabled:hover:bg-white"
              title="Cambiar el modelo de IA"
            >
              <span className={`h-2 w-2 shrink-0 rounded-full ${dot}`} aria-hidden />
              <span className="max-w-[45vw] truncate">{label}</span>
              {!offline && <ChevronDown className="h-3.5 w-3.5 shrink-0 text-ink-400" />}
            </button>
            <a
              href={`${API_URL}/docs`}
              target="_blank"
              rel="noopener noreferrer"
              className="hidden items-center gap-1.5 text-sm font-medium text-ink-500 transition-colors hover:text-ink sm:flex"
            >
              <BookOpen className="h-4 w-4" />
              API
            </a>
          </div>
        </nav>
        <NavLinks className="mx-auto max-w-6xl overflow-x-auto px-3 pb-2 md:hidden" />

        {llm && !ready && (
          <div className="border-t border-mid-line bg-mid-bg">
            <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-2 text-sm text-mid sm:px-6">
              <span className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                {notReadyReason(llm)}, así que todavía no se puede calificar.
              </span>
              <button
                onClick={() => setDialogOpen(true)}
                className="font-semibold underline underline-offset-2 hover:no-underline"
              >
                Agregar tu API key de Claude
              </button>
            </div>
          </div>
        )}
      </header>

      <AnimatePresence>
        {dialogOpen && <LlmDialog llm={llm} onClose={closeDialog} onChange={setLlm} />}
      </AnimatePresence>
    </>
  );
}
