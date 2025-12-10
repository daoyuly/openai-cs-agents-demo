#!/bin/bash

# OpenAI CS Agents Demo - Setup Script
# This script helps you set up the project with uv

set -e

echo "🚀 Setting up OpenAI CS Agents Demo with uv..."

# 检查是否安装了uv
if ! command -v uv &> /dev/null; then
    echo "❌ uv is not installed. Installing uv..."
    
    # 尝试不同的安装方法
    if command -v curl &> /dev/null; then
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "✅ uv installed successfully!"
    elif command -v pip &> /dev/null; then
        pip install uv
        echo "✅ uv installed successfully!"
    else
        echo "❌ Could not install uv. Please install it manually:"
        echo "   Visit: https://github.com/astral-sh/uv#installation"
        exit 1
    fi
else
    echo "✅ uv is already installed"
fi

# 检查Python版本
python_version=$(python3 --version 2>&1 | grep -oP '\d+\.\d+' | head -1)
echo "🐍 Python version: $python_version"

# 安装依赖
echo "📦 Installing dependencies..."
uv sync

# 检查环境变量
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  Warning: OPENAI_API_KEY environment variable is not set"
    echo "   Please set it with: export OPENAI_API_KEY=your_api_key"
    echo "   Or create a .env file in the python-backend directory"
fi

echo "✅ Setup complete!"
echo ""
echo "🎯 Next steps:"
echo "   1. Set your OpenAI API key: export OPENAI_API_KEY=your_api_key"
echo "   2. Run the backend: make dev"
echo "   3. Or run both frontend and backend: cd ../ui && npm run dev"
echo ""
echo "📚 Available commands:"
echo "   make install  - Install dependencies"
echo "   make dev      - Run in development mode"
echo "   make run      - Run in production mode"
echo "   make test     - Run tests"
echo "   make format   - Format code"
echo "   make lint     - Run linting"
echo "   make upgrade  - Upgrade dependencies" 