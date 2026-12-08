import Link from 'next/link';
import { Plus, Users } from 'lucide-react';

/** Next steps from a page of results: grade another batch, or see every student of the solution. */
export default function ResultsActions({
  examId,
  canGrade,
  showAll = true,
}: {
  examId: string;
  /** False once the solution was deleted: its results stay, but nothing more can be graded with it. */
  canGrade: boolean;
  showAll?: boolean;
}) {
  if (!canGrade && !showAll) return null;
  return (
    <div className="mt-5 flex flex-wrap items-center gap-3">
      {canGrade && (
        <Link href={`/?solucion=${examId}`} className="btn-primary">
          <Plus className="h-4 w-4" />
          Calificar más estudiantes con esta solución
        </Link>
      )}
      {showAll && (
        <Link href={`/soluciones/${examId}`} className="btn-secondary">
          <Users className="h-4 w-4" />
          Ver todos los estudiantes de esta solución
        </Link>
      )}
    </div>
  );
}
