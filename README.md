# todo-cli

一个极简的待办事项 CLI 工具，使用 Python 标准库 + 本地 JSON 文件存储。

## 功能

- `add` 添加待办
- `list` 列出待办（默认隐藏已完成，`--all` 显示全部）
- `done` 标记完成
- `delete` 删除待办

## 安装

```bash
# 方式一：开发模式安装（推荐，会注册 `todo` 命令）
python3 -m venv .venv
.venv/bin/pip install -e .

# 方式二：直接运行，无需安装
python3 -m todo_cli ...
```

> macOS Homebrew Python 默认启用 PEP 668，必须使用 venv 或 `pipx`。

## 使用

```bash
# 添加
todo add "买牛奶"
# -> [1] 买牛奶

todo add "写文档"
# -> [2] 写文档

# 列出（默认只显示未完成）
todo list
# -> [1] 买牛奶

# 列出全部
todo list --all
# -> [1] 买牛奶 ✓
# -> [2] 写文档

# 标记完成
todo done 1
# -> ✓ 已完成: [1] 买牛奶 ✓

# 删除
todo delete 2
# -> 已删除: [2] 写文档
```

## 存储

数据存储在 `~/.todo.json`，结构如下：

```json
{
  "next_id": 3,
  "todos": [
    {"id": 1, "title": "买牛奶", "done": false, "created_at": "2026-06-01T09:15:32+00:00"}
  ]
}
```

可通过两种方式覆盖：

```bash
TODO_FILE=/path/to/file.json todo add "x"     # 环境变量
todo --file /path/to/file.json add "x"         # 命令行参数
```

参数优先级：`--file` > `$TODO_FILE` > `~/.todo.json`。

## 退出码

- `0` 成功
- `1` 业务错误（如 ID 不存在）
- `2` 参数错误（如缺少子命令、未知子命令）

## 开发

```bash
# 运行测试（26 个用例）
python3 -m unittest discover -v

# 项目结构
├── pyproject.toml          # 项目元数据 + console_scripts 入口
├── todo_cli/
│   ├── __init__.py
│   ├── __main__.py         # 允许 python -m todo_cli
│   ├── cli.py              # argparse + 子命令路由
│   ├── storage.py          # JSON CRUD + 原子写入
│   └── models.py           # Todo dataclass
└── tests/
    ├── test_storage.py     # 存储层单元测试
    └── test_cli.py         # CLI 集成测试
```

无外部依赖，仅使用 Python 3.9+ 标准库。

## License

MIT
