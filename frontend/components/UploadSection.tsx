'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useDropzone } from 'react-dropzone';
import { Check, CheckCircle2, AlertCircle, ChevronRight, FileText, History, Loader2, RefreshCw, Upload, Users, X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import { API_URL, dateFormat, type ExamOverview } from '@/lib/api';

/** The solution students are graded against: just uploaded, or picked from the stored ones. */
export interface ExamRef {
  exam_id: string;
  filename: string;
  questions: number;
  points: number;
}

export const toExamRef = (e: { exam_id: string; filename: string; questions_detected: number; total_points: number }): ExamRef => ({
  exam_id: e.exam_id,
  filename: e.filename,
  questions: e.questions_detected,
  points: e.total_points,
});

interface UploadSectionProps {
  /** The selected solution; kept in the URL by the page so a reload keeps it. */
  exam: ExamRef | null;
  setExam: (exam: ExamRef | null) => void;
}

const ACCEPT = {
  'application/pdf': ['.pdf'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
  'application/msword': ['.doc'],
};

function StepBadge({ n, done, active }: { n: number; done: boolean; active: boolean }) {
  return (
    <div
      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${
        done
          ? 'bg-accent-600 text-white'
          : active
          ? 'border-2 border-accent-600 text-accent-700'
          : 'border-2 border-paper-300 text-ink-400'
      }`}
    >
      {done ? <Check className="h-4 w-4" /> : n}
    </div>
  );
}

function FileRow({ name, onRemove }: { name: string; onRemove?: () => void }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border border-paper-200 bg-paper/50 px-3 py-2">
      <div className="flex min-w-0 items-center gap-2.5">
        <FileText className="h-4 w-4 shrink-0 text-ink-400" />
        <span className="truncate text-sm font-medium text-ink-700">{name}</span>
      </div>
      {onRemove && (
        <button
          onClick={onRemove}
          className="rounded p-1 text-ink-400 transition-colors hover:bg-low-bg hover:text-low"
          aria-label={`Quitar ${name}`}
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}

export default function UploadSection({ exam, setExam }: UploadSectionProps) {
  const router = useRouter();
  const [loading, setLoading] = useState<'solution' | 'grading' | null>(null);
  const [solutionFile, setSolutionFile] = useState<File | null>(null);
  const [studentFiles, setStudentFiles] = useState<File[]>([]);
  const [savedExams, setSavedExams] = useState<ExamOverview[]>([]);
  const [status, setStatus] = useState<{ type: 'success' | 'error' | 'info'; message: string } | null>(null);

  const solutionUploaded = exam !== null;
  const graded = savedExams.find((e) => e.exam_id === exam?.exam_id)?.students_graded ?? 0;
  const otherExams = savedExams.filter((e) => e.exam_id !== exam?.exam_id).slice(0, 5);

  useEffect(() => {
    axios
      .get(`${API_URL}/v2/exams`, { params: { limit: 6 } })
      .then(({ data }) => setSavedExams(data))
      .catch(() => setSavedExams([]));
  }, [exam?.exam_id]);

  const changeSolution = () => {
    setExam(null);
    setSolutionFile(null);
    setStatus(null);
  };

  const solutionDropzone = useDropzone({
    accept: ACCEPT,
    maxFiles: 1,
    onDrop: (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        setSolutionFile(acceptedFiles[0]);
      }
    },
  });

  const studentsDropzone = useDropzone({
    accept: ACCEPT,
    multiple: true,
    disabled: !solutionUploaded,
    onDrop: (acceptedFiles) => {
      setStudentFiles((prev) => [...prev, ...acceptedFiles]);
    },
  });

  const uploadSolution = async () => {
    if (!solutionFile) return;

    setLoading('solution');
    setStatus(null);

    const formData = new FormData();
    formData.append('file', solutionFile);

    try {
      const response = await axios.post(`${API_URL}/v2/exams`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setExam(toExamRef(response.data));
      setSolutionFile(null);
    } catch (error: any) {
      setStatus({
        type: 'error',
        message: `No se pudo cargar la solución: ${error.response?.data?.detail || error.message}`,
      });
    } finally {
      setLoading(null);
    }
  };

  const gradeExams = async () => {
    if (studentFiles.length === 0) return;

    setLoading('grading');
    setStatus(null);

    const formData = new FormData();
    studentFiles.forEach((file) => {
      formData.append('files', file);
    });

    try {
      if (!exam) throw new Error('Primero elige la solución del examen');
      const { data: job } = await axios.post(`${API_URL}/v2/exams/${exam.exam_id}/gradings`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      // Grading runs in the background: its page follows the progress, and survives a reload.
      router.push(`/evaluaciones/${job.job_id}`);
    } catch (error: any) {
      setStatus({
        type: 'error',
        message: `Error al calificar: ${error.response?.data?.detail || error.message}`,
      });
      setLoading(null);
    }
  };

  const removeStudentFile = (index: number) => {
    setStudentFiles((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        {/* Step 1: Solution */}
        <div className="panel flex flex-col p-6">
          <div className="mb-5 flex items-start gap-3">
            <StepBadge n={1} done={solutionUploaded} active={!solutionUploaded} />
            <div>
              <h2 className="font-display text-xl font-semibold">Solución del profesor</h2>
              <p className="text-sm text-ink-500">El examen con las respuestas correctas y el puntaje de cada pregunta.</p>
            </div>
          </div>

          {exam ? (
            <div className="flex flex-1 flex-col justify-center rounded-xl border border-accent-100 bg-accent-50 p-5">
              <div className="flex items-center justify-between gap-3">
                <div className="flex min-w-0 items-center gap-2.5">
                  <FileText className="h-5 w-5 shrink-0 text-accent-600" />
                  <span className="truncate font-medium">{exam.filename}</span>
                </div>
                <button
                  onClick={changeSolution}
                  disabled={loading !== null}
                  className="flex shrink-0 items-center gap-1.5 text-sm font-medium text-accent-700 hover:underline disabled:opacity-50"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Cambiar
                </button>
              </div>
              <div className="mt-4 flex gap-8">
                <div>
                  <div className="font-display text-3xl font-semibold">{exam.questions}</div>
                  <div className="text-xs text-ink-500">preguntas detectadas</div>
                </div>
                <div>
                  <div className="font-display text-3xl font-semibold">{exam.points}</div>
                  <div className="text-xs text-ink-500">puntos en total</div>
                </div>
                <div>
                  <div className="font-display text-3xl font-semibold">{graded}</div>
                  <div className="text-xs text-ink-500">{graded === 1 ? 'estudiante calificado' : 'estudiantes calificados'}</div>
                </div>
              </div>
              {graded > 0 && (
                <Link
                  href={`/soluciones/${exam.exam_id}`}
                  className="mt-4 flex items-center gap-1.5 self-start text-sm font-medium text-accent-700 hover:underline"
                >
                  <Users className="h-3.5 w-3.5" />
                  Ver todos los estudiantes de esta solución
                </Link>
              )}
            </div>
          ) : (
            <>
              <div
                {...solutionDropzone.getRootProps()}
                className={`dropzone flex-1 ${solutionDropzone.isDragActive ? 'dropzone-active' : ''}`}
              >
                <input {...solutionDropzone.getInputProps()} />
                <Upload className="mb-3 h-7 w-7 text-ink-400" />
                <p className="font-medium text-ink-700">
                  {solutionDropzone.isDragActive ? 'Suelta el archivo aquí' : 'Arrastra el archivo o haz clic'}
                </p>
                <p className="mt-1 text-xs text-ink-500">PDF o DOCX</p>
              </div>

              {solutionFile && (
                <div className="mt-3">
                  <FileRow name={solutionFile.name} onRemove={() => setSolutionFile(null)} />
                </div>
              )}

              <button onClick={uploadSolution} disabled={!solutionFile || loading !== null} className="btn-primary mt-4 w-full">
                {loading === 'solution' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                {loading === 'solution' ? 'Leyendo la solución…' : 'Cargar solución'}
              </button>

              {otherExams.length > 0 && (
                <div className="mt-5">
                  <p className="eyebrow mb-2 flex items-center gap-1.5">
                    <History className="h-3.5 w-3.5" />
                    O continúa con una solución guardada
                  </p>
                  <div className="divide-y divide-paper-200 overflow-hidden rounded-lg border border-paper-200">
                    {otherExams.map((e) => (
                      <button
                        key={e.exam_id}
                        onClick={() => {
                          setExam(toExamRef(e));
                          setStatus(null);
                        }}
                        disabled={loading !== null}
                        className="flex w-full items-center gap-3 px-3 py-2.5 text-left transition-colors hover:bg-accent-50"
                      >
                        <FileText className="h-4 w-4 shrink-0 text-ink-400" />
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-sm font-medium">{e.filename}</span>
                          <span className="block text-xs text-ink-500">
                            {e.questions_detected} preguntas · {e.students_graded}{' '}
                            {e.students_graded === 1 ? 'estudiante' : 'estudiantes'} ·{' '}
                            {dateFormat.format(new Date(e.last_graded_at ?? e.created_at))}
                          </span>
                        </span>
                        <ChevronRight className="h-4 w-4 shrink-0 text-ink-400" />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Step 2: Student exams */}
        <div className={`panel flex flex-col p-6 transition-opacity ${solutionUploaded ? '' : 'opacity-70'}`}>
          <div className="mb-5 flex items-start gap-3">
            <StepBadge n={2} done={false} active={solutionUploaded} />
            <div>
              <h2 className="font-display text-xl font-semibold">Exámenes de los estudiantes</h2>
              <p className="text-sm text-ink-500">
                Puedes seleccionar varios archivos a la vez y calificar por tandas con la misma solución.
              </p>
            </div>
          </div>

          <div
            {...studentsDropzone.getRootProps()}
            className={`dropzone flex-1 ${
              !solutionUploaded ? 'dropzone-disabled' : studentsDropzone.isDragActive ? 'dropzone-active' : ''
            }`}
          >
            <input {...studentsDropzone.getInputProps()} />
            <Users className="mb-3 h-7 w-7 text-ink-400" />
            <p className="font-medium text-ink-700">
              {!solutionUploaded
                ? 'Primero elige o carga la solución'
                : studentsDropzone.isDragActive
                ? 'Suelta los archivos aquí'
                : 'Arrastra los archivos o haz clic'}
            </p>
            <p className="mt-1 text-xs text-ink-500">PDF o DOCX</p>
          </div>

          <AnimatePresence>
            {studentFiles.length > 0 && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                className="mt-3 max-h-52 space-y-1.5 overflow-y-auto pr-1"
              >
                {studentFiles.map((file, index) => (
                  <FileRow key={`${file.name}-${index}`} name={file.name} onRemove={() => removeStudentFile(index)} />
                ))}
              </motion.div>
            )}
          </AnimatePresence>

          <button
            onClick={gradeExams}
            disabled={studentFiles.length === 0 || !solutionUploaded || loading !== null}
            className="btn-primary mt-4 w-full"
          >
            {loading === 'grading' ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
            {loading === 'grading'
              ? 'Enviando exámenes…'
              : studentFiles.length > 0
              ? `Calificar ${studentFiles.length} ${studentFiles.length === 1 ? 'examen' : 'exámenes'}`
              : 'Calificar exámenes'}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {status && (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            role="status"
            className={`flex items-center gap-2.5 rounded-xl border px-4 py-3 text-sm font-medium ${
              status.type === 'success'
                ? 'border-good-line bg-good-bg text-good'
                : status.type === 'error'
                ? 'border-low-line bg-low-bg text-low'
                : 'border-accent-100 bg-accent-50 text-accent-700'
            }`}
          >
            {status.type === 'success' ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <AlertCircle className="h-4 w-4 shrink-0" />
            )}
            <span>{status.message}</span>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
