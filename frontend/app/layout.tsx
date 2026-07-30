import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "宫延楼门店超级 AI 系统",
  description: "门店数据、客户跟进、团队案例与 AI 经营分析一体化工作台。",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body data-app="gyl-store-ai-system">{children}</body>
    </html>
  );
}
