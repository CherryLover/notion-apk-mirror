# Notion Android APK 国内下载镜像站（notion-apk-mirror）

开源、极简、低维护成本的 **Notion Android（`notion.id`）国内下载镜像站**。

- **主访问地址**：https://notionapk.flyooo.uk
- **Pages 备用地址**：https://notion-apk-mirror.pages.dev

通过 GitHub Actions 每周自动检测 Google Play 最新版本，使用 EFF 官方开源工具 [`apkeep`](https://github.com/EFForg/apkeep)（开启 `split_apk=true,locale=zh_CN,timezone=Asia/Shanghai`）拉取完整官方原包，保留官方原签名 `.apks` 分包的同时，使用开源工具 [`REAndroid/APKEditor`](https://github.com/REAndroid/APKEditor) 自动合并为单文件 `.apk`、执行 `zipalign` 对齐并使用固定 PKCS12 密钥签名，双文件上传至 Cloudflare R2，并通过 Cloudflare Pages 提供移动端优先的纯静态下载页面。

---

## 架构与同步流程

```text
每周一 UTC 02:00（北京时间 10:00）或手动 workflow_dispatch
        │
        ▼
[1. check_version.py] 请求 Google Play 解析 notion.id 最新版本号
        │  与 web/latest.json 对比；无更新且未勾选 force 则直接退出
        ▼
[2. EFF apkeep] 拉取官方完整 Split APKs（含 arm64-v8a / xxhdpi / zh）
        │
        ▼
[3. prepare_release.py] 校验 base.apk 与 ABI 分包，保留官方原签名 Notion-<ver>.apks
        │
        ▼
[4. APKEditor + zipalign + apksigner] 合并为单文件 Notion-<ver>.apk 并用固定 PKCS12 密钥签名
        │
        ▼
[5. verify_merged_apk.py] 强校验单 APK 含 lib/arm64-v8a/*.so、不再要求 splits、签名合法
        │
        ▼
[6. update_manifest.py + Wrangler R2] 双文件 (.apk + .apks) 与 latest.json 上传至 R2（保留最近 3 个版本）
        │
        ▼
[7. Git Push + Wrangler Pages] 提交更新后的 web/latest.json 并部署静态前端站点
```

### 目录结构

```text
.
├── .github/workflows/sync-notion.yml  # 每周定时与手动强制同步工作流
├── scripts/
│   ├── check_version.py               # 检测 Google Play 最新版本号
│   ├── prepare_release.py             # 校验并打包官方原签名 .apks，提取官方签名指纹与分包明细
│   ├── verify_merged_apk.py           # 校验合并单 .apk（arm64-v8a .so、无 split 依赖、签名有效）
│   └── update_manifest.py             # 更新 web/latest.json（含主 .apk 与 originalBundle）并清理旧对象
└── web/
    ├── index.html                     # 纯静态、移动端优先下载页（单 APK 优先 + 备选原签名 APKS）
    ├── favicon.svg                    # 站点图标
    ├── styles.css                     # 极简文档工具风样式（无外部 CDN 依赖）
    ├── app.js                         # 读取同源 ./latest.json，含微信/应用内浏览器引导横幅
    └── latest.json                    # 版本清单（由 Actions 自动更新）
```

---

## GitHub Secrets 配置说明

在仓库的 **Settings → Secrets and variables → Actions → New repository secret** 中配置以下 8 个 Secret：

| Secret 名称 | 必填 | 用途 | 获取方式 |
| --- | :---: | --- | --- |
| `GOOGLE_EMAIL` | 是 | 用于向 Google Play 认证的 Google 账号邮箱 | 建议使用专用的备用 Google 账号邮箱 |
| `GOOGLE_AAS_TOKEN` | 是 | `apkeep` 访问 Google Play 的长期 AAS Token | 见下方“获取 `GOOGLE_AAS_TOKEN`”步骤 |
| `CLOUDFLARE_API_TOKEN` | 是 | Wrangler 上传 R2 对象与部署 Cloudflare Pages 的 API Token | 见下方“获取 `CLOUDFLARE_API_TOKEN`”步骤 |
| `CLOUDFLARE_ACCOUNT_ID` | 是 | 你的 Cloudflare 个人账号 Account ID | Cloudflare Dashboard 右侧边栏 32 位十六进制字符串 |
| `SIGNING_KEYSTORE_BASE64` | 是 | 合并单 `.apk` 使用的固定 PKCS12 (`.p12`) keystore 的 Base64 内容 | `base64 -i signing.p12 \| tr -d '\n'` |
| `SIGNING_KEY_ALIAS` | 是 | PKCS12 keystore 中的密钥别名（如 `notion-mirror`） | 生成 keystore 时指定的 `-alias` |
| `SIGNING_STORE_PASSWORD` | 是 | PKCS12 keystore 仓库密码 | 生成 keystore 时设置的 `-storepass` |
| `SIGNING_KEY_PASSWORD` | 是 | PKCS12 私钥密码 | 生成 keystore 时设置的 `-keypass` |

### 1. 获取 `GOOGLE_AAS_TOKEN`

参考 [EFF `apkeep` 官方 Google Play 使用文档](https://github.com/EFForg/apkeep/blob/master/USAGE-google-play.md)：

1. 从 [EFForg/apkeep Releases](https://github.com/EFForg/apkeep/releases/latest) 下载对应本机系统的 `apkeep`。
2. 在浏览器打开 `https://accounts.google.com/EmbeddedSetup`，打开开发者工具（F12）→ **Network** 面板并登录。
3. 在最后一个发往 `accounts.google.com` 的请求 Cookies 中复制 `oauth_token`（以 `oauth2_4/` 开头）。
4. 本地执行换取长期 AAS Token：
   ```bash
   ./apkeep -e 'your-account@gmail.com' --oauth-token 'oauth2_4/...'
   ```
5. 将输出的 `aas_et/...` 填入 `GOOGLE_AAS_TOKEN`，对应邮箱填入 `GOOGLE_EMAIL`。

### 2. 获取 `CLOUDFLARE_API_TOKEN` 与 `CLOUDFLARE_ACCOUNT_ID`

1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/)，复制右侧 **Account ID** 填入 `CLOUDFLARE_ACCOUNT_ID`。
2. 进入 **My Profile → API Tokens → Create Custom Token**，授予最小权限：
   - **Account → Workers R2 Storage → Edit**
   - **Account → Cloudflare Pages → Edit**
3. 将生成的 Token 填入 `CLOUDFLARE_API_TOKEN`。

### 3. 生成固定发布签名密钥（`SIGNING_*`）

使用固定私钥签名可保证用户后续每周覆盖升级时无需卸载重装：

```bash
keytool -genkeypair -v \
  -keystore signing.p12 \
  -storetype PKCS12 \
  -alias notion-mirror \
  -keyalg RSA -keysize 4096 -validity 10000
```

编码后填入 `SIGNING_KEYSTORE_BASE64`（切勿提交 `.p12` 文件到仓库）：

```bash
base64 -i signing.p12 | tr -d '\n'
```

---

## 本地测试脚本

```bash
# 1. 检测 Google Play 上 notion.id 的最新版本号
python3 scripts/check_version.py --package-id notion.id --manifest web/latest.json --json

# 2. 本地预览前端页面（可在 URL 后加 ?preview_inapp=1 预览微信/应用内浏览器横幅）
python3 -m http.server 8788 -d web
```

---

## 安全与免责声明

- 本项目为非官方镜像，仅用于改善国内网络环境下的下载体验。
- 所有安装包均通过公开可审计的 GitHub Actions 日志直接从 Google Play 拉取；单文件 `.apk` 由官方分包自动合并并使用固定密钥重签（邮箱/密码/验证码登录正常），同时完整保留未修改的官方原签名 `.apks` 分包供按需选用。
- Notion 名称、图标及相关知识产权归 Notion Labs, Inc. 所有。
