'use client';

import { Suspense, useEffect, useState } from 'react';
import { useParams, useRouter, useSearchParams } from 'next/navigation';
import axios from 'axios';
import ResultsSection from '@/components/ResultsSection';
import ResultsActions from '@/components/ResultsActions';
import { EmptyState, ListSkeleton, PageTitle } from '@/components/PageStates';
import { API_URL, type ResultsView } from '@/lib/api';

const CRUMBS = [{ href: '/soluciones', label: 'Soluciones' }];

function SolutionStudents() {
  const { examId } = useParams<{ examId: string }>();
  const router = useRouter();
  // ?todas=1 also shows the earlier grades of students graded more than once.
  const showAll = useSearchParams().get('todas') === '1';
  const [data, setData] = useState<{ filename: string; students: any[]; superseded: number } | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [canGrade, setCanGrade] = useState(false);

  useEffect(() => {
    let cancelled = false;
    axios
      .get(`${API_URL}/v2/exams/${examId}/results`, { params: showAll ? { all: true } : {} })
      .then(({ data }) => !cancelled && setData(data))
      .catch(() => !cancelled && setNotFound(true));
    return () => {
      cancelled = true;
    };
  }, [examId, showAll]);

  useEffect(() => {
    axios
      .get(`${API_URL}/v2/exams/${examId}`)
      .then(() => setCanGrade(true))
      .catch(() => setCanGrade(false)); // deleted: its results stay readable here
  }, [examId]);

  if (notFound)
    return (
      <>
        <PageTitle crumbs={CRUMBS} title="Solución no encontrada" />
        <EmptyState
          title="Esta solución no existe"
          body="Puede que el enlace esté incompleto. Búscala en la lista de soluciones."
          action={{ href: '/soluciones', label: 'Ver soluciones' }}
        />
      </>
    );

  if (!data)
    return (
      <>
        <PageTitle crumbs={CRUMBS} title={<span className="inline-block h-9 w-72 animate-pulse rounded bg-paper-200" />} />
        <ListSkeleton rows={3} />
      </>
    );

  const toggleAll = () => router.replace(showAll ? `/soluciones/${examId}` : `/soluciones/${examId}?todas=1`, { scroll: false });
  const view: ResultsView = {
    key: `${examId}:${showAll}`,
    exam_id: examId,
    title: 'Todos los estudiantes',
    note: showAll
      ? 'Se muestran todas las calificaciones, también las anteriores de estudiantes calificados más de una vez.'
      : data.superseded
      ? `Se muestra solo la calificación más reciente de cada estudiante (${data.superseded} ${
          data.superseded === 1 ? 'anterior oculta' : 'anteriores ocultas'
        }).`
      : undefined,
    total_students: data.students.length,
    results: data.students,
  };

  return (
    <>
      <PageTitle crumbs={CRUMBS} eyebrow={canGrade ? 'Solución' : 'Solución eliminada'} title={data.filename}>
        <ResultsActions examId={examId} canGrade={canGrade} showAll={false} />
      </PageTitle>

      {data.students.length === 0 ? (
        <EmptyState
          title="Aún no hay estudiantes calificados"
          body="Sube los exámenes de los estudiantes para calificarlos con esta solución."
          action={canGrade ? { href: `/?solucion=${examId}`, label: 'Calificar estudiantes' } : undefined}
        />
      ) : (
        <>
          {(data.superseded > 0 || showAll) && (
            <label className="mb-4 flex w-fit cursor-pointer items-center gap-2 text-sm text-ink-700">
              <input type="checkbox" checked={showAll} onChange={toggleAll} className="h-4 w-4 accent-accent-600" />
              Incluir las calificaciones anteriores de estudiantes calificados más de una vez
            </label>
          )}
          <ResultsSection key={view.key} results={view} />
        </>
      )}
    </>
  );
}

export default function SolutionPage() {
  return (
    <main className="mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-6">
      <Suspense>
        <SolutionStudents />
      </Suspense>
    </main>
  );
}
