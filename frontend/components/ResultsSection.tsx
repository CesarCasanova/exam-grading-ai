'use client';

import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Award, AlertTriangle, CheckCircle2, XCircle, Download } from 'lucide-react';
import { useState } from 'react';
import axios from 'axios';

interface ResultsSectionProps {
  results: any;
}

export default function ResultsSection({ results }: ResultsSectionProps) {
  const [downloadingIndex, setDownloadingIndex] = useState<number | null>(null);
  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  if (!results || !results.results || results.results.length === 0) {
    return null;
  }

  const downloadPDF = async (studentIndex: number, studentName: string) => {
    setDownloadingIndex(studentIndex);

    try {
      const response = await axios.post(
        `${API_URL}/download-report/${studentIndex}`,
        results,
        {
          responseType: 'blob',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      // Crear URL del blob
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);

      // Crear link temporal y descargar
      const link = document.createElement('a');
      link.href = url;
      link.download = `reporte_${studentName.replace(/\.(pdf|docx|doc)$/i, '')}.pdf`;
      document.body.appendChild(link);
      link.click();

      // Limpiar
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error: any) {
      console.error('Error descargando PDF:', error);
      alert('Error al descargar el reporte PDF. Por favor intenta de nuevo.');
    } finally {
      setDownloadingIndex(null);
    }
  };

  const getScoreColor = (percentage: number) => {
    if (percentage >= 90) return 'text-green-600';
    if (percentage >= 70) return 'text-blue-600';
    if (percentage >= 50) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getScoreBadge = (percentage: number) => {
    if (percentage >= 90) return 'badge-success';
    if (percentage >= 70) return 'badge-info';
    if (percentage >= 50) return 'badge-warning';
    return 'badge-danger';
  };

  const getScoreIcon = (percentage: number) => {
    if (percentage >= 90) return <Award className="w-6 h-6" />;
    if (percentage >= 70) return <TrendingUp className="w-6 h-6" />;
    if (percentage >= 50) return <AlertTriangle className="w-6 h-6" />;
    return <TrendingDown className="w-6 h-6" />;
  };

  return (
    <div className="space-y-8">
      <div className="text-center mb-8">
        <h2 className="section-title">Resultados de Evaluación</h2>
        <p className="section-subtitle">
          {results.total_students} {results.total_students === 1 ? 'estudiante evaluado' : 'estudiantes evaluados'}
        </p>
      </div>

      {results.results.map((result: any, index: number) => (
        <motion.div
          key={index}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: index * 0.1 }}
          className="card hover-lift"
        >
          {/* Student Header */}
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-6 pb-6 border-b border-slate-200">
            <div className="flex items-center gap-4">
              <div className={`w-16 h-16 rounded-2xl bg-gradient-to-br from-primary-100 to-accent-100 flex items-center justify-center ${getScoreColor(result.percentage)}`}>
                {getScoreIcon(result.percentage)}
              </div>
              <div>
                <h3 className="text-2xl font-bold text-cyan-600">
                  {result.student_name.replace(/\.(pdf|docx|doc)$/i, '')}
                </h3>
                <p className="text-sm text-slate-500">
                  Calificación: {result.total_score.toFixed(2)} / {result.max_score.toFixed(2)} puntos
                </p>
              </div>
            </div>

            <div className="flex flex-col items-end gap-3">
              <div className={`text-5xl font-bold ${getScoreColor(result.percentage)}`}>
                {result.percentage.toFixed(1)}%
              </div>
              <div className="flex gap-2">
                <span className={`badge ${getScoreBadge(result.percentage)}`}>
                  {result.percentage >= 90
                    ? 'Excelente'
                    : result.percentage >= 70
                    ? 'Bueno'
                    : result.percentage >= 50
                    ? 'Aceptable'
                    : 'Necesita Mejorar'}
                </span>
                <button
                  onClick={() => downloadPDF(index, result.student_name)}
                  disabled={downloadingIndex === index}
                  className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  title="Descargar reporte en PDF"
                >
                  <Download className="w-4 h-4" />
                  {downloadingIndex === index ? 'Generando...' : 'PDF'}
                </button>
              </div>
            </div>
          </div>

          {/* General Feedback */}
          <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
            <h4 className="font-semibold text-blue-900 mb-2 flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5" />
              Retroalimentación General
            </h4>
            <p className="text-blue-800 leading-relaxed">{result.general_feedback}</p>
          </div>

          {/* Questions Feedback */}
          <div className="space-y-4">
            <h4 className="font-semibold text-cyan-800 text-lg mb-4">
              Detalle por Pregunta
            </h4>

            {result.questions_feedback.map((question: any, qIndex: number) => (
              <motion.div
                key={qIndex}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: qIndex * 0.1 }}
                className="border border-slate-200 rounded-lg p-4 bg-slate-50 hover:bg-white transition-colors"
              >
                {/* Question Header */}
                <div className="flex justify-between items-start mb-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-2">
                      <span className="bg-primary-600 text-white px-3 py-1 rounded-full text-sm font-semibold">
                        Pregunta {question.question_number}
                      </span>
                      <span className="text-sm text-slate-600">
                        {question.score.toFixed(1)} / {question.max_score.toFixed(1)} pts
                      </span>
                    </div>
                    <p className="text-sm text-slate-700 font-medium line-clamp-2">
                      {question.question_text}
                    </p>
                  </div>
                  <div className={`text-2xl font-bold ml-4 ${
                    (question.score / question.max_score) * 100 >= 70
                      ? 'text-green-600'
                      : (question.score / question.max_score) * 100 >= 50
                      ? 'text-yellow-600'
                      : 'text-red-600'
                  }`}>
                    {((question.score / question.max_score) * 100).toFixed(0)}%
                  </div>
                </div>

                {/* Student Answer */}
                <div className="mb-3 p-3 bg-white border border-slate-200 rounded">
                  <p className="text-xs font-semibold text-slate-500 uppercase mb-1">
                    Respuesta del Estudiante
                  </p>
                  <p className="text-sm text-slate-700 line-clamp-3">
                    {question.student_answer}
                  </p>
                </div>

                {/* Feedback */}
                <div className="mb-3 p-3 bg-blue-50 border border-blue-100 rounded">
                  <p className="text-xs font-semibold text-blue-700 uppercase mb-1">
                    Retroalimentación
                  </p>
                  <p className="text-sm text-blue-900">
                    {question.feedback}
                  </p>
                </div>

                {/* Key Points */}
                {(question.key_points_covered.length > 0 || question.key_points_missed.length > 0) && (
                  <div className="grid md:grid-cols-2 gap-3">
                    {/* Points Covered */}
                    {question.key_points_covered.length > 0 && (
                      <div className="p-3 bg-green-50 border border-green-200 rounded">
                        <p className="text-xs font-semibold text-green-700 uppercase mb-2 flex items-center gap-1">
                          <CheckCircle2 className="w-4 h-4" />
                          Puntos Cubiertos
                        </p>
                        <ul className="space-y-1">
                          {question.key_points_covered.map((point: string, pIndex: number) => (
                            <li key={pIndex} className="text-sm text-green-800 flex items-start gap-2">
                              <span className="text-green-500 mt-1">✓</span>
                              <span>{point}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Points Missed */}
                    {question.key_points_missed.length > 0 && (
                      <div className="p-3 bg-red-50 border border-red-200 rounded">
                        <p className="text-xs font-semibold text-red-700 uppercase mb-2 flex items-center gap-1">
                          <XCircle className="w-4 h-4" />
                          Puntos Omitidos
                        </p>
                        <ul className="space-y-1">
                          {question.key_points_missed.map((point: string, pIndex: number) => (
                            <li key={pIndex} className="text-sm text-red-800 flex items-start gap-2">
                              <span className="text-red-500 mt-1">✗</span>
                              <span>{point}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </motion.div>
            ))}
          </div>
        </motion.div>
      ))}
    </div>
  );
}
