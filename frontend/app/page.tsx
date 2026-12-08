'use client';

import { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { motion } from 'framer-motion';
import { AlertCircle } from 'lucide-react';
import axios from 'axios';
import UploadSection, { toExamRef, type ExamRef } from '@/components/UploadSection';
import { API_URL } from '@/lib/api';

function GradePage() {
  const router = useRouter();
  const solutionId = useSearchParams().get('solucion');
  const [exam, setExamState] = useState<ExamRef | null>(null);
  const [missing, setMissing] = useState(false);

  // The selected solution lives in the URL (?solucion=<id>), so a reload or a link keeps it.
  useEffect(() => {
    if (!solutionId) {
      setExamState(null);
      return;
    }
    if (exam?.exam_id === solutionId) return;
    let cancelled = false;
    axios
      .get(`${API_URL}/v2/exams/${solutionId}`)
      .then(({ data }) => !cancelled && setExamState(toExamRef(data)))
      .catch(() => {
        if (cancelled) return;
        setMissing(true);
        router.replace('/', { scroll: false });
      });
    return () => {
      cancelled = true;
    };
    // `exam` is read only to skip a fetch for the solution already shown.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [solutionId, router]);

  const setExam = (next: ExamRef | null) => {
    setExamState(next);
    setMissing(false);
    router.replace(next ? `/?solucion=${next.exam_id}` : '/', { scroll: false });
  };

  const resolving = solutionId !== null && exam?.exam_id !== solutionId;

  return (
    <>
      {missing && (
        <div className="mb-4 flex items-center gap-2.5 rounded-xl border border-low-line bg-low-bg px-4 py-3 text-sm font-medium text-low">
          <AlertCircle className="h-4 w-4 shrink-0" />
          Esa solución ya no está disponible (fue eliminada). Súbela de nuevo para seguir calificando.
        </div>
      )}
      {resolving ? (
        <div className="grid gap-4 lg:grid-cols-2" aria-busy="true">
          <div className="panel h-80 animate-pulse bg-paper-100/60" />
          <div className="panel h-80 animate-pulse bg-paper-100/60" />
        </div>
      ) : (
        <UploadSection exam={exam} setExam={setExam} />
      )}
    </>
  );
}

export default function Home() {
  return (
    <main className="mx-auto max-w-6xl px-4 pb-24 pt-12 sm:px-6">
      <motion.section
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="mb-10 max-w-3xl"
      >
        <p className="eyebrow mb-3">Calificación asistida</p>
        <h1 className="font-display text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
          Corrige los exámenes contra tu solución, <span className="text-accent-600">y revisa solo lo dudoso.</span>
        </h1>
        <p className="mt-4 text-lg leading-relaxed text-ink-500">
          Las preguntas de verdadero/falso se califican por regla. Las abiertas las evalúa la IA y, cuando no está
          segura o detecta un intento de manipulación, te las marca para revisión.
        </p>
      </motion.section>

      <Suspense>
        <GradePage />
      </Suspense>
    </main>
  );
}
