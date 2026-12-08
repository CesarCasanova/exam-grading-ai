import Link from 'next/link';
import { ChevronRight } from 'lucide-react';

export interface Crumb {
  href: string;
  label: string;
}

/** Page heading with breadcrumbs back to the parent sections. */
export function PageTitle({
  crumbs = [],
  eyebrow,
  title,
  children,
}: {
  crumbs?: Crumb[];
  eyebrow?: string;
  title: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <div className="mb-8">
      {crumbs.length > 0 && (
        <nav aria-label="Ruta" className="mb-3 flex flex-wrap items-center gap-1 text-sm text-ink-500">
          {crumbs.map((c) => (
            <span key={c.href} className="flex items-center gap-1">
              <Link href={c.href} className="hover:text-ink hover:underline">
                {c.label}
              </Link>
              <ChevronRight className="h-3.5 w-3.5 text-ink-400" />
            </span>
          ))}
        </nav>
      )}
      {eyebrow && <p className="eyebrow mb-2">{eyebrow}</p>}
      <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{title}</h1>
      {children}
    </div>
  );
}

export function EmptyState({
  title,
  body,
  action,
}: {
  title: string;
  body?: string;
  action?: Crumb;
}) {
  return (
    <div className="panel flex flex-col items-center px-6 py-14 text-center">
      <h2 className="font-display text-xl font-semibold">{title}</h2>
      {body && <p className="mt-1 max-w-md text-sm text-ink-500">{body}</p>}
      {action && (
        <Link href={action.href} className="btn-primary mt-5">
          {action.label}
        </Link>
      )}
    </div>
  );
}

export function ListSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="panel divide-y divide-paper-200 overflow-hidden" aria-busy="true" aria-label="Cargando">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-4 px-5 py-4">
          <div className="flex-1 space-y-2">
            <div className="h-4 w-1/3 animate-pulse rounded bg-paper-200" />
            <div className="h-3 w-1/4 animate-pulse rounded bg-paper-100" />
          </div>
          <div className="h-6 w-14 animate-pulse rounded bg-paper-100" />
        </div>
      ))}
    </div>
  );
}
