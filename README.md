# todo-cli

一个极简的待办事项工具，同时提供 **CLI** 和 **Web** 两种界面，共享 JSON 存储。

## 功能

- 4 个 CLI 子命令：`add` / `list` / `done` / `delete`
- Web 界面：Vue 3 SPA，FastAPI 后端，多用户隔离
- 共享 `storage.py`：业务逻辑写一次，两端复用

## 安装

```bash
# CLI only（无外部依赖）
python3 -m venv .venv
.venv/bin/pip install -e .

# CLI + Web（含 FastAPI / uvicorn / httpx）
.venv/bin/pip install -e .[all]
```

可选 extras：
- `web` — `fastapi`, `uvicorn`
- `test` — `httpx`（仅 TestClient 需要）
- `all` — 上述全部

> macOS Homebrew Python 默认启用 PEP 668，必须使用 venv 或 `pipx`。

## CLI 使用

```bash
todo add "买牛奶"          # -> [1] 买牛奶
todo add "写文档"          # -> [2] 写文档
todo list                  # 默认只显示未完成
todo list --all            # 包含已完成
todo done 1                # -> ✓ 已完成: [1] 买牛奶 ✓
todo delete 2              # -> 已删除: [2] 写文档
```

## Web 使用

```bash
.venv/bin/python -m todo_cli.web --port 8000
# 浏览器打开 http://127.0.0.1:8000
```

Vue 3 SPA 通过 `<script src="https://unpkg.com/vue@3">` 加载，无构建步骤。

多用户通过 cookie 隔离：每个用户对应一个 `~/.todo-{name}.json` 文件。首次访问浏览器会自动生成名为 `default` 的 cookie，可以在浏览器开发者工具里改名测试。

## 存储

CLI 默认：`~/.todo.json`
Web 默认：`~/.todo-default.json`（每用户一个 `~/.todo-{user}.json`）

CLI 路径覆盖：

```bash
TODO_FILE=/path/to/file.json todo add "x"     # 环境变量
todo --file /path/to/file.json add "x"         # 命令行参数
```

JSON 结构：

```json
{
  "next_id": 3,
  "todos": [
    {"id": 1, "title": "买牛奶", "done": false, "created_at": "2026-06-01T09:15:32+00:00"}
  ]
}
```

## 退出码（CLI）

- `0` 成功
- `1` 业务错误（如 ID 不存在）
- `2` 参数错误（缺少子命令、未知子命令等）

HTTP 状态码（Web）：

- `200/201` 成功
- `400` 请求体不合法（空标题、非法 user 标识）
- `404` ID 不存在
- `422` Pydantic 校验失败

## 开发

```bash
# 运行全部测试（37 个用例：14 存储 + 12 CLI + 11 web）
.venv/bin/python -m unittest discover -v

# 项目结构
├── pyproject.toml
├── todo_cli/
│   ├── __init__.py
│   ├── __main__.py         # python -m todo_cli 入口（CLI）
│   ├── cli.py              # argparse + 子命令路由
│   ├── storage.py          # JSON CRUD + 原子写入（CLI 和 Web 共享）
│   ├── models.py           # Todo dataclass
│   ├── web.py              # FastAPI 路由 + Vue 静态服务
│   └── static/
│       └── index.html      # Vue 3 SPA
└── tests/
    ├── test_storage.py     # 存储层单元测试
    ├── test_cli.py         # CLI 集成测试
    └── test_web.py         # FastAPI TestClient 集成测试
```

## License

MIT
