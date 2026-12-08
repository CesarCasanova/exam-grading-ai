'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import axios from 'axios';
import { ChevronRight, FileText, Plus } from 'lucide-react';
import { EmptyState, ListSkeleton, PageTitle } from '@/components/PageStates';
import { API_URL, dateFormat, type ExamOverview } from '@/lib/api';

export default function SolutionsPage() {
  const [exams, setExams] = useState<ExamOverview[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    axios
      .get<ExamOverview[]>(`${API_URL}/v2/exams`, { params: { limit: 100 } })
      .then(({ data }) => setExams(data))
      .catch(() => setError(true));
  }, []);

  return (
    <main className="mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-6">
      <PageTitle eyebrow="Guardadas" title="Soluciones">
        <p className="mt-2 text-ink-500">
          Las soluciones del profesor que cargaste. Abre una para ver a todos sus estudiantes o califica más con ella.
        </p>
      </PageTitle>

      {error ? (
        <EmptyState title="No se pudieron cargar las soluciones" body="Revisa que la API esté disponible y recarga la página." />
      ) : !exams ? (
        <ListSkeleton />
      ) : exams.length === 0 ? (
        <EmptyState
          title="Todavía no hay soluciones"
          body="Carga la solución del profesor para empezar a calificar."
          action={{ href: '/', label: 'Cargar una solución' }}
        />
      ) : (
        <div className="panel divide-y divide-paper-200 overflow-hidden">
          {exams.map((e) => (
            <div key={e.exam_id} className="flex items-center gap-2 pr-3 transition-colors hover:bg-paper/60">
              <Link href={`/soluciones/${e.exam_id}`} className="flex min-w-0 flex-1 items-center gap-4 px-5 py-3.5">
                <FileText className="h-5 w-5 shrink-0 text-ink-400" />
                <div className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{e.filename}</span>
                  <span className="mt-0.5 block text-xs text-ink-500">
                    {e.questions_detected} preguntas · {e.total_points} puntos · usada el{' '}
                    {dateFormat.format(new Date(e.last_graded_at ?? e.created_at))}
                  </span>
                </div>
                <div className="text-right">
                  <div className="font-display text-xl font-semibold tabular-nums">{e.students_graded}</div>
                  <div className="text-xs text-ink-500">{e.students_graded === 1 ? 'estudiante' : 'estudiantes'}</div>
                </div>
                <ChevronRight className="h-4 w-4 shrink-0 text-ink-400" />
              </Link>
              <Link
                href={`/?solucion=${e.exam_id}`}
                className="hidden shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium text-accent-700 transition-colors hover:bg-accent-50 sm:flex"
                title="Calificar más estudiantes con esta solución"
              >
                <Plus className="h-4 w-4" />
                Calificar
              </Link>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
