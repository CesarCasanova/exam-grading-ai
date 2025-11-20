'use client';

import { motion } from 'framer-motion';

interface StatsCardProps {
  icon: React.ReactNode;
  title: string;
  description: string;
}

export default function StatsCard({ icon, title, description }: StatsCardProps) {
  return (
    <motion.div
      whileHover={{ scale: 1.05 }}
      transition={{ type: 'spring', stiffness: 300 }}
      className="card hover-lift text-center"
    >
      <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-primary-100 to-accent-100 text-primary-600 rounded-2xl mb-4">
        {icon}
      </div>
      <h3 className="text-lg font-semibold text-cyan-400 mb-2">
        {title}
      </h3>
      <p className="text-sm text-slate-400">
        {description}
      </p>
    </motion.div>
  );
}
