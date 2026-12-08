import HistorySection from '@/components/HistorySection';
import { PageTitle } from '@/components/PageStates';

export const metadata = { title: 'Evaluaciones · Corrector' };

export default function EvaluationsPage() {
  return (
    <main className="mx-auto max-w-6xl px-4 pb-24 pt-10 sm:px-6">
      <PageTitle eyebrow="Historial" title="Evaluaciones">
        <p className="mt-2 text-ink-500">Cada tanda de exámenes que calificaste, de la más reciente a la más antigua.</p>
      </PageTitle>
      <HistorySection />
    </main>
  );
}
