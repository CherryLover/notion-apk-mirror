#!/usr/bin/env python3
"""Generate and refresh SEO & LLM/GEO assets from local app manifests.

Reads web/latest.json (Notion) and web/chrome-latest.json (Google Chrome), then updates:
  - web/llms.txt
  - web/llms-full.txt
  - web/sitemap.xml
  - web/index.html (JSON-LD + static hero/hash snapshot)
  - web/chrome/index.html (JSON-LD + static hero/hash snapshot)
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
import html
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

SITE_ORIGIN = "https://notionapk.flyooo.uk"
REPO_URL = "https://github.com/CherryLover/notion-apk-mirror"
SHANGHAI_TZ = timezone(timedelta(hours=8))

APP_META = {
    "notion": {
        "id": "notion",
        "name": "Notion",
        "full_name": "Notion Android 官方原版 APK",
        "alternate_name": "Notion - Notes, Tasks, AI",
        "package_id": "notion.id",
        "category": "ProductivityApplication",
        "page_url": f"{SITE_ORIGIN}/",
        "manifest_file": "latest.json",
        "html_relpath": "index.html",
        "play_url": "https://play.google.com/store/apps/details?id=notion.id",
        "description": (
            "Notion Android（notion.id）Google Play 官方原版安装包国内直连镜像，"
            "自动合并单文件 APK 无需 Google Play 直接安装，同步提供官方原签名 .apks 分包与 SHA-256 透明校验。"
        ),
        "faqs": [
            (
                "没有 Google Play 商店，国内安卓手机可以直接安装 Notion 吗？",
                "可以。本站每周自动从 Google Play 官方渠道拉取 Notion（包名 notion.id）官方原包，"
                "合并为包含中文资源与 arm64-v8a 架构的单文件 APK，国内手机通过系统浏览器下载后直接点击即可安装，"
                "无需 Google Play 商店或额外安装器。",
            ),
            (
                "推荐的单文件 APK 和备选的官方原签名 .apks 有什么区别？",
                "单文件 APK 由 Google Play 官方分包在公开 GitHub Actions 环境中自动合并，并使用本站固定私钥签名，"
                "开箱即装且支持后续直接覆盖升级，邮箱、密码和验证码登录完全正常。"
                "官方原签名 .apks 未经任何重签修改，适合需要使用「Continue with Google」一键登录或严格要求 "
                "Google Play 原始签名的用户（需配合 SAI 安装器安装）。",
            ),
            (
                "如何验证下载的 Notion APK 安全、未被篡改？",
                "所有安装包均在公开可查的 GitHub Actions 工作流中自动构建，页面安全校验区提供了每次同步的构建日志链接、"
                "安装包 SHA-256 校验值，以及本站固定签名证书与 Google Play 官方原包签名证书的 SHA-256 指纹，"
                "可在本地用 sha256sum 或 apksigner 逐项核对。",
            ),
            (
                "后续 Notion 发布新版本时，需要卸载旧版重新安装吗？",
                "不需要。只要之前安装的是本站提供的单文件 APK，由于本站始终使用同一把固定私钥签名，"
                "后续每周同步出新版后直接下载覆盖安装即可，本地登录态与缓存数据不会丢失。",
            ),
        ],
    },
    "chrome": {
        "id": "chrome",
        "name": "Google Chrome",
        "full_name": "Google Chrome Android 官方原版 APK",
        "alternate_name": "Chrome 浏览器 Android 官方版",
        "package_id": "com.android.chrome",
        "category": "BrowserApplication",
        "page_url": f"{SITE_ORIGIN}/chrome/",
        "manifest_file": "chrome-latest.json",
        "html_relpath": "chrome/index.html",
        "play_url": "https://play.google.com/store/apps/details?id=com.android.chrome",
        "description": (
            "Google Chrome Android（com.android.chrome）Google Play 官方原版安装包国内直连镜像，"
            "arm64-v8a 单文件 APK 国内无 Google Play 直接安装，支持 TrichromeLibrary 共享库并同步提供官方原签名 .apks 分包与 SHA-256 校验。"
        ),
        "faqs": [
            (
                "国内安卓手机没有 Google Play，如何直接下载安装 Google Chrome 官方原版？",
                "使用手机系统浏览器打开本站 Google Chrome 页面，点击主下载按钮即可高速直连下载 arm64-v8a 单文件 APK，"
                "无需 Google Play 商店或第三方应用市场。请避免在微信或 QQ 内置浏览器中直接下载，以免系统拦截 .apk 文件。",
            ),
            (
                "安装 Google Chrome 时提示“缺少共享库”或 TrichromeLibrary 怎么办？",
                "Google Play 分发的现代版 Chrome 有时依赖 com.google.android.trichromelibrary 共享库。"
                "若当前版本需要该依赖，页面会自动展示第 1 步官方原签名 TrichromeLibrary 基础依赖下载按钮，"
                "先安装依赖再安装 Chrome 即可；如果当前版本为独立完整包（无需共享库），直接安装单文件 APK 即可。",
            ),
            (
                "本站的 Google Chrome 单文件 APK 和官方原签名 .apks 如何选择？",
                "大多数国内安卓用户直接下载单文件 APK 即可，开箱即装、支持中文界面且后续可直接覆盖升级。"
                "如果希望完整保留 Google LLC 原始数字签名，可展开页面下方的「备选：官方原签名 .apks 分包」，"
                "使用开源安装器 SAI（Split APKs Installer）进行安装。",
            ),
            (
                "如何确认 Google Chrome 安装包来自 Google Play 官方且未被篡改？",
                "每次同步均在公开的 GitHub Actions 环境中通过 EFF apkeep 直接从 Google Play 拉取 com.android.chrome 官方原包，"
                "并公开输出文件 SHA-256、固定发布签名指纹、Google 官方原始签名指纹及完整构建日志，全程透明可审计。",
            ),
        ],
    },
}


def format_bytes(size_bytes: int | float | None) -> str:
    if not isinstance(size_bytes, (int, float)) or size_bytes <= 0:
        return "—"
    units = ["B", "KB", "MB", "GB"]
    val = float(size_bytes)
    idx = 0
    while val >= 1024 and idx < len(units) - 1:
        val /= 1024.0
        idx += 1
    return f"{val:.0f} {units[idx]}" if idx == 0 else f"{val:.1f} {units[idx]}"


def format_shanghai_time(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(SHANGHAI_TZ).strftime("%Y/%m/%d %H:%M")
    except ValueError:
        return iso_str


def format_iso_date(iso_str: str | None) -> str:
    if not iso_str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return iso_str


def load_manifest(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def build_jsonld(app_key: str, manifest: dict) -> dict:
    meta = APP_META[app_key]
    latest = manifest.get("latest") or {}
    version = latest.get("version") or manifest.get("detectedVersion") or ""
    updated_iso = format_iso_date(latest.get("syncedAt") or manifest.get("updatedAt"))
    size_str = format_bytes(latest.get("sizeBytes"))
    min_android = (latest.get("minAndroid") or "").strip()
    os_str = f"Android {min_android}+" if min_android else "Android"

    software_app: dict = {
        "@type": "SoftwareApplication",
        "@id": f"{meta['page_url']}#software",
        "name": meta["full_name"],
        "alternateName": meta["alternate_name"],
        "operatingSystem": os_str,
        "applicationCategory": meta["category"],
        "url": meta["page_url"],
        "inLanguage": "zh-CN",
        "description": meta["description"],
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "CNY",
            "availability": "https://schema.org/InStock",
        },
        "dateModified": updated_iso,
    }
    if version:
        software_app["softwareVersion"] = version
    if size_str != "—":
        software_app["fileSize"] = size_str
    if latest.get("downloadUrl"):
        software_app["downloadUrl"] = latest["downloadUrl"]
    if latest.get("syncedAt"):
        software_app["datePublished"] = format_iso_date(latest["syncedAt"])

    faq_entities = [
        {
            "@type": "Question",
            "name": q,
            "acceptedAnswer": {
                "@type": "Answer",
                "text": a,
            },
        }
        for q, a in meta["faqs"]
    ]

    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{SITE_ORIGIN}/#website",
                "name": "Notion / Google Chrome Android 官方原版镜像",
                "url": f"{SITE_ORIGIN}/",
                "inLanguage": "zh-CN",
                "description": (
                    "面向中国大陆 Android 用户的 Notion 与 Google Chrome Google Play 官方原版 APK 国内直连镜像站，"
                    "每周自动同步并提供 SHA-256 透明校验。"
                ),
            },
            software_app,
            {
                "@type": "FAQPage",
                "@id": f"{meta['page_url']}#faq",
                "mainEntity": faq_entities,
            },
        ],
    }


def replace_element_text(html_text: str, element_id: str, new_text: str) -> str:
    pattern = re.compile(
        rf'(<[a-zA-Z0-9]+\b[^>]*\bid="{re.escape(element_id)}"[^>]*>)(.*?)(</[a-zA-Z0-9]+>)',
        re.DOTALL,
    )
    escaped = html.escape(new_text, quote=False)
    updated, count = pattern.subn(lambda m: f"{m.group(1)}{escaped}{m.group(3)}", html_text, count=1)
    if count == 0:
        raise RuntimeError(f"Could not find element id='{element_id}' to update")
    return updated


def update_html_file(html_path: Path, app_key: str, manifest: dict) -> None:
    content = html_path.read_text(encoding="utf-8")
    jsonld_obj = build_jsonld(app_key, manifest)
    jsonld_str = json.dumps(jsonld_obj, ensure_ascii=False, indent=2)
    indented_jsonld = "\n".join(f"  {line}" for line in jsonld_str.splitlines())
    replacement = (
        "<!-- SEO-JSONLD:START -->\n"
        '  <script type="application/ld+json">\n'
        f"{indented_jsonld}\n"
        "  </script>\n"
        "  <!-- SEO-JSONLD:END -->"
    )
    marker_re = re.compile(r"<!-- SEO-JSONLD:START -->.*?<!-- SEO-JSONLD:END -->", re.DOTALL)
    if not marker_re.search(content):
        raise RuntimeError(f"Missing SEO-JSONLD markers in {html_path}")
    content = marker_re.sub(lambda _: replacement, content, count=1)

    latest = manifest.get("latest") or {}
    if manifest.get("status") == "ready" and latest.get("downloadUrl"):
        version = latest.get("version", "")
        size_str = format_bytes(latest.get("sizeBytes"))
        date_str = format_shanghai_time(latest.get("syncedAt") or manifest.get("updatedAt"))
        filename = latest.get("filename", "—")
        abis = "/".join(latest.get("abis") or ["arm64-v8a"])
        min_android = (latest.get("minAndroid") or "").strip()

        content = replace_element_text(content, "release-version", f"v{version}")
        content = replace_element_text(content, "release-arch", f"{abis} · 含中文")
        content = replace_element_text(content, "release-date", date_str)
        content = replace_element_text(content, "release-size", size_str)
        content = replace_element_text(content, "release-filename", filename)
        content = replace_element_text(content, "download-btn-label", f"下载单文件 APK（{size_str}）")

        # Update minAndroid badge visibility & text
        min_re = re.compile(
            r'<span class="badge badge-subtle(?:\s+hidden)?" id="release-min-android">.*?</span>',
            re.DOTALL,
        )
        if min_android:
            min_repl = f'<span class="badge badge-subtle" id="release-min-android">Android {html.escape(min_android)}+</span>'
        else:
            min_repl = '<span class="badge badge-subtle hidden" id="release-min-android">Android 8.0+</span>'
        content = min_re.sub(lambda _: min_repl, content, count=1)

        # Update download button href and download attribute
        dl_re = re.compile(
            r'<a class="btn btn-primary" id="download-btn" href="[^"]*" download(?:="[^"]*")?>'
        )
        dl_repl = (
            f'<a class="btn btn-primary" id="download-btn" '
            f'href="{html.escape(latest["downloadUrl"], quote=True)}" '
            f'download="{html.escape(filename, quote=True)}">'
        )
        content = dl_re.sub(lambda _: dl_repl, content, count=1)

        if latest.get("sha256"):
            content = replace_element_text(content, "file-sha256", latest["sha256"])
        if latest.get("signerSha256"):
            content = replace_element_text(content, "signer-sha256", latest["signerSha256"])
        orig_signer = latest.get("originalSignerSha256") or (latest.get("originalBundle") or {}).get("signerSha256")
        if orig_signer:
            content = replace_element_text(content, "original-signer-sha256", orig_signer)

    html_path.write_text(content, encoding="utf-8")


def build_sitemap(manifests: dict[str, dict]) -> str:
    notion_lastmod = format_iso_date(
        (manifests["notion"].get("latest") or {}).get("syncedAt") or manifests["notion"].get("updatedAt")
    )
    chrome_lastmod = format_iso_date(
        (manifests["chrome"].get("latest") or {}).get("syncedAt") or manifests["chrome"].get("updatedAt")
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{SITE_ORIGIN}/</loc>\n"
        f"    <lastmod>{notion_lastmod}</lastmod>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "  <url>\n"
        f"    <loc>{SITE_ORIGIN}/chrome/</loc>\n"
        f"    <lastmod>{chrome_lastmod}</lastmod>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>0.9</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )


def format_app_summary_lines(app_key: str, manifest: dict) -> list[str]:
    meta = APP_META[app_key]
    latest = manifest.get("latest") or {}
    bundle = latest.get("originalBundle") or {}
    sl = latest.get("sharedLibrary") or {}
    version = latest.get("version") or manifest.get("detectedVersion") or "待同步"
    version_code = latest.get("versionCode")
    abis = ", ".join(latest.get("abis") or ["arm64-v8a"])
    min_android = (latest.get("minAndroid") or "").strip()

    lines = [
        f"### {meta['name']} (`{meta['package_id']}`)",
        f"- 网页下载页：{meta['page_url']}",
        f"- 当前最新版本：`v{version}`" + (f"（`versionCode`: `{version_code}`）" if version_code else ""),
        f"- 架构与系统：`{abis}`" + (f"，最低要求 Android {min_android}+" if min_android else "，含中文语言资源"),
        f"- 最后更新时间（UTC）：`{format_iso_date(latest.get('syncedAt') or manifest.get('updatedAt'))}`（北京时间 `{format_shanghai_time(latest.get('syncedAt') or manifest.get('updatedAt'))}`）",
        f"- 单文件 APK 大小：{format_bytes(latest.get('sizeBytes'))}（`{latest.get('filename', '—')}`）",
        f"- 单文件 APK 直连下载（Cloudflare R2）：{latest.get('downloadUrl', '—')}",
        f"- 单文件 APK SHA-256：`{latest.get('sha256', '—')}`",
    ]
    if bundle.get("downloadUrl"):
        lines.append(
            f"- 官方原签名 `.apks` 分包（{format_bytes(bundle.get('sizeBytes'))}）：{bundle['downloadUrl']}"
        )
        lines.append(f"- `.apks` SHA-256：`{bundle.get('sha256', '—')}`")
    if sl.get("downloadUrl"):
        lines.append(
            f"- 配套基础依赖 TrichromeLibrary（官方原签名，{format_bytes(sl.get('sizeBytes'))}）：{sl['downloadUrl']}"
        )
        lines.append(f"- TrichromeLibrary SHA-256：`{sl.get('sha256', '—')}`")
    if latest.get("signerSha256"):
        lines.append(f"- 本站固定发布签名证书 SHA-256：`{latest['signerSha256']}`")
    if latest.get("originalSignerSha256"):
        lines.append(f"- Google Play 官方原签名证书 SHA-256：`{latest['originalSignerSha256']}`")
    if latest.get("buildRunUrl"):
        lines.append(f"- 本次公开 GitHub Actions 构建日志：{latest['buildRunUrl']}")
    return lines


def build_llms_txt(manifests: dict[str, dict]) -> str:
    lines = [
        "# Notion & Google Chrome Android 官方原版 APK 国内直连镜像",
        "",
        "> 面向中国大陆 Android 用户的 Notion（`notion.id`）与 Google Chrome（`com.android.chrome`）Google Play 官方原版安装包国内直连镜像站。由公开 GitHub Actions 每周自动通过 EFF `apkeep` 从 Google Play 拉取官方原包，使用开源工具 `APKEditor` 合并单文件 APK 并提供未修改的官方原签名 `.apks` 分包，托管于 Cloudflare R2 免费高速直连分发。",
        "",
        "## 核心下载页",
        "",
        f"- [Notion Android 官方原版镜像下载]({SITE_ORIGIN}/): 无需 Google Play，直接下载 Notion（`notion.id`）单文件 APK 与官方原签名 `.apks`。",
        f"- [Google Chrome Android 官方原版镜像下载]({SITE_ORIGIN}/chrome/): 无需 Google Play，直接下载 Google Chrome（`com.android.chrome`）单文件 APK、按需配套 TrichromeLibrary 及官方原签名 `.apks`。",
        "",
        "## 当前最新版本事实",
        "",
        *format_app_summary_lines("notion", manifests["notion"]),
        "",
        *format_app_summary_lines("chrome", manifests["chrome"]),
        "",
        "## 机器可读入口与源码",
        "",
        f"- [完整知识文档 (llms-full.txt)]({SITE_ORIGIN}/llms-full.txt): 包含历史版本、安装步骤、SHA-256 与 apksigner 校验命令、FAQ 与自动更新机制。",
        f"- [Notion 版本清单 JSON (latest.json)]({SITE_ORIGIN}/latest.json): 实时结构化元数据与最近 3 个历史版本。",
        f"- [Google Chrome 版本清单 JSON (chrome-latest.json)]({SITE_ORIGIN}/chrome-latest.json): 实时结构化元数据与最近 3 个历史版本。",
        f"- [GitHub 开源仓库]({REPO_URL}): 完整同步脚本、GitHub Actions 工作流与公开构建日志。",
        f"- [Sitemap]({SITE_ORIGIN}/sitemap.xml): 站点索引地图。",
        "",
        "## 可信与维护说明",
        "",
        "- 所有安装包 100% 源自 Google Play 官方渠道，单文件 APK 由公开 GitHub Actions 自动合并并用固定私钥签名（支持后续覆盖升级），同时保留完全未修改的官方原签名 `.apks`。",
        "- 开源维护：GitHub `CherryLover/notion-apk-mirror` · 微信公众号「程序杂念」。",
        "",
    ]
    return "\n".join(lines)


def format_history_section(app_key: str, manifest: dict) -> list[str]:
    meta = APP_META[app_key]
    history = manifest.get("history") or []
    lines = [f"### {meta['name']} 历史版本归档（最近 {len(history)} 个）"]
    if not history:
        lines.append("- 暂无历史归档。")
        return lines
    for item in history:
        ver = item.get("version", "—")
        vc = f"（versionCode `{item['versionCode']}`）" if item.get("versionCode") else ""
        size = format_bytes(item.get("sizeBytes"))
        synced = format_iso_date(item.get("syncedAt"))
        lines.append(f"- **v{ver}**{vc} · {size} · 同步于 `{synced}`")
        if item.get("downloadUrl"):
            lines.append(f"  - APK：{item['downloadUrl']}（SHA-256: `{item.get('sha256', '—')}`）")
        bundle = item.get("originalBundle") or {}
        if bundle.get("downloadUrl"):
            lines.append(
                f"  - 原签名 APKS：{bundle['downloadUrl']}（SHA-256: `{bundle.get('sha256', '—')}`）"
            )
    return lines


def format_splits_section(app_key: str, manifest: dict) -> list[str]:
    meta = APP_META[app_key]
    splits = (manifest.get("latest") or {}).get("splits") or []
    if not splits:
        return []
    lines = [f"### {meta['name']} 当前原包 Split APKs 结构（{len(splits)} 个分包）"]
    for sp in splits:
        if isinstance(sp, dict):
            name = sp.get("name", "unknown.apk")
            size = format_bytes(sp.get("sizeBytes"))
            abis = f" · ABI: {', '.join(sp['abis'])}" if sp.get("abis") else ""
            lines.append(f"- `{name}`（{size}{abis}）")
        else:
            lines.append(f"- `{sp}`")
    return lines


def build_llms_full_txt(manifests: dict[str, dict]) -> str:
    lines = [
        "# Notion & Google Chrome Android 官方原版 APK 国内直连镜像（完整文档）",
        "",
        f"> 站点主页：{SITE_ORIGIN}/  ",
        f"> Chrome 独立页：{SITE_ORIGIN}/chrome/  ",
        f"> 开源仓库：{REPO_URL}  ",
        "> 维护者公众号：程序杂念",
        "",
        "## 1. 站点简介与核心价值",
        "",
        "本站面向中国大陆无法直接访问 Google Play 商店的 Android 用户，提供 **Notion（`notion.id`）** 与 **Google Chrome（`com.android.chrome`）** 两款常用应用的官方原版安装包国内高速直连下载服务。",
        "",
        "- **官方来源**：通过开源工具 EFF `apkeep` 在公开的 GitHub Actions 环境中直接从 Google Play 官方拉取原版分包。",
        "- **开箱直装**：使用开源工具 `APKEditor` 自动将官方 Split APKs 合并为单文件 APK，并用本站固定私钥签名，国内手机无需安装器即可直接点击安装，且后续新版可直接覆盖升级。",
        "- **官方原签名保留**：每个版本同步提供完全未修改的官方原签名 `.apks` 分包，满足追求 Google Play 原始签名或 Notion「Continue with Google」一键登录的用户需求。",
        "- **公开可审计**：每次同步的 GitHub Actions 构建日志、安装包 SHA-256、固定发布证书指纹与 Google Play 官方原包证书指纹均公开可验证。",
        "",
        "## 2. 当前最新版本与完整元数据",
        "",
        *format_app_summary_lines("notion", manifests["notion"]),
        "",
        *format_splits_section("notion", manifests["notion"]),
        "",
        *format_app_summary_lines("chrome", manifests["chrome"]),
        "",
        *format_splits_section("chrome", manifests["chrome"]),
        "",
        "## 3. 历史版本清单",
        "",
        *format_history_section("notion", manifests["notion"]),
        "",
        *format_history_section("chrome", manifests["chrome"]),
        "",
        "## 4. 下载与安装指南",
        "",
        "### 4.1 推荐方式：单文件 APK 直接安装",
        "1. 使用手机**系统浏览器**访问对应页面（请勿在微信、QQ 内置浏览器直接下载，避免 `.apk` 被拦截）。",
        "2. 点击页面主下载按钮保存 `.apk` 文件至本地。",
        "3. 点击文件安装，如系统提示安全限制，为浏览器开启「允许安装未知来源应用」。",
        "4. 后续新版直接下载覆盖安装即可，无需卸载旧版。",
        "",
        "### 4.2 备选方式：官方原签名 `.apks` 分包安装（SAI）",
        "1. 展开页面中的「备选：官方原签名 .apks 分包」下载 `.apks` 文件。",
        "2. 安装开源分包安装器 **SAI (Split APKs Installer)** 或 MT 管理器。",
        "3. 在 SAI 中选择该 `.apks` 文件即可保留 Google Play 官方原始签名完成安装。",
        "",
        "### 4.3 Google Chrome 与 TrichromeLibrary 共享库说明",
        "现代版 Google Chrome Android 在部分版本中依赖 Google 官方共享库 `com.google.android.trichromelibrary`。本站同步工作流会自动解析 Chrome 的 `AndroidManifest.xml`：",
        "- 若当前版本声明了 TrichromeLibrary 依赖，工作流会自动从 Google Play 拉取匹配 `versionCode` 的官方原签名 TrichromeLibrary APK（不重签），页面也会自动展示「第 1 步安装基础依赖 -> 第 2 步安装 Chrome」指引。",
        "- 若当前版本为自包含完整包（无 TrichromeLibrary 依赖），直接安装 Chrome 单文件 APK 即可。",
        "",
        "## 5. 安全校验方法（SHA-256 与证书指纹）",
        "",
        "### 5.1 校验安装包文件完整性（SHA-256）",
        "```bash",
        "sha256sum Notion-*.apk",
        "sha256sum Chrome-*.apk",
        "```",
        "将输出结果与网页安全校验区或 `latest.json` / `chrome-latest.json` 中的 `sha256` 字段逐字比对。",
        "",
        "### 5.2 校验 APK 数字签名证书指纹（apksigner）",
        "```bash",
        "apksigner verify --print-certs Notion-*.apk",
        "apksigner verify --print-certs Chrome-*.apk",
        "```",
        "确认输出中的 `Signer #1 certificate SHA-256 digest` 与本站公布的固定发布签名证书 SHA-256 一致；若验证原签名 `.apks` 解压后的 `base.apk`，则应与 Google Play 官方原签名证书 SHA-256 一致。",
        "",
        "## 6. 常见问题（FAQ）",
        "",
        "### Notion Android 常见问题",
        "",
    ]

    for q, a in APP_META["notion"]["faqs"]:
        lines.append(f"**Q：{q}**")
        lines.append(f"A：{a}")
        lines.append("")

    lines.append("### Google Chrome Android 常见问题")
    lines.append("")
    for q, a in APP_META["chrome"]["faqs"]:
        lines.append(f"**Q：{q}**")
        lines.append(f"A：{a}")
        lines.append("")

    lines.extend(
        [
            "## 7. 自动更新策略与维护信息",
            "",
            "- **自动同步频率**：每周一自动运行 GitHub Actions 定时任务（Notion：UTC 02:00 / 北京时间 10:00；Google Chrome：UTC 02:30 / 北京时间 10:30），也支持手动触发同步。",
            "- **历史保留策略**：每个应用在 Cloudflare R2 中保留最近 3 个版本，旧版本自动清理。",
            "- **自动保鲜机制**：每次同步出新版本后，CI 自动运行 `scripts/generate_seo_llm.py` 刷新 `llms.txt`、`llms-full.txt`、`sitemap.xml` 及 HTML 中的 JSON-LD 与静态版本信息，并自动部署至 Cloudflare Pages。",
            f"- **开源仓库**：{REPO_URL}",
            "- **维护者微信公众号**：程序杂念",
            "- **免责声明**：本站为非官方镜像，仅提供国内网络环境下的下载便利。软件版权与商标分别归 Notion Labs, Inc. 与 Google LLC 所有。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_outputs(web_dir: Path) -> None:
    # 1. Validate sitemap.xml
    sitemap_path = web_dir / "sitemap.xml"
    ET.fromstring(sitemap_path.read_text(encoding="utf-8"))

    # 2. Validate JSON-LD in both HTML pages
    jsonld_re = re.compile(
        r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>',
        re.DOTALL,
    )
    for rel in ("index.html", "chrome/index.html"):
        html_path = web_dir / rel
        text = html_path.read_text(encoding="utf-8")
        matches = jsonld_re.findall(text)
        if not matches:
            raise RuntimeError(f"No JSON-LD script block found in {html_path}")
        for raw in matches:
            parsed = json.loads(raw)
            graph = parsed.get("@graph")
            if not isinstance(graph, list) or len(graph) < 3:
                raise RuntimeError(f"Unexpected JSON-LD @graph in {html_path}")
            types = {node.get("@type") for node in graph if isinstance(node, dict)}
            for required in ("WebSite", "SoftwareApplication", "FAQPage"):
                if required not in types:
                    raise RuntimeError(f"Missing {required} in JSON-LD of {html_path}")

    # 3. Validate llms.txt & llms-full.txt have no placeholders
    for name in ("llms.txt", "llms-full.txt"):
        txt = (web_dir / name).read_text(encoding="utf-8")
        if not txt.strip():
            raise RuntimeError(f"{name} is empty")
        for forbidden in ("{{", "}}", "TODO", "TBD", "v0.0.0"):
            if forbidden in txt:
                raise RuntimeError(f"Unexpected placeholder '{forbidden}' found in {name}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SEO & LLM files from web manifests.")
    parser.add_argument(
        "--web-dir",
        default="web",
        help="Path to the static web directory (default: web)",
    )
    args = parser.parse_args()

    web_dir = Path(args.web_dir).resolve()
    manifests = {
        "notion": load_manifest(web_dir / "latest.json"),
        "chrome": load_manifest(web_dir / "chrome-latest.json"),
    }

    (web_dir / "llms.txt").write_text(build_llms_txt(manifests), encoding="utf-8")
    (web_dir / "llms-full.txt").write_text(build_llms_full_txt(manifests), encoding="utf-8")
    (web_dir / "sitemap.xml").write_text(build_sitemap(manifests), encoding="utf-8")

    update_html_file(web_dir / "index.html", "notion", manifests["notion"])
    update_html_file(web_dir / "chrome" / "index.html", "chrome", manifests["chrome"])

    validate_outputs(web_dir)
    print(
        "Generated and validated: "
        "web/llms.txt, web/llms-full.txt, web/sitemap.xml, web/index.html, web/chrome/index.html"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
