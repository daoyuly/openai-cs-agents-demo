@echo off
setlocal enabledelayedexpansion

echo 🚀 Setting up OpenAI CS Agents Demo with uv...

REM 检查是否安装了uv
uv --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ uv is not installed. Installing uv...
    
    REM 尝试使用pip安装
    pip install uv >nul 2>&1
    if %errorlevel% equ 0 (
        echo ✅ uv installed successfully!
    ) else (
        echo ❌ Could not install uv. Please install it manually:
        echo    Visit: https://github.com/astral-sh/uv#installation
        pause
        exit /b 1
    )
) else (
    echo ✅ uv is already installed
)

REM 检查Python版本
python --version
echo 🐍 Python version checked

REM 安装依赖
echo 📦 Installing dependencies...
uv sync

REM 检查环境变量
if "%OPENAI_API_KEY%"=="" (
    echo ⚠️  Warning: OPENAI_API_KEY environment variable is not set
    echo    Please set it with: set OPENAI_API_KEY=your_api_key
    echo    Or create a .env file in the python-backend directory
)

echo ✅ Setup complete!
echo.
echo 🎯 Next steps:
echo    1. Set your OpenAI API key: set OPENAI_API_KEY=your_api_key
echo    2. Run the backend: make dev
echo    3. Or run both frontend and backend: cd ../ui ^&^& npm run dev
echo.
echo 📚 Available commands:
echo    make install  - Install dependencies
echo    make dev      - Run in development mode
echo    make run      - Run in production mode
echo    make test     - Run tests
echo    make format   - Format code
echo    make lint     - Run linting
echo    make upgrade  - Upgrade dependencies

pause 