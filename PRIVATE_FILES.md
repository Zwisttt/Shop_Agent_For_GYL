# 私密文件放置规则

不要把真实密钥、客户资料或内部文档直接写入代码。

- 后端密钥：复制 `backend/.env.example` 为 `backend/.env` 后填写。
- 前端本地配置：写入 `frontend/.env.local`。
- 客户或公司内部文档：放入根目录 `private/`。
- 独立密钥文件：放入根目录 `secrets/`。
- 本地数据库和上传内容：分别放在 `backend/data/`、`backend/uploads/`。

这些位置已加入 `.gitignore`。`.env.example` 只能保留字段名称和无敏感性的示例值。

