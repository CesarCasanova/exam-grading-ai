import { EmptyState } from '@/components/PageStates';

export default function NotFound() {
  return (
    <main className="mx-auto max-w-6xl px-4 pb-24 pt-16 sm:px-6">
      <EmptyState
        title="Esta página no existe"
        body="Revisa el enlace, o vuelve a calificar exámenes desde el inicio."
        action={{ href: '/', label: 'Ir a Calificar' }}
      />
    </main>
  );
}
