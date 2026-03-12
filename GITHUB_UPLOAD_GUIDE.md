# GitHub上传完整指南

## 📋 前置准备

### 1. 安装Git

**Windows**:
- 下载: https://git-scm.com/download/win
- 安装时选择默认选项即可

**验证安装**:
```bash
git --version
```

### 2. 创建GitHub账户

- 访问 https://github.com
- 注册新账户（如果还没有）
- 验证邮箱

### 3. 生成SSH密钥（推荐）

```bash
# 生成SSH密钥
ssh-keygen -t rsa -b 4096 -C "your.email@example.com"

# 一直按Enter使用默认设置
# 密钥会保存在 ~/.ssh/id_rsa.pub

# 查看公钥
cat ~/.ssh/id_rsa.pub
```

在GitHub上添加SSH密钥：
1. 登录GitHub
2. 点击右上角头像 → Settings
3. 左侧菜单 → SSH and GPG keys
4. 点击 New SSH key
5. 粘贴公钥内容

---

## 🚀 上传步骤

### 步骤1：初始化本地仓库

```bash
cd c:\Users\24366\Desktop\randlanet

# 初始化git
git init

# 配置用户信息
git config user.name "Your Name"
git config user.email "your.email@example.com"

# 验证配置
git config --list
```

### 步骤2：添加文件到暂存区

```bash
# 添加所有文件（会遵守.gitignore）
git add .

# 查看暂存区状态
git status
```

### 步骤3：提交到本地仓库

```bash
# 创建第一次提交
git commit -m "Initial commit: RandLA-Net fruit segmentation improvements

- Module 1: Cascade fruit detection segmentation framework
- Module 2: Adaptive class-balanced sampling strategy
- Comprehensive documentation and integration guides"
```

### 步骤4：在GitHub创建新仓库

1. 登录GitHub
2. 点击右上角 `+` → New repository
3. 填写信息：
   - **Repository name**: `randlanet-fruit-segmentation`
   - **Description**: `RandLA-Net improvements for fruit point cloud segmentation`
   - **Visibility**: Public（公开）或 Private（私有）
   - **Initialize this repository with**: 不勾选（因为我们已有本地代码）
4. 点击 Create repository

### 步骤5：添加远程仓库

```bash
# 使用SSH（推荐）
git remote add origin git@github.com:yourusername/randlanet-fruit-segmentation.git

# 或使用HTTPS
git remote add origin https://github.com/yourusername/randlanet-fruit-segmentation.git

# 验证
git remote -v
```

### 步骤6：推送到GitHub

```bash
# 重命名分支为main（GitHub默认）
git branch -M main

# 推送代码
git push -u origin main

# 后续推送只需要
git push
```

---

## 📝 常用Git命令

### 查看状态

```bash
# 查看当前状态
git status

# 查看提交历史
git log

# 查看简洁的提交历史
git log --oneline
```

### 修改和提交

```bash
# 查看修改内容
git diff

# 添加特定文件
git add filename.py

# 提交修改
git commit -m "Commit message"

# 修改最后一次提交
git commit --amend
```

### 分支管理

```bash
# 创建新分支
git branch feature/new-feature

# 切换分支
git checkout feature/new-feature

# 创建并切换分支
git checkout -b feature/new-feature

# 合并分支
git merge feature/new-feature

# 删除分支
git branch -d feature/new-feature
```

### 推送和拉取

```bash
# 推送到远程
git push origin main

# 拉取远程更新
git pull origin main

# 强制推送（谨慎使用）
git push -f origin main
```

---

## 🔄 工作流程示例

### 场景1：修改代码后上传

```bash
# 1. 查看修改
git status

# 2. 添加修改
git add .

# 3. 提交
git commit -m "Update adaptive sampling parameters"

# 4. 推送
git push
```

### 场景2：创建新功能分支

```bash
# 1. 创建分支
git checkout -b feature/color-prior-enhancement

# 2. 修改代码
# ... 编辑文件 ...

# 3. 提交
git add .
git commit -m "Add color prior enhancement module"

# 4. 推送分支
git push -u origin feature/color-prior-enhancement

# 5. 在GitHub上创建Pull Request
# 访问GitHub仓库，会看到"Compare & pull request"按钮
```

### 场景3：同步远程更新

```bash
# 1. 拉取最新代码
git pull origin main

# 2. 如果有冲突，手动解决
# ... 编辑冲突文件 ...

# 3. 提交合并
git add .
git commit -m "Merge remote changes"

# 4. 推送
git push
```

---

## 🔄 版本回滚指南

### 场景1：撤销本地修改（未提交）

```bash
# 撤销单个文件的修改
git checkout -- filename.py

# 撤销所有文件的修改
git checkout -- .

# 撤销暂存区的修改（已add但未commit）
git reset HEAD filename.py

# 撤销所有暂存区的修改
git reset HEAD .
```

### 场景2：撤销已提交的修改

#### 方式1：使用 `git revert`（推荐，保留历史）

```bash
# 查看提交历史
git log --oneline

# 撤销最后一次提交（创建新的撤销提交）
git revert HEAD

# 撤销指定提交
git revert <commit-hash>

# 推送到GitHub
git push
```

**优点**: 保留完整的提交历史，安全可靠

#### 方式2：使用 `git reset`（谨慎使用，改写历史）

```bash
# 撤销最后一次提交（保留修改）
git reset --soft HEAD~1

# 撤销最后一次提交（丢弃修改）
git reset --hard HEAD~1

# 撤销最后N次提交
git reset --hard HEAD~N

# 回到指定提交
git reset --hard <commit-hash>

# 强制推送到GitHub（谨慎！）
git push -f origin main
```

**警告**: 使用 `--hard` 会丢失修改，使用 `git push -f` 会改写远程历史

### 场景3：回到之前的版本

```bash
# 查看完整的提交历史
git log

# 查看简洁的提交历史
git log --oneline

# 查看所有操作历史（包括已删除的提交）
git reflog

# 回到指定提交（创建新分支）
git checkout -b recovery <commit-hash>

# 回到指定提交（当前分支）
git reset --hard <commit-hash>
```

### 场景4：恢复已删除的分支或提交

```bash
# 查看所有操作历史
git reflog

# 找到要恢复的提交哈希值，然后
git checkout -b recovered-branch <commit-hash>

# 或者直接恢复
git reset --hard <commit-hash>
```

### 场景5：修改最后一次提交

```bash
# 修改提交信息
git commit --amend -m "New commit message"

# 修改提交内容（添加遗漏的文件）
git add forgotten_file.py
git commit --amend

# 推送修改（如果已推送到GitHub）
git push -f origin main
```

### 场景6：修改历史提交（高级）

```bash
# 交互式修改最后3次提交
git rebase -i HEAD~3

# 在编辑器中会看到：
# pick <hash1> Commit message 1
# pick <hash2> Commit message 2
# pick <hash3> Commit message 3

# 修改命令：
# pick - 保留提交
# reword - 修改提交信息
# edit - 修改提交内容
# squash - 合并到前一个提交
# drop - 删除提交

# 保存并退出编辑器，按提示完成操作
```

### 场景7：合并多个提交

```bash
# 合并最后3次提交为1个
git rebase -i HEAD~3

# 在编辑器中修改为：
# pick <hash1> Commit message 1
# squash <hash2> Commit message 2
# squash <hash3> Commit message 3

# 保存，编辑合并后的提交信息
# 完成！
```

### 场景8：分离HEAD状态恢复

```bash
# 如果看到"detached HEAD"警告
# 查看当前状态
git status

# 创建新分支保存当前状态
git checkout -b recovery-branch

# 或者回到main分支
git checkout main
```

---

## ⚠️ 常见问题

### Q1: 如何撤销修改？

```bash
# 撤销工作区修改
git checkout -- filename.py

# 撤销暂存区修改
git reset HEAD filename.py

# 撤销最后一次提交（保留修改）
git reset --soft HEAD~1

# 撤销最后一次提交（丢弃修改）
git reset --hard HEAD~1
```

### Q1.5: 版本回滚快速参考表

| 场景 | 命令 | 说明 |
|------|------|------|
| 撤销未提交的修改 | `git checkout -- .` | 恢复到上次提交 |
| 撤销已暂存的修改 | `git reset HEAD .` | 从暂存区移除 |
| 撤销最后一次提交 | `git revert HEAD` | 创建新提交来撤销（推荐） |
| 回到上一个版本 | `git reset --hard HEAD~1` | 丢弃最后一次提交 |
| 查看提交历史 | `git log --oneline` | 查看所有提交 |
| 回到指定版本 | `git reset --hard <hash>` | 回到指定提交 |
| 修改最后提交 | `git commit --amend` | 修改提交信息或内容 |
| 恢复已删除提交 | `git reflog` | 查看所有操作历史 |

### Q2: 如何删除已提交的文件？

```bash
# 从仓库删除但保留本地文件
git rm --cached filename.py

# 从仓库和本地都删除
git rm filename.py

# 提交删除
git commit -m "Remove filename.py"
```

### Q3: 如何修改提交信息？

```bash
# 修改最后一次提交
git commit --amend -m "New commit message"

# 修改历史提交（高级）
git rebase -i HEAD~3  # 修改最后3次提交
```

### Q4: 如何处理大文件？

```bash
# 使用Git LFS处理大文件
git lfs install
git lfs track "*.ply"
git add .gitattributes
git add large_file.ply
git commit -m "Add large file with LFS"
```

---

## 📊 项目结构检查清单

上传前确保以下文件都已准备好：

- [x] `.gitignore` - Git忽略文件配置
- [x] `GITHUB_README.md` - GitHub项目说明
- [x] `fruittree/cascade_fruit_segmentation.py` - 级联框架
- [x] `fruittree/adaptive_sampling.py` - 自适应采样
- [x] `fruittree/创新点.md` - 改进方案设计
- [x] `fruittree/级联框架集成说明.md` - 级联框架文档
- [x] `fruittree/自适应采样集成说明.md` - 自适应采样文档
- [x] `fruittree/集成进度总结.md` - 进度总结
- [x] `requirements.txt` - 依赖列表
- [x] 原始RandLA-Net代码

---

## 🎯 完整上传命令序列

```bash
# 1. 进入项目目录
cd c:\Users\24366\Desktop\randlanet

# 2. 初始化仓库
git init
git config user.name "Your Name"
git config user.email "your.email@example.com"

# 3. 添加所有文件
git add .

# 4. 查看状态
git status

# 5. 第一次提交
git commit -m "Initial commit: RandLA-Net fruit segmentation improvements"

# 6. 添加远程仓库（替换yourusername）
git remote add origin 

# 7. 重命名分支
git branch -M main

# 8. 推送到GitHub
git push -u origin main

# 完成！
```

---

## 📈 后续维护

### 定期更新

```bash
# 每次修改后
git add .
git commit -m "Descriptive commit message"
git push
```

### 版本发布

```bash
# 创建标签
git tag -a v1.0 -m "Release version 1.0"

# 推送标签
git push origin v1.0

# 在GitHub上创建Release
# 访问 Releases 页面，点击 Create a new release
```

### 协作开发

```bash
# 创建功能分支
git checkout -b feature/new-feature

# 开发完成后推送
git push -u origin feature/new-feature

# 在GitHub上创建Pull Request
# 等待审核和合并
```

---

## 🔗 有用的链接

- GitHub官方文档: https://docs.github.com
- Git官方文档: https://git-scm.com/doc
- GitHub Desktop（图形界面）: https://desktop.github.com
- VS Code Git集成: https://code.visualstudio.com/docs/editor/versioncontrol

---

## ✅ 检查清单

上传前确认：

- [ ] 已安装Git
- [ ] 已创建GitHub账户
- [ ] 已配置SSH密钥（可选但推荐）
- [ ] 已创建`.gitignore`文件
- [ ] 已准备好`GITHUB_README.md`
- [ ] 已初始化本地仓库
- [ ] 已在GitHub创建远程仓库
- [ ] 已添加远程仓库地址
- [ ] 已推送代码到GitHub

---

**准备好了吗？开始上传吧！** 🚀

