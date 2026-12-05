import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SAJAK | Venue Intelligence",
  description: "Live venue occupancy, queue intelligence, and staff planning demo.",
  icons: {
    icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%231e3a5f'/><text x='16' y='22' text-anchor='middle' font-family='sans-serif' font-weight='bold' font-size='18' fill='%2393c5fd'>S</text></svg>",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-background font-sans text-foreground">
        {children}
      </body>
    </html>
  );
}
