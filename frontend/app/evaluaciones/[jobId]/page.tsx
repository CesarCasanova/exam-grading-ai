'use client';

import { useEffect, useRef, useState } from 'react';
import { useParams } from 'next/navigation';
import { motion } from 'framer-motion';
import axios from 'axios';
import { AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import ResultsSection from '@/components/ResultsSection';
import ResultsActions from '@/components/ResultsActions';
import { EmptyState, ListSkeleton, PageTitle } from '@/components/PageStates';
import { API_URL, dateTimeFormat, isUnfinished, type JobStatus } from '@/lib/api';

interface Job {
  job_id: string;
  exam_id: string;
  status: JobStatus;
  total: number;
  done: number;
  results: any[];
  errors: string[];
  created_at: string;
}

const CRUMBS = [{ href: '/evaluaciones', label: 'Evaluaciones' }];

export default function EvaluationPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [exam, setExam] = useState<{ filename: string } | null | undefined>(undefined);
  // Set when this page watched the run finish, to confirm it and offer the next batch.
  const [justFinished, setJustFinished] = useState(false);
  const sawRunning = useRef(false);

  // Load the run, and keep polling while it is still grading: a reload resumes the progress.
  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const load = async () => {
      try {
        const { data } = await axios.get<Job>(`${API_URL}/v2/jobs/${jobId}`);
        if (cancelled) return;
        setJob(data);
        if (isUnfinished(data.status)) {
          sawRunning.current = true;
          timer = setTimeout(load, 1500);
        } else if (sawRunning.current) {
          setJustFinished(true);
        }
      } catch (error: any) {
        if (cancelled) return;
        if (error.response?.status === 404) setNotFound(true);
        else timer = setTimeout(load, 3000);
      }
    };
    load();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobId]);

  const examId = job?.exam_id;
  useEffect(() => {
    if (!examId) return;
    axios
      .get(`${API_URL}/v2/exams/${examId}`)
      .then(({ data }) => setExam(data))
      .catch(() => setExam(null)); // deleted: results stay, grading more does not
  }, [examId]);

  if (notFound)
    return (
      <main className="mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-6">
        <PageTitle crumbs={CRUMBS} title="Evaluación no encontrada" />
        <EmptyState
          title="Esta evaluación no existe"
          body="Puede que el enlace esté incompleto. Busca la evaluación en el historial."
          action={{ href: '/evaluaciones', label: 'Ver evaluaciones' }}
        />
      </main>
    );

  if (!job)
    return (
      <main className="mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-6">
        <PageTitle crumbs={CRUMBS} title={<span className="inline-block h-9 w-72 animate-pulse rounded bg-paper-200" />} />
        <ListSkeleton rows={3} />
      </main>
    );

  const running = isUnfinished(job.status);
  const pct = job.total > 0 ? Math.round((job.done / job.total) * 100) : 0;
  const review = job.results.filter((r) => r.needs_review).length;

  return (
    <main className="mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-6">
      <PageTitle
        crumbs={CRUMBS}
        eyebrow={`Evaluación · ${dateTimeFormat.format(new Date(job.created_at))}`}
        title={exam?.filename ?? (exam === null ? 'Solución eliminada' : '…')}
      >
        {!running && <ResultsActions examId={job.exam_id} canGrade={!!exam} />}
      </PageTitle>

      {running && (
        <div className="panel mb-8 p-6" role="status" aria-live="polite">
          <div className="flex items-center gap-3">
            <Loader2 className="h-5 w-5 animate-spin text-accent-600" />
            <div>
              <h2 className="font-display text-lg font-semibold">Calificando exámenes</h2>
              <p className="text-sm text-ink-500">
                {job.done} de {job.total} estudiantes. Puedes salir de esta página: la calificación sigue y queda en el
                historial.
              </p>
            </div>
          </div>
          <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-paper-100">
            <motion.div
              className="h-full rounded-full bg-accent-600"
              initial={false}
              animate={{ width: `${Math.max(pct, 4)}%` }}
              transition={{ duration: 0.4 }}
            />
          </div>
        </div>
      )}

      {justFinished && (
        <div
          className={`mb-6 flex items-center gap-2.5 rounded-xl border px-4 py-3 text-sm font-medium ${
            job.status === 'completed' ? 'border-good-line bg-good-bg text-good' : 'border-low-line bg-low-bg text-low'
          }`}
          role="status"
        >
          {job.status === 'completed' ? <CheckCircle2 className="h-4 w-4 shrink-0" /> : <AlertCircle className="h-4 w-4 shrink-0" />}
          Evaluación {job.status === 'completed' ? 'completada' : 'terminada con errores'} para {job.results.length}{' '}
          {job.results.length === 1 ? 'estudiante' : 'estudiantes'}
          {review > 0 && ` · ${review} requieren revisión`}.
        </div>
      )}

      {job.errors.length > 0 && (
        <div className="mb-6 rounded-xl border border-low-line bg-low-bg px-4 py-3 text-sm text-low">
          <p className="flex items-center gap-2 font-medium">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {job.errors.length} {job.errors.length === 1 ? 'examen no se pudo calificar' : 'exámenes no se pudieron calificar'}
          </p>
          <ul className="mt-1.5 list-disc space-y-0.5 pl-10">
            {job.errors.map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>
        </div>
      )}

      {job.results.length > 0 ? (
        <ResultsSection
          results={{ exam_id: job.exam_id, total_students: job.results.length, results: job.results }}
        />
      ) : (
        !running && <EmptyState title="Sin resultados" body="Ningún examen de esta tanda se pudo calificar." />
      )}
    </main>
  );
}
