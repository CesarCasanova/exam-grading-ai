import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'AI Exam Grading System',
  description: 'Automated exam grading system powered by AI',
  keywords: ['AI', 'Exam Grading', 'Education', 'Machine Learning'],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es" className="scroll-smooth">
      <body className={`${inter.className}`}>
        {children}
      </body>
    </html>
  );
}
