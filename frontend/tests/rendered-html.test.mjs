import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

async function render() {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);

  return worker.fetch(
    new Request("http://localhost/", {
      headers: { accept: "text/html" },
    }),
    {
      ASSETS: {
        fetch: async () => new Response("Not found", { status: 404 }),
      },
    },
    {
      waitUntil() {},
      passThroughOnException() {},
    },
  );
}

test("server-renders the product shell and metadata", async () => {
  const response = await render();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<html lang="zh-CN">/);
  assert.match(html, /data-app="gyl-store-ai-system"/);
  assert.match(html, /<title>宫延楼门店超级 AI 系统<\/title>/);
  assert.match(html, /门店数据、客户跟进、团队案例与 AI 经营分析一体化工作台/);
  assert.match(html, /宫延楼门店超级 AI 系统/);
  assert.doesNotMatch(html, /codex-preview|Your site is taking shape/);
});

test("product source includes all 1.0 business modules", async () => {
  const [product, packageJson, readme] = await Promise.all([
    readFile(new URL("../app/components/ProductApp.tsx", import.meta.url), "utf8"),
    readFile(new URL("../package.json", import.meta.url), "utf8"),
    readFile(new URL("../README.md", import.meta.url), "utf8"),
  ]);

  for (const moduleName of [
    "经营总览",
    "日报填报",
    "客户管理",
    "案例共享",
    "业绩榜单",
    "AI 经营助手",
    "消息中心",
    "管理后台",
  ]) {
    assert.match(product, new RegExp(moduleName));
  }

  assert.match(packageJson, /"name": "gyl-store-ai-system"/);
  assert.doesNotMatch(packageJson, /react-loading-skeleton/);
  assert.match(readme, /独立前端项目/);
  assert.match(readme, /\.\/start\.sh/);
  assert.match(readme, /NEXT_PUBLIC_API_URL/);
});
