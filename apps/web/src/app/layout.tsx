import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import '../styles/tokens.css';
import '../styles/carbon-v14.css';

export const metadata: Metadata = {
  title: 'FraudShield — Carbon Frosted Bento',
  description: 'Precision Finance Risk-Ops Workbench (Carbon v1.4 Design System)',
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme="dark" data-motion="auto">
      <body>{children}</body>
    </html>
  );
}
