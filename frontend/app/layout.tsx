import type { Metadata } from 'next';
import { Fraunces, Inter } from 'next/font/google';
import Header from '@/components/Header';
import './globals.css';

const inter = Inter({ subsets: ['latin'], variable: '--font-sans' });
const fraunces = Fraunces({ subsets: ['latin'], variable: '--font-display' });

export const metadata: Metadata = {
  title: 'Calificación de exámenes con IA',
  description: 'Califica exámenes contra la solución del profesor, con revisión humana cuando hay dudas.',
  keywords: ['AI', 'Exam Grading', 'Education', 'Machine Learning'],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es" className={`scroll-smooth ${inter.variable} ${fraunces.variable}`}>
      <body>
        <div className="min-h-screen">
          <Header />
          {children}
        </div>
      </body>
    </html>
  );
}
