'use client';

import { GraduationCap, Github, FileText } from 'lucide-react';
import { motion } from 'framer-motion';

export default function Header() {
  return (
    <motion.header
      initial={{ y: -100 }}
      animate={{ y: 0 }}
      transition={{ duration: 0.6 }}
      className="sticky bg-slate-900 top-0 z-40"
    >
      <nav className="container mx-auto px-4 py-4 max-w-7xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-gradient-to-br from-primary-600 to-accent-600 p-2 rounded-lg">
              <GraduationCap className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-cyan-300">
                AI Exam Grading
              </h1>
              <p className="text-xs text-white">
                Powered by Ollama
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <a
              href="/api/docs"
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-2 text-white hover:text-primary-600 transition-colors"
            >
              <FileText className="w-5 h-5" />
              <span className="hidden md:inline text-sm font-medium">API Docs</span>
            </a>
            
            <a
              href="https://github.com"
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-2 text-white hover:text-primary-600 transition-colors"
            >
              <Github className="w-5 h-5" />
              <span className="hidden md:inline text-sm font-medium">GitHub</span>
            </a>
          </div>
        </div>
      </nav>
    </motion.header>
  );
}
