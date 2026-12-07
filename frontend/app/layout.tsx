
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CodeSense",
  description: "Multimodal Agentic RAG Software Engineering Assistant",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
