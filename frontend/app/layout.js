import "./globals.css";
export const metadata = {
  title: "JustClick AI",
  description: "Student chatbot with semesters and subjects",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}