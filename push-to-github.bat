@echo off
chcp 65001 > nul
echo ======================================
echo 🚀 Aeternova GitHub 推送脚本
echo ======================================
echo.

REM 检查 Git 状态
echo [1/5] 检查 Git 状态...
git status > nul 2>&1
if errorlevel 1 (
    echo ❌ 错误：这不是一个 Git 仓库
    echo 请先运行: git init
    pause
    exit /b 1
)

REM 检查远程仓库
echo [2/5] 检查远程仓库...
git remote -v | findstr origin > nul
if errorlevel 1 (
    echo ⚠️ 未配置远程仓库
    echo.
    echo 请选择以下选项之一：
    echo   1. 输入现有仓库的 URL
    echo   2. 输入在 GitHub 上创建的仓库名称
    echo   3. 手动添加远程仓库后重新运行此脚本
    echo.
    set /p REMOTE_URL="请输入仓库 URL 或名称 (例如: https://github.com/username/aeternova.git 或 username/aeternova): "
    
    REM 如果只输入了用户名/仓库名，补充完整的 URL
    echo %REMOTE_URL% | findstr "github.com" > nul
    if errorlevel 1 (
        set FULL_URL=https://github.com/%REMOTE_URL%.git
    ) else (
        if not "%REMOTE_URL:~-4%"==".git" (
            set FULL_URL=%REMOTE_URL%.git
        ) else (
            set FULL_URL=%REMOTE_URL%
        )
    )
    
    echo.
    echo 📝 添加远程仓库: %FULL_URL%
    git remote add origin %FULL_URL%
)

REM 获取远程仓库信息
echo [3/5] 获取远程仓库信息...
git remote get-url origin > nul 2>&1
if errorlevel 1 (
    echo ❌ 错误：无法获取远程仓库信息
    echo 请确保已正确配置远程仓库
    pause
    exit /b 1
)

REM 显示提交信息
echo [4/5] 显示提交历史...
echo.
git log --oneline -5
echo.

REM 推送到 GitHub
echo [5/5] 推送到 GitHub...
echo.
git push -u origin master
echo.

if errorlevel 1 (
    echo ❌ 推送失败！
    echo.
    echo 可能的原因：
    echo   1. 仓库不存在或 URL 错误
    echo   2. 没有推送权限（需要先在 GitHub 上创建仓库）
    echo   3. 分支名冲突（master vs main）
    echo.
    echo 解决方案：
    echo   1. 在 GitHub 上创建新仓库
    echo   2. 使用正确的仓库 URL
    echo   3. 如有权限问题，检查 SSH key 或访问令牌
    echo.
) else (
    echo ======================================
    echo ✅ 推送成功！
    echo ======================================
    echo.
    echo 🎉 你的项目已成功推送到 GitHub！
    echo.
    echo 下一步：
    echo   1. 访问 GitHub 查看你的仓库
    echo   2. 添加项目描述和标签
    echo   3. 邀请协作者
    echo.
)

pause
