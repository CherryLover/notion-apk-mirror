(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  const SITE_ORIGIN = "https://notionapk.flyooo.uk";

  const APPS = {
    notion: {
      id: "notion",
      name: "Notion",
      packageId: "notion.id",
      path: "/",
      canonicalUrl: `${SITE_ORIGIN}/`,
      manifestPath: "/latest.json",
      manifestLabel: "latest.json",
      pageTitle: "Notion Android 官方原版 APK 国内直连镜像下载（无 Google Play）",
      metaDescription:
        "Notion Android（notion.id）Google Play 官方原版安装包国内直连镜像，自动合并单文件 APK 无需 Google Play 直接安装，同步提供官方原签名 .apks 分包与 SHA-256 透明校验，每周自动更新。",
      brandTitle: "Notion Android 镜像",
      brandSubtitle: "Google Play 官方原包 · 每周自动同步",
      playUrl: "https://play.google.com/store/apps/details?id=notion.id",
      apkNoteHtml:
        '单文件 APK 由官方原包自动合并并固定重签，<strong>邮箱 / 密码 / 验证码登录正常</strong>；如需 Continue with Google 一键登录或追求官方原签名，请使用下方原签名 <code>.apks</code> 分包。',
      bundleSummarySuffix: "支持 Google 一键登录",
      bundleDescHtml:
        "完整保留 Google Play 原始签名与分包结构，适合追求官方原签名或需要使用 <strong>Continue with Google</strong> 一键登录的用户（需借助 SAI 等分包安装器安装）。",
      defaultBundleFilename: "Notion.apks",
      faqHeading: "Notion 安卓下载常见问题",
      faqs: [
        {
          q: "没有 Google Play 商店，国内安卓手机可以直接安装 Notion 吗？",
          a: "可以。本站每周自动从 Google Play 官方渠道拉取 Notion（包名 <code>notion.id</code>）官方原包，合并为包含中文资源与 <code>arm64-v8a</code> 架构的单文件 APK，国内手机通过系统浏览器下载后直接点击即可安装，无需 Google Play 商店或额外安装器。",
        },
        {
          q: "推荐的单文件 APK 和备选的官方原签名 .apks 有什么区别？",
          a: "单文件 APK 由 Google Play 官方分包在公开 GitHub Actions 环境中自动合并，并使用本站固定私钥签名，开箱即装且支持后续直接覆盖升级，邮箱、密码和验证码登录完全正常。官方原签名 <code>.apks</code> 未经任何重签修改，适合需要使用「Continue with Google」一键登录或严格要求 Google Play 原始签名的用户（需配合 SAI 安装器安装）。",
        },
        {
          q: "如何验证下载的 Notion APK 安全、未被篡改？",
          a: "所有安装包均在公开可查的 GitHub Actions 工作流中自动构建，页面安全校验区提供了每次同步的构建日志链接、安装包 SHA-256 校验值，以及本站固定签名证书与 Google Play 官方原包签名证书的 SHA-256 指纹，可在本地用 <code>sha256sum</code> 或 <code>apksigner</code> 逐项核对。",
        },
        {
          q: "后续 Notion 发布新版本时，需要卸载旧版重新安装吗？",
          a: "不需要。只要之前安装的是本站提供的单文件 APK，由于本站始终使用同一把固定私钥签名，后续每周同步出新版后直接下载覆盖安装即可，本地登录态与缓存数据不会丢失。",
        },
      ],
    },
    chrome: {
      id: "chrome",
      name: "Google Chrome",
      packageId: "com.android.chrome",
      path: "/chrome/",
      canonicalUrl: `${SITE_ORIGIN}/chrome/`,
      manifestPath: "/chrome-latest.json",
      manifestLabel: "chrome-latest.json",
      pageTitle: "Google Chrome Android 官方原版 APK 国内直连镜像下载（无 Google Play）",
      metaDescription:
        "Google Chrome Android（com.android.chrome）Google Play 官方原版安装包国内直连镜像，arm64-v8a 单文件 APK 国内无 Google Play 直接安装，含 TrichromeLibrary 依赖支持与官方原签名 .apks 分包及 SHA-256 透明校验。",
      brandTitle: "Google Chrome 镜像",
      brandSubtitle: "Google Play 官方原包 · 每周自动同步",
      playUrl: "https://play.google.com/store/apps/details?id=com.android.chrome",
      apkNoteHtml:
        '单文件 APK 由 Google Play 官方原包自动合并并固定重签，可直接在国内安卓手机安装使用；如需保留 Google 官方原签名，请展开下方原签名 <code>.apks</code> 分包。',
      bundleSummarySuffix: "完整保留官方原签名",
      bundleDescHtml:
        "完整保留 Google Play 原始签名与分包结构，适合追求 Google 官方原签名的用户（需借助 SAI 等分包安装器安装；若系统缺少共享库，请先安装上方官方原签名 TrichromeLibrary）。",
      defaultBundleFilename: "Chrome.apks",
      faqHeading: "Google Chrome 安卓下载常见问题",
      faqs: [
        {
          q: "国内安卓手机没有 Google Play，如何直接下载安装 Google Chrome 官方原版？",
          a: "使用手机系统浏览器打开本站 Google Chrome 页面，点击主下载按钮即可高速直连下载 <code>arm64-v8a</code> 单文件 APK，无需 Google Play 商店或第三方应用市场。请避免在微信或 QQ 内置浏览器中直接下载，以免系统拦截 <code>.apk</code> 文件。",
        },
        {
          q: "安装 Google Chrome 时提示“缺少共享库”或 TrichromeLibrary 怎么办？",
          a: "Google Play 分发的现代版 Chrome 有时依赖 <code>com.google.android.trichromelibrary</code> 共享库。若当前版本需要该依赖，页面会自动展示第 1 步官方原签名 TrichromeLibrary 基础依赖下载按钮，先安装依赖再安装 Chrome 即可；如果当前版本为独立完整包（无需共享库），直接安装单文件 APK 即可。",
        },
        {
          q: "本站的 Google Chrome 单文件 APK 和官方原签名 .apks 如何选择？",
          a: "大多数国内安卓用户直接下载单文件 APK 即可，开箱即装、支持中文界面且后续可直接覆盖升级。如果希望完整保留 Google LLC 原始数字签名，可展开页面下方的「备选：官方原签名 .apks 分包」，使用开源安装器 SAI（Split APKs Installer）进行安装。",
        },
        {
          q: "如何确认 Google Chrome 安装包来自 Google Play 官方且未被篡改？",
          a: "每次同步均在公开的 GitHub Actions 环境中通过 EFF <code>apkeep</code> 直接从 Google Play 拉取 <code>com.android.chrome</code> 官方原包，并公开输出文件 SHA-256、固定发布签名指纹、Google 官方原始签名指纹及完整构建日志，全程透明可审计。",
        },
      ],
    },
  };

  let currentAppId = "notion";
  let currentLatest = null;
  let currentHistoryCount = 0;
  const manifestCache = {};

  function trackEvent(name, data) {
    if (!name || typeof window === "undefined") return;
    if (window.umami && typeof window.umami.track === "function") {
      try {
        if (data && typeof data === "object" && Object.keys(data).length > 0) {
          window.umami.track(name, data);
        } else {
          window.umami.track(name);
        }
      } catch (_) {
        // Ignore analytics errors so user interactions are never blocked
      }
    }
  }

  function getDownloadEventName(format) {
    const normalized = String(format || "apk").toLowerCase();
    if (normalized === "trichrome_apk") return "download_trichrome";
    return normalized === "apks" ? "download_apks" : "download_apk";
  }

  function detectInitialApp() {
    try {
      const params = new URLSearchParams(window.location.search || "");
      const q = (params.get("app") || "").trim().toLowerCase();
      if (q === "chrome" || q === "google-chrome") return "chrome";
      if (q === "notion") return "notion";
    } catch (_) {
      // ignore
    }
    const hash = (window.location.hash || "").replace(/^#/, "").trim().toLowerCase();
    if (hash === "chrome" || hash === "google-chrome") return "chrome";
    if (hash === "notion") return "notion";

    const pathname = ((window.location && window.location.pathname) || "/").toLowerCase();
    if (pathname === "/chrome" || pathname.startsWith("/chrome/")) return "chrome";

    const bodyApp = document.body && document.body.getAttribute("data-page-app");
    if (bodyApp && APPS[bodyApp]) return bodyApp;
    return "notion";
  }

  function updateHeadMetadata(cfg) {
    document.title = cfg.pageTitle;
    const canonicalEl = document.querySelector('link[rel="canonical"]');
    if (canonicalEl) {
      canonicalEl.setAttribute("href", cfg.canonicalUrl);
    }
    const descEl = document.querySelector('meta[name="description"]');
    if (descEl) {
      descEl.setAttribute("content", cfg.metaDescription);
    }
    const ogUrl = document.querySelector('meta[property="og:url"]');
    if (ogUrl) {
      ogUrl.setAttribute("content", cfg.canonicalUrl);
    }
    const ogTitle = document.querySelector('meta[property="og:title"]');
    if (ogTitle) {
      ogTitle.setAttribute("content", cfg.pageTitle);
    }
    const ogDesc = document.querySelector('meta[property="og:description"]');
    if (ogDesc) {
      ogDesc.setAttribute("content", cfg.metaDescription);
    }
  }

  function syncUrlForApp(appId, historyMode) {
    if (!window.history) return;
    const cfg = APPS[appId] || APPS.notion;
    try {
      const url = new URL(window.location.href);
      url.pathname = cfg.path;
      url.searchParams.delete("app");
      if (url.hash === "#chrome" || url.hash === "#notion") {
        url.hash = "";
      }
      const nextHref = url.pathname + url.search + url.hash;
      const curHref = window.location.pathname + window.location.search + window.location.hash;
      if (nextHref === curHref) return;
      if (historyMode === "push" && typeof window.history.pushState === "function") {
        window.history.pushState({ app: appId }, "", nextHref);
      } else if (typeof window.history.replaceState === "function") {
        window.history.replaceState({ app: appId }, "", nextHref);
      }
    } catch (_) {
      // ignore
    }
  }

  function formatBytes(bytes) {
    if (typeof bytes !== "number" || !Number.isFinite(bytes) || bytes <= 0) {
      return "—";
    }
    const units = ["B", "KB", "MB", "GB"];
    let value = bytes;
    let idx = 0;
    while (value >= 1024 && idx < units.length - 1) {
      value /= 1024;
      idx += 1;
    }
    return `${value.toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
  }

  function formatDate(isoString) {
    if (!isoString) return "—";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return isoString;
    try {
      return new Intl.DateTimeFormat("zh-CN", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
        timeZone: "Asia/Shanghai",
      }).format(date);
    } catch (_) {
      return isoString.replace("T", " ").replace("Z", " UTC");
    }
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return;
      } catch (_) {
        // Fall back to execCommand when Clipboard API rejects (e.g. restricted WebView)
      }
    }
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(area);
    if (!ok) {
      throw new Error("copy failed");
    }
  }

  function bindCopyButtons() {
    document.querySelectorAll(".copy-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const targetId = btn.getAttribute("data-copy-target");
        const targetEl = targetId ? $(targetId) : null;
        const value = targetEl ? targetEl.dataset.rawValue || "" : "";
        if (!value) return;

        const originalLabel = btn.textContent;
        let success = false;
        try {
          await copyText(value);
          btn.textContent = "已复制";
          success = true;
        } catch (_) {
          btn.textContent = "复制失败";
        }
        trackEvent("copy_sha256", {
          app: currentAppId,
          target: String(targetId || "").replace(/-/g, "_"),
          version: (currentLatest && currentLatest.version) || "",
          success,
        });
        setTimeout(() => {
          btn.textContent = originalLabel;
        }, 1500);
      });
    });
  }

  function bindDownloadTracking() {
    const primaryBtn = $("download-btn");
    if (primaryBtn) {
      primaryBtn.addEventListener("click", () => {
        if (!currentLatest || !currentLatest.downloadUrl) return;
        const fmt = String(currentLatest.format || "apk").toLowerCase();
        trackEvent(getDownloadEventName(fmt), {
          app: currentAppId,
          version: currentLatest.version || "",
          format: fmt,
          section: "latest",
          filename: currentLatest.filename || "",
          is_inapp_browser: isInAppBrowser(),
        });
      });
    }

    const trichromeBtn = $("trichrome-download-btn");
    if (trichromeBtn) {
      trichromeBtn.addEventListener("click", () => {
        const sl = currentLatest && currentLatest.sharedLibrary;
        if (!sl || !sl.downloadUrl) return;
        trackEvent("download_trichrome", {
          app: currentAppId,
          version: (currentLatest && currentLatest.version) || "",
          format: "trichrome_apk",
          section: "latest",
          filename: sl.filename || "",
          is_inapp_browser: isInAppBrowser(),
        });
      });
    }

    const bundleBtn = $("bundle-download-btn");
    if (bundleBtn) {
      bundleBtn.addEventListener("click", () => {
        const bundle = currentLatest && currentLatest.originalBundle;
        if (!bundle || !bundle.downloadUrl) return;
        const fmt = String(bundle.format || "apks").toLowerCase();
        trackEvent(getDownloadEventName(fmt), {
          app: currentAppId,
          version: (currentLatest && currentLatest.version) || "",
          format: fmt,
          section: "latest",
          filename: bundle.filename || "",
          is_inapp_browser: isInAppBrowser(),
        });
      });
    }
  }

  function bindCollapsibleTracking() {
    const bundleDetails = $("bundle-details");
    if (bundleDetails) {
      bundleDetails.addEventListener("toggle", () => {
        if (!bundleDetails.open) return;
        trackEvent("expand_section", {
          app: currentAppId,
          section: "original_bundle",
          version: (currentLatest && currentLatest.version) || "",
        });
      });
    }

    const historyDetails = $("history-details");
    if (historyDetails) {
      historyDetails.addEventListener("toggle", () => {
        if (!historyDetails.open) return;
        trackEvent("expand_section", {
          app: currentAppId,
          section: "history",
          count: currentHistoryCount,
        });
      });
    }
  }

  function bindOutboundLinks() {
    document.querySelectorAll("[data-track-link]").forEach((link) => {
      link.addEventListener("click", () => {
        const target = link.getAttribute("data-track-link") || "";
        const position = link.getAttribute("data-track-position") || "";
        const payload = {
          app: currentAppId,
          target,
          position,
          url: link.href || link.getAttribute("href") || "",
        };
        if (target === "build_run_log" && currentLatest && currentLatest.version) {
          payload.version = currentLatest.version;
        }
        trackEvent("outbound_click", payload);
      });
    });
  }

  function setHashField(elId, value, placeholder) {
    const el = $(elId);
    const btn = document.querySelector(`[data-copy-target="${elId}"]`);
    if (!el) return;
    if (value) {
      el.textContent = value;
      el.dataset.rawValue = value;
      if (btn) btn.disabled = false;
    } else {
      el.textContent = placeholder;
      el.dataset.rawValue = "";
      if (btn) btn.disabled = true;
    }
  }

  function renderFaq(cfg) {
    const headingEl = $("faq-heading");
    const listEl = $("faq-list");
    if (!listEl || !Array.isArray(cfg.faqs)) return;
    if (headingEl) {
      headingEl.textContent = cfg.faqHeading || "常见问题";
    }
    listEl.innerHTML = cfg.faqs
      .map(
        (item, idx) =>
          `<details class="faq-item" data-faq-index="${idx}"><summary class="faq-question">${item.q}</summary><p class="faq-answer">${item.a}</p></details>`
      )
      .join("");
    listEl.querySelectorAll(".faq-item").forEach((detailsEl) => {
      detailsEl.addEventListener("toggle", () => {
        if (!detailsEl.open) return;
        trackEvent("expand_section", {
          app: currentAppId,
          section: "faq",
          index: Number(detailsEl.getAttribute("data-faq-index") || 0),
        });
      });
    });
  }

  function applyAppChromeUI(appId, isInitialHydration) {
    const cfg = APPS[appId] || APPS.notion;

    updateHeadMetadata(cfg);
    $("brand-title").textContent = cfg.brandTitle;
    $("brand-subtitle").textContent = cfg.brandSubtitle;
    $("brand-icon-notion").classList.toggle("hidden", appId !== "notion");
    $("brand-icon-chrome").classList.toggle("hidden", appId !== "chrome");

    document.querySelectorAll(".app-tab").forEach((tab) => {
      const active = tab.getAttribute("data-app") === appId;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });

    $("apk-note").innerHTML = cfg.apkNoteHtml;
    $("bundle-desc").innerHTML = cfg.bundleDescHtml;

    const manifestLink = $("footer-manifest-link");
    if (manifestLink) {
      manifestLink.href = cfg.manifestPath;
      manifestLink.textContent = cfg.manifestLabel;
    }
    const playLink = $("footer-play-link");
    if (playLink) {
      playLink.href = cfg.playUrl;
    }

    const staticApp = document.body && document.body.getAttribute("data-page-app");
    if (!isInitialHydration || staticApp !== appId) {
      renderFaq(cfg);
    } else {
      // Bind tracking to server-rendered FAQ items without replacing DOM
      const faqList = $("faq-list");
      if (faqList) {
        faqList.querySelectorAll(".faq-item").forEach((detailsEl, idx) => {
          if (detailsEl.dataset.faqBound === "1") return;
          detailsEl.dataset.faqBound = "1";
          detailsEl.addEventListener("toggle", () => {
            if (!detailsEl.open) return;
            trackEvent("expand_section", {
              app: currentAppId,
              section: "faq",
              index: idx,
            });
          });
        });
      }
    }

    // Collapse details when switching apps so expand_section tracks cleanly
    const bundleDetails = $("bundle-details");
    if (bundleDetails) bundleDetails.open = false;
    const historyDetails = $("history-details");
    if (historyDetails) historyDetails.open = false;
  }

  function renderInstallGuide(hasSharedLibrary) {
    const titleEl = $("guide-title");
    const subEl = $("guide-subtitle");
    const listEl = $("guide-steps");
    if (!titleEl || !subEl || !listEl) return;

    if (hasSharedLibrary) {
      titleEl.textContent = "快速安装（Chrome 配套指引）";
      subEl.textContent = "无需额外安装器";
      listEl.innerHTML = [
        '<li><span class="step-num">1</span><div><strong>（按需）先装基础依赖 TrichromeLibrary</strong><p>如果手机未内置 Google 服务或直接安装 Chrome 提示“缺少共享库”，请先下载并安装上方第 1 步的 <code>TrichromeLibrary</code> 官方原签名 APK。</p></div></li>',
        '<li><span class="step-num">2</span><div><strong>下载并安装 Google Chrome 单文件 APK</strong><p>使用手机系统浏览器点击第 2 步按钮下载 <code>Chrome-*.apk</code>，按系统提示允许“安装未知来源应用”即可完成安装。</p></div></li>',
        '<li><span class="step-num">3</span><div><strong>后续更新可直接覆盖升级</strong><p>本站使用固定私钥签名 Chrome，后续每周新版按同样顺序覆盖安装即可，不会丢失本地书签与配置。</p></div></li>',
      ].join("");
    } else {
      titleEl.textContent = "快速安装（3 步直装）";
      subEl.textContent = "无需额外安装器";
      listEl.innerHTML = [
        '<li><span class="step-num">1</span><div><strong>系统浏览器下载</strong><p>点击上方主下载按钮，使用手机系统浏览器将 <code>.apk</code> 文件保存至本地。</p></div></li>',
        '<li><span class="step-num">2</span><div><strong>点击安装包并允许未知应用</strong><p>点击下载完成的文件，若系统提示安全限制，按指引为浏览器开启“允许安装未知来源应用”。</p></div></li>',
        '<li><span class="step-num">3</span><div><strong>完成安装，后续可直接覆盖升级</strong><p>本站使用固定私钥签名，后续每周新版直接下载覆盖安装即可，无需卸载重装。</p></div></li>',
      ].join("");
    }
  }

  function renderSharedLibrary(latest) {
    const box = $("trichrome-box");
    const stepLabel = $("primary-step-label");
    const hashRow = $("trichrome-sha256-row");
    const sl = latest && latest.sharedLibrary;

    if (!sl || !sl.downloadUrl) {
      if (box) box.classList.add("hidden");
      if (stepLabel) stepLabel.classList.add("hidden");
      if (hashRow) hashRow.classList.add("hidden");
      setHashField("trichrome-sha256", "", "—");
      renderInstallGuide(false);
      return false;
    }

    $("trichrome-filename").textContent = sl.filename || "TrichromeLibrary.apk";
    const metaParts = [formatBytes(sl.sizeBytes)];
    if (sl.versionCode) {
      metaParts.push(`versionCode ${sl.versionCode}`);
    }
    $("trichrome-meta").textContent = metaParts.join(" · ");

    const dlBtn = $("trichrome-download-btn");
    dlBtn.href = sl.downloadUrl;
    if (sl.filename) {
      dlBtn.setAttribute("download", sl.filename);
    }
    $("trichrome-btn-label").textContent = `下载基础依赖（${formatBytes(sl.sizeBytes)}）`;

    setHashField("trichrome-sha256", sl.sha256 || "", "暂无校验值");

    if (box) box.classList.remove("hidden");
    if (stepLabel) stepLabel.classList.remove("hidden");
    if (hashRow) hashRow.classList.remove("hidden");
    renderInstallGuide(true);
    return true;
  }

  function renderSplitsList(splits) {
    const block = $("splits-block");
    const listEl = $("splits-list");
    const countEl = $("splits-count");
    if (!block || !listEl || !countEl) return;

    const items = Array.isArray(splits) ? splits : [];
    if (items.length === 0) {
      block.classList.add("hidden");
      return;
    }

    countEl.textContent = String(items.length);
    listEl.innerHTML = "";
    items.forEach((item) => {
      const li = document.createElement("li");
      if (typeof item === "string") {
        li.textContent = item;
      } else if (item && typeof item === "object") {
        const parts = [item.name || "unknown.apk"];
        if (typeof item.sizeBytes === "number" && item.sizeBytes > 0) {
          parts.push(formatBytes(item.sizeBytes));
        }
        if (Array.isArray(item.abis) && item.abis.length > 0) {
          parts.push(item.abis.join(", "));
        }
        li.textContent = parts.join(" · ");
      }
      listEl.appendChild(li);
    });
    block.classList.remove("hidden");
  }

  function renderOriginalBundle(latest) {
    const card = $("bundle-card");
    if (!card) return;
    const cfg = APPS[currentAppId] || APPS.notion;

    const bundle = latest && latest.originalBundle;
    if (!bundle || !bundle.downloadUrl) {
      card.classList.add("hidden");
      return;
    }

    $("bundle-filename").textContent = bundle.filename || cfg.defaultBundleFilename;
    $("bundle-size").textContent = `${bundle.format || "APKS"} · ${formatBytes(bundle.sizeBytes)}`;
    $("bundle-summary-meta").textContent = `未重签 · ${formatBytes(bundle.sizeBytes)} · ${cfg.bundleSummarySuffix}`;

    const dlBtn = $("bundle-download-btn");
    dlBtn.href = bundle.downloadUrl;
    if (bundle.filename) {
      dlBtn.setAttribute("download", bundle.filename);
    }

    setHashField("bundle-sha256", bundle.sha256 || "", "暂无校验值");
    renderSplitsList(latest.splits || []);
    card.classList.remove("hidden");
  }

  function renderHistory(history, latestVersion) {
    const countEl = $("history-count");
    const bodyEl = $("history-body");
    if (!countEl || !bodyEl) return;

    const list = Array.isArray(history) ? history.filter((item) => item && item.version) : [];
    currentHistoryCount = list.length;
    countEl.textContent = `${list.length} 个可用`;

    if (list.length === 0) {
      bodyEl.innerHTML = '<p class="muted small empty-history">暂无已归档的历史版本。</p>';
      return;
    }

    const ul = document.createElement("ul");
    ul.className = "history-list";

    list.forEach((item) => {
      const li = document.createElement("li");
      li.className = "history-item";

      const main = document.createElement("div");
      main.className = "history-item-main";

      const title = document.createElement("div");
      title.className = "history-item-title";

      const verSpan = document.createElement("span");
      verSpan.textContent = `v${item.version}`;
      title.appendChild(verSpan);

      if (latestVersion && item.version === latestVersion) {
        const curBadge = document.createElement("span");
        curBadge.className = "badge badge-ready";
        curBadge.textContent = "当前最新";
        title.appendChild(curBadge);
      }

      const meta = document.createElement("div");
      meta.className = "history-item-meta";
      const dateStr = formatDate(item.syncedAt);
      const sizeStr = formatBytes(item.sizeBytes);
      meta.textContent = `${dateStr} · ${sizeStr}`;

      main.appendChild(title);
      main.appendChild(meta);
      li.appendChild(main);

      const actions = document.createElement("div");
      actions.className = "history-actions";

      if (item.sharedLibrary && item.sharedLibrary.downloadUrl) {
        const slLink = document.createElement("a");
        slLink.className = "history-dl";
        slLink.href = item.sharedLibrary.downloadUrl;
        slLink.setAttribute("download", item.sharedLibrary.filename || "");
        slLink.textContent = "基础依赖 APK";
        slLink.addEventListener("click", () => {
          trackEvent("download_trichrome", {
            app: currentAppId,
            version: item.version || "",
            format: "trichrome_apk",
            section: "history",
            filename: item.sharedLibrary.filename || "",
            is_inapp_browser: isInAppBrowser(),
          });
        });
        actions.appendChild(slLink);
      }

      if (item.downloadUrl) {
        const link = document.createElement("a");
        link.className = "history-dl history-dl-primary";
        link.href = item.downloadUrl;
        link.setAttribute("download", item.filename || "");
        link.textContent = `下载 ${item.format || "APK"}`;
        link.addEventListener("click", () => {
          const fmt = String(item.format || "apk").toLowerCase();
          trackEvent(getDownloadEventName(fmt), {
            app: currentAppId,
            version: item.version || "",
            format: fmt,
            section: "history",
            filename: item.filename || "",
            is_inapp_browser: isInAppBrowser(),
          });
        });
        actions.appendChild(link);
      }

      if (item.originalBundle && item.originalBundle.downloadUrl) {
        const bundleLink = document.createElement("a");
        bundleLink.className = "history-dl";
        bundleLink.href = item.originalBundle.downloadUrl;
        bundleLink.setAttribute("download", item.originalBundle.filename || "");
        bundleLink.textContent = `原签名 ${item.originalBundle.format || "APKS"}`;
        bundleLink.addEventListener("click", () => {
          const fmt = String(item.originalBundle.format || "apks").toLowerCase();
          trackEvent(getDownloadEventName(fmt), {
            app: currentAppId,
            version: item.version || "",
            format: fmt,
            section: "history",
            filename: item.originalBundle.filename || "",
            is_inapp_browser: isInAppBrowser(),
          });
        });
        actions.appendChild(bundleLink);
      }

      li.appendChild(actions);
      ul.appendChild(li);
    });

    bodyEl.innerHTML = "";
    bodyEl.appendChild(ul);
  }

  function renderLoading() {
    currentLatest = null;
    $("loading-state").classList.remove("hidden");
    $("error-state").classList.add("hidden");
    $("pending-state").classList.add("hidden");
    $("ready-state").classList.add("hidden");
  }

  function renderPending(data) {
    const cfg = APPS[currentAppId] || APPS.notion;
    currentLatest = null;
    $("loading-state").classList.add("hidden");
    $("error-state").classList.add("hidden");
    $("ready-state").classList.add("hidden");
    $("pending-state").classList.remove("hidden");

    const pkg = data.packageId || cfg.packageId;
    const detected = data.detectedVersion ? `已探测到最新版本 v${data.detectedVersion}` : `等待 ${cfg.name} 首次同步`;
    $("pending-package").textContent = pkg;
    $("pending-version").textContent = detected;
    $("pending-updated").textContent = formatDate(data.updatedAt);

    renderSharedLibrary(null);
    setHashField("file-sha256", "", "首次同步完成后自动生成");
    setHashField("signer-sha256", "", "首次同步完成后自动提取");
    $("original-signer-row").classList.add("hidden");
    $("bundle-card").classList.add("hidden");
    $("build-run-link").classList.add("hidden");
    renderHistory(data.history || [], "");
  }

  function renderReady(data) {
    const cfg = APPS[currentAppId] || APPS.notion;
    const latest = data.latest;
    currentLatest = latest;
    $("loading-state").classList.add("hidden");
    $("error-state").classList.add("hidden");
    $("pending-state").classList.add("hidden");
    $("ready-state").classList.remove("hidden");

    const format = (latest.format || "APK").toUpperCase();
    const abis = Array.isArray(latest.abis) && latest.abis.length > 0 ? latest.abis.join("/") : "arm64-v8a";
    $("release-badge").textContent = format === "APK" ? "推荐 · 单文件 APK 直接安装" : `官方原包 · ${format}`;
    $("release-arch").textContent = `${abis} · 含中文`;
    $("release-version").textContent = `v${latest.version}`;
    $("release-package").textContent = data.packageId || cfg.packageId;
    $("release-date").textContent = formatDate(latest.syncedAt || data.updatedAt);
    $("release-size").textContent = formatBytes(latest.sizeBytes);
    $("release-filename").textContent = latest.filename || "—";

    const minAndroidEl = $("release-min-android");
    if (latest.minAndroid) {
      minAndroidEl.textContent = `Android ${latest.minAndroid}+`;
      minAndroidEl.classList.remove("hidden");
    } else {
      minAndroidEl.classList.add("hidden");
    }

    const hasSharedLib = renderSharedLibrary(latest);

    const dlBtn = $("download-btn");
    dlBtn.href = latest.downloadUrl || "#";
    if (latest.filename) {
      dlBtn.setAttribute("download", latest.filename);
    }
    if (hasSharedLib) {
      $("download-btn-label").textContent = `下载 ${cfg.name} APK（${formatBytes(latest.sizeBytes)}）`;
    } else {
      $("download-btn-label").textContent =
        format === "APK"
          ? `下载单文件 APK（${formatBytes(latest.sizeBytes)}）`
          : `下载 ${format}（${formatBytes(latest.sizeBytes)}）`;
    }

    const buildRunLink = $("build-run-link");
    if (latest.buildRunUrl) {
      buildRunLink.href = latest.buildRunUrl;
      buildRunLink.classList.remove("hidden");
    } else {
      buildRunLink.classList.add("hidden");
    }

    $("file-sha256-label").textContent = `${cfg.name} 单文件 APK SHA-256`;
    setHashField("file-sha256", latest.sha256 || "", "暂无校验值");
    setHashField("signer-sha256", latest.signerSha256 || "", "未能提取签名指纹");

    const origSigner = latest.originalSignerSha256 || (latest.originalBundle && latest.originalBundle.signerSha256) || "";
    const origRow = $("original-signer-row");
    if (origSigner) {
      setHashField("original-signer-sha256", origSigner, "—");
      origRow.classList.remove("hidden");
    } else {
      origRow.classList.add("hidden");
    }

    renderOriginalBundle(latest);
    renderHistory(data.history || [], latest.version);
  }

  function renderError(message) {
    currentLatest = null;
    $("loading-state").classList.add("hidden");
    $("pending-state").classList.add("hidden");
    $("ready-state").classList.add("hidden");
    $("error-state").classList.remove("hidden");
    $("error-message").textContent = message;
  }

  async function loadApp(appId, options) {
    const opts = options || {};
    const nextId = APPS[appId] ? appId : "notion";
    const prevId = currentAppId;
    currentAppId = nextId;
    const cfg = APPS[nextId];

    applyAppChromeUI(nextId, Boolean(opts.initialHydration));
    if (opts.updateUrl !== false) {
      syncUrlForApp(nextId, opts.historyMode || "push");
    }
    if (opts.trackSwitch && prevId !== nextId) {
      trackEvent("switch_app", {
        from: prevId,
        to: nextId,
        trigger: opts.trigger || "click",
      });
    }

    if (manifestCache[nextId]) {
      const cached = manifestCache[nextId];
      if (cached && cached.status === "ready" && cached.latest && cached.latest.downloadUrl) {
        renderReady(cached);
      } else {
        renderPending(cached || {});
      }
      return;
    }

    const staticApp = document.body && document.body.getAttribute("data-page-app");
    const hasStaticHero =
      opts.initialHydration &&
      staticApp === nextId &&
      $("ready-state") &&
      !$("ready-state").classList.contains("hidden");
    if (!hasStaticHero) {
      renderLoading();
    }

    try {
      const resp = await fetch(cfg.manifestPath, { cache: "no-cache" });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const data = await resp.json();
      manifestCache[nextId] = data;
      // Guard against stale response if user switched tab rapidly
      if (currentAppId !== nextId) return;
      if (data && data.status === "ready" && data.latest && data.latest.downloadUrl) {
        renderReady(data);
      } else {
        renderPending(data || {});
      }
    } catch (err) {
      if (currentAppId !== nextId) return;
      renderError(`读取 ${cfg.manifestLabel} 失败：${err instanceof Error ? err.message : String(err)}`);
    }
  }

  function setupAppSwitcher() {
    document.querySelectorAll(".app-tab").forEach((tab) => {
      tab.addEventListener("click", (event) => {
        if (
          event.defaultPrevented ||
          event.button !== 0 ||
          event.metaKey ||
          event.ctrlKey ||
          event.shiftKey ||
          event.altKey
        ) {
          return;
        }
        const targetApp = tab.getAttribute("data-app");
        if (!targetApp) return;
        event.preventDefault();
        if (targetApp === currentAppId) return;
        loadApp(targetApp, {
          trackSwitch: true,
          trigger: "click",
          updateUrl: true,
          historyMode: "push",
        });
      });
    });

    window.addEventListener("popstate", () => {
      const targetApp = detectInitialApp();
      if (targetApp !== currentAppId) {
        loadApp(targetApp, { trackSwitch: true, trigger: "popstate", updateUrl: false });
      }
    });

    window.addEventListener("hashchange", () => {
      const hash = (window.location.hash || "").replace(/^#/, "").trim().toLowerCase();
      if ((hash === "chrome" || hash === "google-chrome") && currentAppId !== "chrome") {
        loadApp("chrome", { trackSwitch: true, trigger: "hash", updateUrl: true, historyMode: "replace" });
      } else if (hash === "notion" && currentAppId !== "notion") {
        loadApp("notion", { trackSwitch: true, trigger: "hash", updateUrl: true, historyMode: "replace" });
      }
    });
  }

  function getInAppBrowserName() {
    const search = (window.location && window.location.search) || "";
    try {
      const params = new URLSearchParams(search);
      if (params.get("preview_inapp") === "1" || params.get("preview_inapp") === "true") {
        return "preview";
      }
    } catch (_) {
      if (search.includes("preview_inapp=1")) return "preview";
    }
    const ua = (navigator && navigator.userAgent) || "";
    if (/MicroMessenger/i.test(ua)) return "wechat";
    if (/QQ\//i.test(ua)) return "qq";
    if (/Weibo/i.test(ua)) return "weibo";
    if (/DingTalk/i.test(ua)) return "dingtalk";
    if (/AlipayClient/i.test(ua)) return "alipay";
    if (/Feishu|Lark/i.test(ua)) return "feishu";
    return "";
  }

  function isInAppBrowser() {
    return Boolean(getInAppBrowserName());
  }

  function setupInAppBanner() {
    const banner = $("inapp-banner");
    if (!banner) return;
    const browserName = getInAppBrowserName();
    if (!browserName) {
      banner.classList.add("hidden");
      return;
    }
    banner.classList.remove("hidden");

    const emitBannerShown = () => {
      if (banner.dataset.trackedShown === "1") return;
      if (window.umami && typeof window.umami.track === "function") {
        banner.dataset.trackedShown = "1";
        trackEvent("inapp_banner_shown", { app: currentAppId, browser: browserName });
      }
    };
    emitBannerShown();
    if (banner.dataset.trackedShown !== "1") {
      window.addEventListener("load", emitBannerShown, { once: true });
    }

    const copyUrlBtn = $("inapp-copy-url");
    if (copyUrlBtn) {
      copyUrlBtn.addEventListener("click", async () => {
        const original = copyUrlBtn.textContent;
        const pageUrl = (window.location && window.location.href) || "https://notionapk.flyooo.uk/";
        let success = false;
        try {
          await copyText(pageUrl);
          copyUrlBtn.textContent = "已复制";
          success = true;
        } catch (_) {
          copyUrlBtn.textContent = "复制失败";
        }
        trackEvent("inapp_copy_url", { app: currentAppId, browser: browserName, success });
        setTimeout(() => {
          copyUrlBtn.textContent = original;
        }, 1500);
      });
    }
  }

  function setupWechatPopover() {
    const entry = $("wechat-entry");
    const trigger = $("wechat-trigger");
    const footerTrigger = $("footer-wechat-trigger");
    const popover = $("wechat-popover");
    const backdrop = $("wechat-backdrop");
    const closeBtn = $("wechat-close");
    const copyBtn = $("wechat-copy-btn");

    if (!entry || !trigger || !popover) return;

    const hoverMedia = window.matchMedia
      ? window.matchMedia("(hover: hover) and (pointer: fine)")
      : null;

    let isOpen = false;
    let isPinned = false;
    let isModal = false;
    let hoverCloseTimer = null;
    let lastTriggerEl = null;
    let hasTrackedHoverOpen = false;

    function canHoverPopover() {
      return Boolean(hoverMedia && hoverMedia.matches && window.innerWidth >= 600);
    }

    function clearHoverTimer() {
      if (hoverCloseTimer) {
        clearTimeout(hoverCloseTimer);
        hoverCloseTimer = null;
      }
    }

    function openPopover(options) {
      const opts = options || {};
      clearHoverTimer();
      isOpen = true;
      isPinned = Boolean(opts.pinned);
      isModal = Boolean(opts.modal || !canHoverPopover());
      if (opts.triggerEl) {
        lastTriggerEl = opts.triggerEl;
      }

      popover.classList.remove("hidden");
      popover.classList.toggle("is-modal", isModal);
      popover.setAttribute("aria-modal", isModal ? "true" : "false");
      trigger.setAttribute("aria-expanded", "true");

      if (backdrop) {
        backdrop.classList.toggle("hidden", !isModal);
      }
    }

    function closePopover(restoreFocus) {
      clearHoverTimer();
      if (!isOpen) return;
      isOpen = false;
      isPinned = false;
      isModal = false;

      popover.classList.add("hidden");
      popover.classList.remove("is-modal");
      popover.setAttribute("aria-modal", "false");
      trigger.setAttribute("aria-expanded", "false");

      if (backdrop) {
        backdrop.classList.add("hidden");
      }

      if (restoreFocus && lastTriggerEl && typeof lastTriggerEl.focus === "function") {
        lastTriggerEl.focus();
      }
    }

    trigger.addEventListener("click", (event) => {
      event.stopPropagation();
      if (isOpen && isPinned) {
        closePopover(false);
      } else {
        const modal = !canHoverPopover();
        openPopover({
          pinned: true,
          modal,
          triggerEl: trigger,
        });
        trackEvent("wechat_qr_open", {
          app: currentAppId,
          account: "程序杂念",
          position: "header",
          trigger: "click",
          mode: modal ? "modal" : "popover",
        });
      }
    });

    if (footerTrigger) {
      footerTrigger.addEventListener("click", (event) => {
        event.stopPropagation();
        openPopover({
          pinned: true,
          modal: true,
          triggerEl: footerTrigger,
        });
        trackEvent("wechat_qr_open", {
          app: currentAppId,
          account: "程序杂念",
          position: "footer",
          trigger: "click",
          mode: "modal",
        });
      });
    }

    entry.addEventListener("mouseenter", () => {
      if (!canHoverPopover() || isModal) return;
      clearHoverTimer();
      if (!isOpen) {
        openPopover({ pinned: false, modal: false });
        if (!hasTrackedHoverOpen) {
          hasTrackedHoverOpen = true;
          trackEvent("wechat_qr_open", {
            app: currentAppId,
            account: "程序杂念",
            position: "header",
            trigger: "hover",
            mode: "popover",
          });
        }
      }
    });

    entry.addEventListener("mouseleave", () => {
      if (!canHoverPopover() || isPinned || isModal) return;
      clearHoverTimer();
      hoverCloseTimer = setTimeout(() => {
        closePopover(false);
      }, 140);
    });

    if (closeBtn) {
      closeBtn.addEventListener("click", (event) => {
        event.stopPropagation();
        closePopover(true);
      });
    }

    if (backdrop) {
      backdrop.addEventListener("click", () => {
        closePopover(true);
      });
    }

    document.addEventListener("click", (event) => {
      if (!isOpen) return;
      const target = event.target;
      if (
        popover.contains(target) ||
        trigger.contains(target) ||
        (footerTrigger && footerTrigger.contains(target))
      ) {
        return;
      }
      closePopover(false);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && isOpen) {
        event.preventDefault();
        closePopover(true);
      }
    });

    if (copyBtn) {
      copyBtn.addEventListener("click", async (event) => {
        event.stopPropagation();
        const text = copyBtn.getAttribute("data-copy-text") || "程序杂念";
        const originalLabel = copyBtn.textContent;
        let success = false;
        try {
          await copyText(text);
          copyBtn.textContent = "已复制";
          success = true;
        } catch (_) {
          copyBtn.textContent = "复制失败";
        }
        trackEvent("copy_wechat_account", { app: currentAppId, account: text, success });
        setTimeout(() => {
          copyBtn.textContent = originalLabel;
        }, 1500);
      });
    }
  }

  function init() {
    currentAppId = detectInitialApp();
    setupInAppBanner();
    setupWechatPopover();
    setupAppSwitcher();
    bindCopyButtons();
    bindDownloadTracking();
    bindCollapsibleTracking();
    bindOutboundLinks();
    loadApp(currentAppId, { trackSwitch: false, updateUrl: false, initialHydration: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
