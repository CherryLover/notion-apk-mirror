# Notion Android APK 国内下载镜像站（notion-apk-mirror）

开源、极简、低维护成本的 **Notion Android（`notion.id`）官方原版安装包** 国内下载镜像站。

- **主访问地址**：https://notionapk.flyooo.uk
- **Pages 备用地址**：https://notion-apk-mirror.pages.dev

通过 GitHub Actions 每周自动检测 Google Play 最新版本，使用 EFF 官方开源工具 [`apkeep`](https://github.com/EFForg/apkeep)（开启 `split_apk=true,locale=zh_CN,timezone=Asia/Shanghai`）直接拉取未修改的原版完整 Split APKs，上传至 Cloudflare R2 对象存储，并通过 Cloudflare Pages 提供移动端优先的纯静态下载页面。

---

## 架构与同步流程

```text
每周一 UTC 02:00（北京时间 10:00）或手动 workflow_dispatch
        │
        ▼
[1. check_version.py] 请求 Google Play 解析 notion.id 最新版本号
        │  与 web/latest.json 对比；无更新且未勾选 force 则直接退出
        ▼
[2. EFF apkeep] 从 Google Play 拉取官方原包（支持单 APK 与 Split APKs）
        │
        ▼
[3. prepare_release.py] 规范命名、保留原签名不重签、计算文件 SHA-256 与签名证书指纹
        │
        ▼
[4. update_manifest.py + Wrangler R2] 上传安装包与 latest.json 至 R2（保留最近 3 个版本，自动清理旧对象）
        │
        ▼
[5. Git Push + Wrangler Pages] 提交更新后的 web/latest.json 并部署静态前端站点
```

### 目录结构

```text
.
├── .github/workflows/sync-notion.yml  # 每周定时与手动强制同步工作流
├── scripts/
│   ├── check_version.py               # 检测 Google Play 最新版本号
│   ├── prepare_release.py             # 兼容单 APK / Split APKs，计算 SHA-256 与签名指纹
│   └── update_manifest.py             # 更新 web/latest.json 并计算待清理的旧版本 R2 对象
└── web/
    ├── index.html                     # 纯静态、移动端优先下载页（零构建步骤）
    ├── styles.css                     # 极简文档工具风样式（无外部 CDN 依赖）
    ├── app.js                         # 读取同源 ./latest.json，支持待同步/已同步双状态
    └── latest.json                    # 版本清单（由 Actions 自动更新）
```

---

## GitHub Secrets 配置说明

在仓库的 **Settings → Secrets and variables → Actions → New repository secret** 中配置以下 4 个 Secret：

| Secret 名称 | 必填 | 用途 | 获取方式 |
| --- | :---: | --- | --- |
| `GOOGLE_EMAIL` | 是 | 用于向 Google Play 认证的 Google 账号邮箱 | 建议使用专用的备用 Google 账号邮箱 |
| `GOOGLE_AAS_TOKEN` | 是 | `apkeep` 访问 Google Play 的长期 AAS Token | 见下方“获取 `GOOGLE_AAS_TOKEN`”步骤 |
| `CLOUDFLARE_API_TOKEN` | 是 | Wrangler 上传 R2 对象与部署 Cloudflare Pages 的 API Token | 见下方“获取 `CLOUDFLARE_API_TOKEN`”步骤 |
| `CLOUDFLARE_ACCOUNT_ID` | 是 | 你的 Cloudflare 个人账号 Account ID | Cloudflare Dashboard 右侧边栏或 URL 中的 32 位十六进制字符串 |

### 1. 获取 `GOOGLE_AAS_TOKEN`

参考 [EFF `apkeep` 官方 Google Play 使用文档](https://github.com/EFForg/apkeep/blob/master/USAGE-google-play.md)：

1. 从 [EFForg/apkeep Releases](https://github.com/EFForg/apkeep/releases/latest) 下载对应你本机系统的 `apkeep` 可执行文件。
2. 在浏览器打开 Google 嵌入式登录页：`https://accounts.google.com/EmbeddedSetup`，并提前打开开发者工具（F12）→ **Network（网络）** 面板。
3. 登录你的 Google 账号（建议使用备用账号），若弹出服务条款请点击 **I agree**。
4. 在 Network 面板找到最后一个发往 `accounts.google.com` 的请求，切换到 **Cookies** 标签，找到名为 `oauth_token` 的 Cookie，复制其值（通常以 `oauth2_4/` 开头，一次性有效）。
5. 在本地终端运行以下命令换取长期可用的 AAS Token：
   ```bash
   ./apkeep -e 'your-account@gmail.com' --oauth-token 'oauth2_4/...'
   ```
6. 终端会输出以 `aas_et/` 开头的字符串，将其完整填入 GitHub Secret `GOOGLE_AAS_TOKEN`，并将对应邮箱填入 `GOOGLE_EMAIL`。

### 2. 获取 `CLOUDFLARE_API_TOKEN` 与 `CLOUDFLARE_ACCOUNT_ID`

1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/)，在任意域名概览页或 Workers & Pages 概览页右侧复制 **Account ID**，填入 `CLOUDFLARE_ACCOUNT_ID`。
2. 进入 **My Profile → API Tokens → Create Token → Create Custom Token**，配置以下最小权限：
   - **Account → Workers R2 Storage → Edit**（用于上传与清理 R2 对象）
   - **Account → Cloudflare Pages → Edit**（用于部署静态前端站点）
3. 生成后复制 Token，填入 `CLOUDFLARE_API_TOKEN`。

---

## 手动触发首次同步

完成上述 4 个 Secret 配置后：

1. 打开仓库的 **Actions → Sync Notion Android APK**。
2. 点击 **Run workflow**，勾选 **跳过版本比对，强制重新同步最新安装包 (`force`)** 后运行。
3. 运行完成后，R2 对象、仓库内 `web/latest.json` 以及 Cloudflare Pages 前端站点会自动同步刷新。

---

## 本地测试脚本

```bash
# 1. 检测 Google Play 上 notion.id 的最新版本号
python3 scripts/check_version.py --package-id notion.id --manifest web/latest.json --json

# 2. 本地预览前端页面
python3 -m http.server 8788 -d web
```

---

## 安全与免责声明

- 本项目为非官方镜像，仅用于改善国内网络环境下的下载体验。
- 所有安装包均通过公开可审计的 GitHub Actions 日志直接从 Google Play 拉取，未做任何反编译、篡改或重签名。
- Notion 名称、图标及相关知识产权归 Notion Labs, Inc. 所有。
