.PHONY: install dev run test clean format lint

# 安装依赖
install:
	uv sync

# 开发模式运行
dev:
	uv run python -m uvicorn api:app --reload --port 8000

# 生产模式运行
run:
	uv run python -m uvicorn api:app --host 0.0.0.0 --port 8000

# 运行测试
test:
	uv run pytest

# 清理缓存
clean:
	uv cache clean

# 格式化代码
format:
	uv run black .
	uv run isort .

# 代码检查
lint:
	uv run flake8 .
	uv run mypy .

# 添加新依赖
add:
	@read -p "Enter package name: " package; \
	uv add $$package

# 添加开发依赖
add-dev:
	@read -p "Enter package name: " package; \
	uv add --dev $$package

# 更新依赖
upgrade:
	uv sync --upgrade

# 显示依赖树
tree:
	uv tree

# 检查安全漏洞
security:
	uv run safety check 