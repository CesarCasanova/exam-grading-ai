'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import axios from 'axios';
import { AlertTriangle, ChevronRight } from 'lucide-react';
import { API_URL, dateTimeFormat, isUnfinished, toneText, type JobSummary } from '@/lib/api';
import { EmptyState, ListSkeleton } from './PageStates';

/** Past grading runs, newest first; each row links to its own page. */
export default function HistorySection({ limit = 100 }: { limit?: number }) {
  const [jobs, setJobs] = useState<JobSummary[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const load = () =>
      axios
        .get<JobSummary[]>(`${API_URL}/v2/jobs`, { params: { limit } })
        .then(({ data }) => {
          if (cancelled) return;
          setJobs(data);
          // Keep runs in progress moving without a reload.
          if (data.some((j) => isUnfinished(j.status))) timer = setTimeout(load, 3000);
        })
        .catch(() => !cancelled && setError(true));
    load();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [limit]);

  if (error)
    return <EmptyState title="No se pudo cargar el historial" body="Revisa que la API esté disponible y recarga la página." />;
  if (!jobs) return <ListSkeleton />;
  if (jobs.length === 0)
    return (
      <EmptyState
        title="Todavía no hay evaluaciones"
        body="Cuando califiques exámenes, cada tanda quedará guardada aquí."
        action={{ href: '/', label: 'Calificar exámenes' }}
      />
    );

  return (
    <div className="panel divide-y divide-paper-200 overflow-hidden">
      {jobs.map((job) => {
        const unfinished = isUnfinished(job.status);
        return (
          <Link
            key={job.job_id}
            href={`/evaluaciones/${job.job_id}`}
            className="flex w-full items-center gap-4 px-5 py-3.5 text-left transition-colors hover:bg-paper/60"
          >
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="truncate font-medium">{job.exam_filename || 'Examen'}</span>
                {job.status === 'failed' && <span className="chip-low">Falló</span>}
                {unfinished && (
                  <span className="chip-accent">
                    En curso · {job.done}/{job.total}
                  </span>
                )}
                {job.needs_review > 0 && (
                  <span className="chip-mid">
                    <AlertTriangle className="h-3 w-3" />
                    {job.needs_review} por revisar
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-xs text-ink-500">
                {dateTimeFormat.format(new Date(job.created_at))} · {job.students}{' '}
                {job.students === 1 ? 'estudiante' : 'estudiantes'}
                {job.errors > 0 && ` · ${job.errors} con error`}
              </p>
            </div>

            {job.average_percentage !== null && (
              <div className="text-right">
                <div className={`font-display text-xl font-semibold tabular-nums ${toneText(job.average_percentage)}`}>
                  {job.average_percentage.toFixed(1)}%
                </div>
                <div className="text-xs text-ink-500">promedio</div>
              </div>
            )}

            <ChevronRight className="h-4 w-4 shrink-0 text-ink-400" />
          </Link>
        );
      })}
    </div>
  );
}
