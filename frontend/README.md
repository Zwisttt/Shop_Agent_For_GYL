# 宫延楼门店超级 AI 系统前端

基于 React、TypeScript、Vinext 和 Vite 的独立前端项目。

## 启动

先确保后端已在 `http://127.0.0.1:8000` 运行，然后执行：

```bash
./start.sh
```

或手动执行：

```bash
npm install
cp .env.example .env.local
npm run dev
```

访问 http://localhost:3000。

如需更改 API 地址，编辑 `.env.local`：

```bash
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

## 验证

```bash
npm run lint
npm run typecheck
npm test
```
