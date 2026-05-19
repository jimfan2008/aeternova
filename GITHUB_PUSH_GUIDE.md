# GitHub 推送指南

## 当前状态

✅ **已完成：**
- Git 仓库已初始化
- 所有代码已提交
- .gitignore 已配置
- README.md 已创建
- 推送脚本已准备

⏳ **待完成：**
- 创建 GitHub 仓库
- 推送到 GitHub

---

## 方法一：使用推送脚本（推荐）

### 步骤 1：双击运行脚本

```
e:\code\aeternova\push-to-github.bat
```

### 步骤 2：输入仓库信息

脚本会提示你输入：
- **如果仓库已存在**：输入完整的仓库 URL
  ```
  https://github.com/username/aeternova.git
  ```

- **如果需要创建仓库**：输入 `username/aeternova`
  （脚本会自动补充为完整 URL）

### 步骤 3：完成推送

脚本会自动：
1. 添加远程仓库
2. 推送到 GitHub

---

## 方法二：手动推送

### 步骤 1：在 GitHub 上创建仓库

1. 访问 [GitHub](https://github.com)
2. 点击右上角的 **+** 图标
3. 选择 **New repository**
4. 填写仓库信息：
   - **Repository name**: `aeternova`
   - **Description**: `基于 Docker 的 AI 数字员工智能体系统`
   - **Public/Private**: 选择公开或私有
   - **不要勾选** "Initialize this repository with a README"

### 步骤 2：复制仓库 URL

创建成功后，GitHub 会显示仓库 URL，例如：
```
https://github.com/yourusername/aeternova.git
```

### 步骤 3：添加远程仓库

在命令行中执行：

```bash
cd e:\code\aeternova
git remote add origin https://github.com/yourusername/aeternova.git
```

### 步骤 4：推送到 GitHub

```bash
git push -u origin master
```

---

## 方法三：使用 SSH

### 步骤 1：生成 SSH 密钥

```bash
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
```

### 步骤 2：添加 SSH 密钥到 GitHub

1. 复制公钥：
   ```bash
   cat ~/.ssh/id_rsa.pub
   ```

2. 在 GitHub 上：
   - 点击头像 → Settings
   - 左侧菜单选择 "SSH and GPG keys"
   - 点击 "New SSH key"
   - 粘贴公钥

### 步骤 3：使用 SSH URL

```bash
git remote add origin git@github.com:yourusername/aeternova.git
git push -u origin master
```

---

## 常见问题

### Q1: 推送被拒绝？

**原因：** 仓库不存在或 URL 错误

**解决方案：**
1. 确认已在 GitHub 上创建仓库
2. 检查仓库 URL 是否正确
3. 确认有仓库的推送权限

### Q2: 需要身份验证？

**原因：** 没有 GitHub 访问权限

**解决方案：**
1. 使用个人访问令牌（Personal Access Token）
2. 或使用 SSH 密钥

### Q3: 分支名冲突？

**错误：** `refusing to merge unrelated histories`

**解决方案：**
```bash
git pull origin master --allow-unrelated-histories
git push -u origin master
```

---

## 推送后的操作

推送成功后：

1. ✅ **访问仓库**
   - 打开 `https://github.com/yourusername/aeternova`

2. ✅ **添加项目描述**
   - 点击 "Edit" 按钮
   - 添加描述：Aeternova - AI 数字员工智能体系统

3. ✅ **添加主题标签**
   - 添加相关标签：AI, Digital Employee, Docker, LangGraph 等

4. ✅ **创建 Release**
   - 点击 "Create a new release"
   - 版本号：v1.0.0
   - 发布说明：初始版本

5. ✅ **分享项目**
   - 分享链接到社交媒体
   - 邀请协作者

---

## 快速命令参考

```bash
# 检查 Git 状态
git status

# 查看提交历史
git log --oneline

# 查看远程仓库
git remote -v

# 添加远程仓库
git remote add origin <URL>

# 推送代码
git push -u origin master

# 强制推送（谨慎使用）
git push -u origin master --force
```

---

## 联系支持

如果遇到问题，请检查：
1. GitHub 账户是否有推送权限
2. 仓库 URL 是否正确
3. 网络连接是否正常
4. SSH key 或 token 是否配置正确

---

**祝你推送成功！🎉**
