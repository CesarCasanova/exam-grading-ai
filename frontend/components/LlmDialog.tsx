'use client';

import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, KeyRound, Loader2, ShieldAlert, X } from 'lucide-react';
import axios from 'axios';

export interface LlmInfo {
  provider: string;
  model: string;
  status: string;
  override: boolean;
}

export const PROVIDER_LABELS: Record<string, string> = {
  bedrock: 'Amazon Bedrock',
  anthropic: 'Claude API',
};

export const isReady = (llm: LlmInfo) => llm.status === 'ok' || llm.status === 'configured';

/** Why the configured model cannot grade, for the header banner and this dialog. */
export const notReadyReason = (llm: LlmInfo) =>
  llm.status === 'missing_key'
    ? 'Falta la API key de Claude'
    : `${PROVIDER_LABELS[llm.provider] ?? llm.provider} no responde`;

const MODELS = [
  { id: 'claude-opus-5-5', label: 'Claude Opus 5.5', hint: 'Recomendado: la mejor calidad de corrección' },
  { id: 'claude-sonnet-5-5', label: 'Claude Sonnet 5.5', hint: 'Más rápido y a mitad de precio' },
  { id: 'claude-haiku-5-5', label: 'Claude Haiku 5.5', hint: 'El más económico, para pruebas' },
];

interface LlmDialogProps {
  llm: LlmInfo | null;
  onClose: () => void;
  onChange: (llm: LlmInfo) => void;
}

export default function LlmDialog({ llm, onClose, onChange }: LlmDialogProps) {
  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState(MODELS[0].id);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const connect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiKey.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const { data } = await axios.put(`${API_URL}/v2/llm/anthropic`, { api_key: apiKey.trim(), model });
      setApiKey('');
      onChange(data);
      onClose();
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'No se pudo validar la API key. Revisa que la API esté disponible.');
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    setBusy(true);
    setError(null);
    try {
      const { data } = await axios.delete(`${API_URL}/v2/llm/anthropic`);
      onChange(data);
    } catch {
      setError('No se pudo restablecer el proveedor.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-ink/30 p-4 pt-[10vh] backdrop-blur-sm"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 8 }}
        role="dialog"
        aria-modal="true"
        aria-labelledby="llm-dialog-title"
        className="panel w-full max-w-md shadow-xl"
      >
        <div className="flex items-start justify-between border-b border-paper-200 px-6 py-4">
          <div>
            <h2 id="llm-dialog-title" className="font-display text-xl font-semibold">
              Modelo de IA
            </h2>
            {llm && (
              <p className="mt-0.5 text-sm text-ink-500">
                En uso: {PROVIDER_LABELS[llm.provider] ?? llm.provider} · {llm.model}
              </p>
            )}
          </div>
          <button onClick={onClose} className="rounded p-1 text-ink-400 hover:bg-paper-100 hover:text-ink" aria-label="Cerrar">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-4 px-6 py-5">
          {llm && !llm.override && !isReady(llm) && (
            <div className="flex gap-2 rounded-lg border border-mid-line bg-mid-bg px-3 py-2.5 text-sm text-mid">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                {notReadyReason(llm)}. Puedes calificar con la API de Claude usando tu propia API key.
              </span>
            </div>
          )}

          {llm?.override ? (
            <div className="space-y-3">
              <p className="text-sm text-ink-700">
                Estás calificando con la <strong>Claude API</strong> ({llm.model}) usando la key que ingresaste.
              </p>
              <button onClick={reset} disabled={busy} className="btn-secondary w-full">
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                Olvidar la key y volver al proveedor por defecto
              </button>
            </div>
          ) : (
            <form onSubmit={connect} className="space-y-4">
              <div>
                <label htmlFor="api-key" className="mb-1.5 block text-sm font-medium">
                  API key de Anthropic
                </label>
                <div className="relative">
                  <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
                  <input
                    ref={inputRef}
                    id="api-key"
                    type="password"
                    autoComplete="off"
                    spellCheck={false}
                    placeholder="sk-ant-…"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    className="w-full rounded-lg border border-paper-300 bg-white py-2.5 pl-9 pr-3 font-mono text-sm placeholder:text-ink-400 focus:border-accent-500 focus:outline-none focus:ring-2 focus:ring-accent-100"
                  />
                </div>
                <p className="mt-1.5 text-xs text-ink-500">
                  Créala en{' '}
                  <a
                    href="https://platform.claude.com/settings/keys"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-accent-700 underline underline-offset-2"
                  >
                    platform.claude.com
                  </a>
                  .
                </p>
              </div>

              <fieldset>
                <legend className="mb-1.5 text-sm font-medium">Modelo</legend>
                <div className="space-y-1.5">
                  {MODELS.map((m) => (
                    <label
                      key={m.id}
                      className={`flex cursor-pointer items-start gap-3 rounded-lg border px-3 py-2.5 transition-colors ${
                        model === m.id ? 'border-accent-500 bg-accent-50' : 'border-paper-200 hover:bg-paper/60'
                      }`}
                    >
                      <input
                        type="radio"
                        name="model"
                        value={m.id}
                        checked={model === m.id}
                        onChange={() => setModel(m.id)}
                        className="mt-1 accent-accent-600"
                      />
                      <span>
                        <span className="block text-sm font-medium">{m.label}</span>
                        <span className="block text-xs text-ink-500">{m.hint}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </fieldset>

              <div className="flex gap-2 rounded-lg bg-paper-100 px-3 py-2.5 text-xs leading-relaxed text-ink-700">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-ink-500" />
                <span>
                  Los exámenes se enviarán a Anthropic para calificarlos. La key solo se guarda en la memoria del servidor
                  y se pierde al reiniciarlo.
                </span>
              </div>

              <button type="submit" disabled={!apiKey.trim() || busy} className="btn-primary w-full">
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                {busy ? 'Validando…' : 'Validar y usar Claude'}
              </button>
            </form>
          )}

          {error && (
            <p role="alert" className="rounded-lg border border-low-line bg-low-bg px-3 py-2 text-sm text-low">
              {error}
            </p>
          )}
        </div>
      </motion.div>
    </motion.div>
  );
}
