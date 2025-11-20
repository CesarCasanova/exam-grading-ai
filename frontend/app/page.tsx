'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { 
  Upload, 
  FileText, 
  Users, 
  CheckCircle, 
  AlertCircle,
  Download,
  Sparkles,
  GraduationCap,
  BarChart3
} from 'lucide-react';
import UploadSection from '@/components/UploadSection';
import ResultsSection from '@/components/ResultsSection';
import StatsCard from '@/components/StatsCard';
import Header from '@/components/Header';

export default function Home() {
  const [solutionUploaded, setSolutionUploaded] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  return (
    <div className="min-h-screen">
      <main className="container mx-auto px-4 py-12 max-w-7xl">
      {/*}
      <Header />
      {*/}
        {/* Hero Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <div className="inline-flex items-center gap-2 bg-primary-100 text-primary-700 px-4 py-2 rounded-full mb-6">
            <Sparkles className="w-4 h-4" />
            <span className="text-sm font-semibold">Powered by AI - 100% Local</span>
          </div>
          
          <h1 className="text-5xl md:text-6xl font-bold text-cyan-300 mb-6">
            Sistema de{' '}
            <span className="gradient-text">
              Calificación Inteligente
            </span>
          </h1>
          
          <p className="text-xl text-slate-600 max-w-3xl mx-auto leading-relaxed">
            Automatiza la evaluación de exámenes con inteligencia artificial.
            Retroalimentación detallada, calificación por pregunta y análisis de contenido.
          </p>

          {/* Stats Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-12">
            <StatsCard
              icon={<GraduationCap className="w-8 h-8" />}
              title="Evaluación Inteligente"
              description="IA que comprende y analiza respuestas complejas"
            />
            <StatsCard
              icon={<BarChart3 className="w-8 h-8" />}
              title="Análisis Detallado"
              description="Puntos cubiertos y omitidos por cada estudiante"
            />
            <StatsCard
              icon={<CheckCircle className="w-8 h-8" />}
              title="100% Local"
              description="Privacidad garantizada, sin envío de datos"
            />
          </div>
        </motion.div>

        {/* Upload Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="mb-12"
        >
          <UploadSection
            solutionUploaded={solutionUploaded}
            setSolutionUploaded={setSolutionUploaded}
            setResults={setResults}
            loading={loading}
            setLoading={setLoading}
          />
        </motion.div>

        {/* Results Section */}
        {results && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.4 }}
          >
            <ResultsSection results={results} />
          </motion.div>
        )}

        {/* Loading State */}
        {loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50"
          >
            <div className="card max-w-md text-center">
              <div className="loading-spinner mx-auto mb-4 text-primary-600"></div>
              <h3 className="text-xl font-semibold text-cyan-700 mb-2">
                Evaluando Exámenes
              </h3>
              <p className="text-slate-400">
                Analizando respuestas con IA. Esto puede tomar algunos minutos...
              </p>
            </div>
          </motion.div>
        )}
      </main>

      {/* Footer }
      <footer className="border-t border-slate-200 mt-20 py-8 bg-white/50 backdrop-blur-sm">
        <div className="container mx-auto px-4 max-w-7xl">
          <div className="flex flex-col md:flex-row justify-between items-center gap-4">
            <div className="text-slate-600 text-sm">
              © 2025 AI Exam Grading System. Desarrollado con ❤️ usando Ollama
            </div>
            <div className="flex gap-6 text-sm text-slate-600">
              <a href="/api/docs" target="_blank" className="hover:text-primary-600 transition-colors">
                Documentación API
              </a>
              <a href="https://github.com" className="hover:text-primary-600 transition-colors">
                GitHub
              </a>
            </div>
          </div>
        </div>
      </footer>

      {
      */
      }
    </div>
  );
}
