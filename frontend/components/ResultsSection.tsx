'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, Check, ChevronDown, ChevronsDownUp, ChevronsUpDown, Download, Loader2, Search, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import { API_URL } from '@/lib/api';

interface ResultsSectionProps {
  results: any;
}

type Tone = 'good' | 'mid' | 'low';

const toneOf = (percentage: number): Tone => (percentage >= 70 ? 'good' : percentage >= 50 ? 'mid' : 'low');

const TONE_TEXT: Record<Tone, string> = { good: 'text-good', mid: 'text-mid', low: 'text-low' };
const TONE_BAR: Record<Tone, string> = { good: 'bg-good', mid: 'bg-mid', low: 'bg-low' };
const TONE_CHIP: Record<Tone, string> = { good: 'chip-good', mid: 'chip-mid', low: 'chip-low' };

const gradeLabel = (percentage: number) =>
  percentage >= 90 ? 'Excelente' : percentage >= 70 ? 'Bueno' : percentage >= 50 ? 'Aceptable' : 'Necesita mejorar';

const QUESTION_TYPE: Record<string, string> = {
  true_false: 'Verdadero / falso',
  short_answer: 'Respuesta corta',
  case_study: 'Caso práctico',
};

const cleanName = (name: string) => name.replace(/\.(pdf|docx|doc)$/i, '');

const gradedDate = new Intl.DateTimeFormat('es', { dateStyle: 'medium' });

/** URL fragment for a student card, so a link or a reload reopens it. */
const anchorOf = (name: string) =>
  'e-' +
  cleanName(name)
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

function ScoreBar({ percentage }: { percentage: number }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-paper-100">
      <div
        className={`h-full rounded-full ${TONE_BAR[toneOf(percentage)]}`}
        style={{ width: `${Math.min(100, Math.max(0, percentage))}%` }}
      />
    </div>
  );
}

function Summary({ items }: { items: any[] }) {
  const avg = items.reduce((sum, r) => sum + r.percentage, 0) / items.length;
  const review = items.filter((r) => r.needs_review).length;
  const passed = items.filter((r) => r.percentage >= 50).length;

  const stats = [
    { label: 'Estudiantes', value: items.length },
    { label: 'Promedio', value: `${avg.toFixed(1)}%`, tone: TONE_TEXT[toneOf(avg)] },
    { label: 'Aprobados (≥ 50%)', value: `${passed} / ${items.length}` },
    { label: 'Para revisar', value: review, tone: review ? 'text-mid' : undefined },
  ];

  return (
    <div className="panel mb-6 grid grid-cols-2 divide-paper-200 md:grid-cols-4 md:divide-x">
      {stats.map((s) => (
        <div key={s.label} className="px-6 py-5">
          <div className={`font-display text-3xl font-semibold ${s.tone ?? ''}`}>{s.value}</div>
          <div className="mt-1 text-xs text-ink-500">{s.label}</div>
        </div>
      ))}
    </div>
  );
}

function QuestionCard({ question }: { question: any }) {
  const pct = question.max_score > 0 ? (question.score / question.max_score) * 100 : 0;
  const tone = toneOf(pct);
  const lowConfidence = question.graded_by === 'llm' && question.confidence < 0.7;

  return (
    <div className="rounded-xl border border-paper-200 bg-white p-4 sm:p-5">
      <div className="mb-3 flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
            <span className="text-sm font-semibold">Pregunta {question.question_number}</span>
            <span className="chip-neutral">{QUESTION_TYPE[question.question_type] ?? question.question_type}</span>
            {question.graded_by === 'rule' && <span className="chip-neutral">Calificada por regla</span>}
            {question.graded_by === 'none' && <span className="chip-neutral">Sin respuesta</span>}
            {question.graded_by === 'llm' && (
              <span className={lowConfidence ? 'chip-mid' : 'chip-accent'}>
                IA · confianza {Math.round(question.confidence * 100)}%
              </span>
            )}
          </div>
          <p className="text-sm text-ink-700">{question.question_text}</p>
        </div>
        <div className="shrink-0 text-right">
          <div className={`font-display text-2xl font-semibold ${TONE_TEXT[tone]}`}>
            {question.score.toFixed(1)}
            <span className="text-base text-ink-400"> / {question.max_score.toFixed(1)}</span>
          </div>
        </div>
      </div>

      {question.review_reasons?.length > 0 && (
        <div className="mb-3 flex gap-2 rounded-lg border border-mid-line bg-mid-bg px-3 py-2 text-sm text-mid">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{question.review_reasons.join(' · ')}</span>
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        <div>
          <p className="eyebrow mb-1.5">Respuesta del estudiante</p>
          <blockquote className="whitespace-pre-line border-l-2 border-paper-300 pl-3 text-sm text-ink-700">
            {question.student_answer || <span className="italic text-ink-400">(vacía)</span>}
          </blockquote>
        </div>
        <div>
          <p className="eyebrow mb-1.5">Retroalimentación</p>
          <p className="text-sm leading-relaxed text-ink-700">{question.feedback}</p>
        </div>
      </div>

      {(question.key_points_covered.length > 0 || question.key_points_missed.length > 0) && (
        <ul className="mt-4 space-y-1 border-t border-paper-200 pt-3">
          {question.key_points_covered.map((point: string, i: number) => (
            <li key={`c${i}`} className="flex items-start gap-2 text-sm text-ink-700">
              <Check className="mt-0.5 h-4 w-4 shrink-0 text-good" aria-label="Cubierto" />
              <span>{point}</span>
            </li>
          ))}
          {question.key_points_missed.map((point: string, i: number) => (
            <li key={`m${i}`} className="flex items-start gap-2 text-sm text-ink-500">
              <X className="mt-0.5 h-4 w-4 shrink-0 text-low" aria-label="Omitido" />
              <span>{point}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function ResultsSection({ results }: ResultsSectionProps) {
  const [downloadingIndex, setDownloadingIndex] = useState<number | null>(null);
  const [open, setOpen] = useState<Set<number>>(() => new Set([0]));
  const [query, setQuery] = useState('');
  const [onlyReview, setOnlyReview] = useState(false);
  const items: any[] = results?.results ?? [];

  // Reopen the student named in the URL fragment, after a reload or from a shared link (once:
  // results that refresh while a run is grading must not undo what the user opened since).
  const hashApplied = useRef(false);
  useEffect(() => {
    const hash = window.location.hash.slice(1);
    if (!hash || hashApplied.current) return;
    const index = items.findIndex((r) => anchorOf(r.student_name) === hash);
    if (index < 0) return;
    hashApplied.current = true;
    setOpen(new Set([index]));
    requestAnimationFrame(() => document.getElementById(hash)?.scrollIntoView({ block: 'start' }));
    // Only when the list itself changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [results]);

  if (items.length === 0) {
    return null;
  }

  const toggle = (index: number) => {
    const opening = !open.has(index);
    setOpen((prev) => {
      const next = new Set(prev);
      next.has(index) ? next.delete(index) : next.add(index);
      return next;
    });
    const url = new URL(window.location.href);
    url.hash = opening ? anchorOf(items[index].student_name) : '';
    window.history.replaceState(window.history.state, '', url);
  };

  const needle = query.trim().toLowerCase();
  const shown = items
    .map((result, index) => ({ result, index }))
    .filter(({ result }) => (!onlyReview || result.needs_review) && cleanName(result.student_name).toLowerCase().includes(needle));
  const reviewCount = items.filter((r) => r.needs_review).length;
  const allOpen = shown.length > 0 && shown.every(({ index }) => open.has(index));

  const downloadPDF = async (studentIndex: number, studentName: string) => {
    setDownloadingIndex(studentIndex);

    try {
      const response = await axios.post(`${API_URL}/v2/reports`, results.results[studentIndex], {
        responseType: 'blob',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);

      const link = document.createElement('a');
      link.href = url;
      link.download = `reporte_${cleanName(studentName)}.pdf`;
      document.body.appendChild(link);
      link.click();

      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error: any) {
      console.error('Error descargando PDF:', error);
      alert('Error al descargar el reporte PDF. Por favor intenta de nuevo.');
    } finally {
      setDownloadingIndex(null);
    }
  };

  return (
    <div>
      <div className="mb-5 flex items-end justify-between">
        <div>
          <p className="eyebrow mb-2">{results.title ?? 'Resultados'}</p>
          <h2 className="font-display text-3xl font-semibold tracking-tight">
            {results.total_students} {results.total_students === 1 ? 'estudiante evaluado' : 'estudiantes evaluados'}
          </h2>
          {results.note && <p className="mt-1 text-sm text-ink-500">{results.note}</p>}
        </div>
      </div>

      <Summary items={items} />

      {items.length > 1 && (
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <label className="relative min-w-[12rem] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Buscar estudiante"
              aria-label="Buscar estudiante"
              className="w-full rounded-lg border border-paper-200 bg-white py-2 pl-9 pr-3 text-sm outline-none transition-colors focus:border-accent-600"
            />
          </label>
          {reviewCount > 0 && (
            <button
              onClick={() => setOnlyReview((v) => !v)}
              aria-pressed={onlyReview}
              className={`flex items-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-medium transition-colors ${
                onlyReview ? 'border-mid-line bg-mid-bg text-mid' : 'border-paper-200 bg-white text-ink-700 hover:bg-paper-100'
              }`}
            >
              <AlertTriangle className="h-4 w-4" />
              Solo por revisar ({reviewCount})
            </button>
          )}
          <button
            onClick={() => setOpen(allOpen ? new Set() : new Set(shown.map(({ index }) => index)))}
            disabled={shown.length === 0}
            className="ml-auto flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-ink-500 transition-colors hover:bg-paper-100 hover:text-ink disabled:opacity-50"
          >
            {allOpen ? <ChevronsDownUp className="h-4 w-4" /> : <ChevronsUpDown className="h-4 w-4" />}
            {allOpen ? 'Contraer todo' : 'Expandir todo'}
          </button>
        </div>
      )}

      {shown.length === 0 && (
        <p className="panel px-5 py-8 text-center text-sm text-ink-500">Ningún estudiante coincide con el filtro.</p>
      )}

      <div className="space-y-3">
        {shown.map(({ result, index }, position) => {
          const isOpen = open.has(index);
          const tone = toneOf(result.percentage);

          return (
            <motion.article
              key={index}
              id={anchorOf(result.student_name)}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3, delay: Math.min(position, 10) * 0.04 }}
              className={`panel scroll-mt-28 overflow-hidden ${result.needs_review ? 'border-l-4 border-l-mid' : ''}`}
            >
              {/* Student row */}
              <div className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center">
                <button
                  onClick={() => toggle(index)}
                  className="flex min-w-0 flex-1 items-center gap-3 text-left"
                  aria-expanded={isOpen}
                >
                  <ChevronDown
                    className={`h-5 w-5 shrink-0 text-ink-400 transition-transform ${isOpen ? '' : '-rotate-90'}`}
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="truncate text-lg font-semibold">{cleanName(result.student_name)}</h3>
                      <span className={TONE_CHIP[tone]}>{gradeLabel(result.percentage)}</span>
                      {result.needs_review && (
                        <span className="chip-mid">
                          <AlertTriangle className="h-3 w-3" />
                          Revisar
                        </span>
                      )}
                    </div>
                    <div className="mt-2 flex items-center gap-3">
                      <div className="max-w-xs flex-1">
                        <ScoreBar percentage={result.percentage} />
                      </div>
                      <span className="whitespace-nowrap text-xs text-ink-500">
                        {result.total_score.toFixed(1)} / {result.max_score.toFixed(1)} pts
                        {result.graded_at && ` · ${gradedDate.format(new Date(result.graded_at))}`}
                      </span>
                    </div>
                  </div>
                </button>

                <div className="flex items-center justify-between gap-4 pl-8 sm:justify-end sm:pl-0">
                  <div className={`font-display text-4xl font-semibold tabular-nums ${TONE_TEXT[tone]}`}>
                    {result.percentage.toFixed(1)}
                    <span className="text-xl">%</span>
                  </div>
                  <button
                    onClick={() => downloadPDF(index, result.student_name)}
                    disabled={downloadingIndex === index}
                    className="btn-secondary"
                    title="Descargar reporte en PDF"
                  >
                    {downloadingIndex === index ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
                    {downloadingIndex === index ? 'Generando…' : 'PDF'}
                  </button>
                </div>
              </div>

              {/* Details */}
              <AnimatePresence initial={false}>
                {isOpen && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.25 }}
                    className="overflow-hidden"
                  >
                    <div className="space-y-4 border-t border-paper-200 bg-paper/40 p-5">
                      {result.needs_review && (
                        <div className="rounded-xl border border-mid-line bg-mid-bg p-4 text-mid">
                          <h4 className="mb-1 flex items-center gap-2 font-semibold">
                            <AlertTriangle className="h-4 w-4" />
                            Requiere revisión del profesor
                          </h4>
                          <ul className="ml-6 list-disc text-sm">
                            {result.review_reasons.map((reason: string, rIndex: number) => (
                              <li key={rIndex}>{reason}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      <div className="rounded-xl border border-paper-200 bg-white p-4">
                        <p className="eyebrow mb-1.5">Retroalimentación general</p>
                        <p className="leading-relaxed text-ink-700">{result.general_feedback}</p>
                      </div>

                      <div className="space-y-3">
                        {result.questions_feedback.map((question: any, qIndex: number) => (
                          <QuestionCard key={qIndex} question={question} />
                        ))}
                      </div>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.article>
          );
        })}
      </div>
    </div>
  );
}
