import "./globals.css";
import type React from "react";

export const metadata = { title: "Bill Insights" };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head />
      <body className="min-h-screen">
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />

        <header className="bg-white border-b border-gray-200">
          <div className="container py-4 flex items-center justify-between">
            <h1 className="text-2xl font-semibold">Bill Insights</h1>
          </div>
        </header>

        <main className="container py-6">{children}</main>
      </body>
    </html>
  );
}
