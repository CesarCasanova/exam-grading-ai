'use client';

import { useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, X, CheckCircle, AlertCircle, Users } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

interface UploadSectionProps {
  solutionUploaded: boolean;
  setSolutionUploaded: (value: boolean) => void;
  setResults: (results: any) => void;
  loading: boolean;
  setLoading: (value: boolean) => void;
}

export default function UploadSection({
  solutionUploaded,
  setSolutionUploaded,
  setResults,
  loading,
  setLoading,
}: UploadSectionProps) {
  const [solutionFile, setSolutionFile] = useState<File | null>(null);
  const [studentFiles, setStudentFiles] = useState<File[]>([]);
  const [status, setStatus] = useState<{ type: 'success' | 'error' | 'info'; message: string } | null>(null);

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  // Dropzone for solution
  const solutionDropzone = useDropzone({
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
    },
    maxFiles: 1,
    onDrop: (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        setSolutionFile(acceptedFiles[0]);
      }
    },
  });

  // Dropzone for student exams
  const studentsDropzone = useDropzone({
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
    },
    multiple: true,
    onDrop: (acceptedFiles) => {
      setStudentFiles((prev) => [...prev, ...acceptedFiles]);
    },
  });

  const uploadSolution = async () => {
    if (!solutionFile) return;

    setLoading(true);
    setStatus(null);

    const formData = new FormData();
    formData.append('file', solutionFile);

    try {
      const response = await axios.post(`${API_URL}/upload-solution`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setStatus({
        type: 'success',
        message: `✅ Solución cargada: ${response.data.questions_detected} preguntas detectadas`,
      });
      setSolutionUploaded(true);
    } catch (error: any) {
      setStatus({
        type: 'error',
        message: `❌ Error: ${error.response?.data?.detail || error.message}`,
      });
    } finally {
      setLoading(false);
    }
  };

  const gradeExams = async () => {
    if (studentFiles.length === 0) return;

    setLoading(true);
    setStatus(null);

    const formData = new FormData();
    studentFiles.forEach((file) => {
      formData.append('files', file);
    });

    try {
      const response = await axios.post(`${API_URL}/grade-exams`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setStatus({
        type: 'success',
        message: `✅ Evaluación completada para ${response.data.total_students} estudiantes`,
      });
      setResults(response.data);
    } catch (error: any) {
      setStatus({
        type: 'error',
        message: `❌ Error: ${error.response?.data?.detail || error.message}`,
      });
    } finally {
      setLoading(false);
    }
  };

  const removeStudentFile = (index: number) => {
    setStudentFiles((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="space-y-8">
      {/* Step 1: Upload Solution */}
      <motion.div
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5 }}
        className="card"
      >
        <div className="card-header">
          <div className="flex items-center gap-3">
            <div className="bg-primary-100 text-primary-600 w-10 h-10 rounded-full flex items-center justify-center font-bold">
              1
            </div>
            <div>
              <h2 className="text-2xl font-bold text-cyan-700">
                Subir Solución del Examen
              </h2>
              <p className="text-slate-400 text-sm">
                Sube el archivo con las respuestas correctas
              </p>
            </div>
          </div>
        </div>

        <div
          {...solutionDropzone.getRootProps()}
          className={`border-3 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-300 ${
            solutionDropzone.isDragActive
              ? 'border-primary-500 bg-slate-600'
              : 'border-slate-300 hover:border-primary-400 hover:bg-slate-600'
          }`}
        >
          <input {...solutionDropzone.getInputProps()} />
          <FileText className="w-16 h-16 mx-auto mb-4 text-slate-400" />
          <p className="text-lg font-semibold text-slate-300 mb-2">
            {solutionDropzone.isDragActive
              ? 'Suelta el archivo aquí'
              : 'Arrastra el archivo o haz clic para seleccionar'}
          </p>
          <p className="text-sm text-slate-300">
            Formatos aceptados: PDF, DOCX
          </p>
        </div>

        {solutionFile && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mt-4 p-4 bg-slate-50 rounded-lg border border-slate-200 flex items-center justify-between"
          >
            <div className="flex items-center gap-3">
              <FileText className="w-5 h-5 text-primary-600" />
              <span className="font-medium text-slate-700">{solutionFile.name}</span>
            </div>
            <button
              onClick={() => setSolutionFile(null)}
              className="text-red-500 hover:text-red-700 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </motion.div>
        )}

        <button
          onClick={uploadSolution}
          disabled={!solutionFile || loading}
          className="btn-primary w-full mt-4"
        >
          <Upload className="w-5 h-5 inline mr-2" />
          Cargar Solución
        </button>
      </motion.div>

      {/* Step 2: Upload Student Exams */}
      <motion.div
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="card"
      >
        <div className="card-header">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold ${
              solutionUploaded ? 'bg-primary-100 text-primary-600' : 'bg-slate-200 text-slate-400'
            }`}>
              2
            </div>
            <div>
              <h2 className="text-2xl font-bold text-cyan-700">
                Subir Exámenes de Estudiantes
              </h2>
              <p className="text-slate-400 text-sm">
                Puedes seleccionar múltiples archivos a la vez
              </p>
            </div>
          </div>
        </div>

        <div
          {...studentsDropzone.getRootProps()}
          className={`border-3 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-300 ${
            studentsDropzone.isDragActive
              ? 'border-accent-500 bg-slate-600'
              : solutionUploaded
              ? 'border-slate-300 hover:border-accent-400 hover:bg-slate-600'
              : 'border-slate-200 hover:cursor-not-allowed'
          }`}
        >
          <input {...studentsDropzone.getInputProps()} disabled={!solutionUploaded} />
          <Users className="w-16 h-16 mx-auto mb-4 text-slate-400" />
          <p className="text-lg font-semibold text-slate-700 mb-2">
            {studentsDropzone.isDragActive
              ? 'Suelta los archivos aquí'
              : solutionUploaded
              ? 'Arrastra los archivos o haz clic para seleccionar'
              : 'Primero debes cargar la solución'}
          </p>
          <p className="text-sm text-slate-500">
            Formatos aceptados: PDF, DOCX
          </p>
        </div>

        <AnimatePresence>
          {studentFiles.length > 0 && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="mt-4 space-y-2 max-h-64 overflow-y-auto"
            >
              {studentFiles.map((file, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="p-3 bg-slate-50 rounded-lg border border-slate-200 flex items-center justify-between"
                >
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-accent-600" />
                    <span className="font-medium text-slate-700">{file.name}</span>
                  </div>
                  <button
                    onClick={() => removeStudentFile(index)}
                    className="text-red-500 hover:text-red-700 transition-colors"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>

        <button
          onClick={gradeExams}
          disabled={studentFiles.length === 0 || !solutionUploaded || loading}
          className="btn-primary w-full mt-4"
        >
          <CheckCircle className="w-5 h-5 inline mr-2" />
          Calificar Exámenes ({studentFiles.length})
        </button>
      </motion.div>

      {/* Status Messages */}
      <AnimatePresence>
        {status && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className={`status-indicator ${
              status.type === 'success'
                ? 'status-success'
                : status.type === 'error'
                ? 'status-error'
                : 'status-info'
            }`}
          >
            {status.type === 'success' ? (
              <CheckCircle className="w-5 h-5" />
            ) : (
              <AlertCircle className="w-5 h-5" />
            )}
            <span className="font-medium">{status.message}</span>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
