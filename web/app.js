(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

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
        try {
          await copyText(value);
          btn.textContent = "已复制";
        } catch (_) {
          btn.textContent = "复制失败";
        }
        setTimeout(() => {
          btn.textContent = originalLabel;
        }, 1500);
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

    const bundle = latest && latest.originalBundle;
    if (!bundle || !bundle.downloadUrl) {
      card.classList.add("hidden");
      return;
    }

    $("bundle-filename").textContent = bundle.filename || "Notion.apks";
    $("bundle-size").textContent = `${bundle.format || "APKS"} · ${formatBytes(bundle.sizeBytes)}`;
    $("bundle-summary-meta").textContent = `未重签 · ${formatBytes(bundle.sizeBytes)} · 支持 Google 一键登录`;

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

      if (item.downloadUrl) {
        const link = document.createElement("a");
        link.className = "history-dl history-dl-primary";
        link.href = item.downloadUrl;
        link.setAttribute("download", item.filename || "");
        link.textContent = `下载 ${item.format || "APK"}`;
        actions.appendChild(link);
      }

      if (item.originalBundle && item.originalBundle.downloadUrl) {
        const bundleLink = document.createElement("a");
        bundleLink.className = "history-dl";
        bundleLink.href = item.originalBundle.downloadUrl;
        bundleLink.setAttribute("download", item.originalBundle.filename || "");
        bundleLink.textContent = `原签名 ${item.originalBundle.format || "APKS"}`;
        actions.appendChild(bundleLink);
      }

      li.appendChild(actions);
      ul.appendChild(li);
    });

    bodyEl.innerHTML = "";
    bodyEl.appendChild(ul);
  }

  function renderPending(data) {
    $("loading-state").classList.add("hidden");
    $("ready-state").classList.add("hidden");
    $("pending-state").classList.remove("hidden");

    const pkg = data.packageId || "notion.id";
    const detected = data.detectedVersion ? `已探测到最新版本 v${data.detectedVersion}` : "等待首次同步";
    $("pending-package").textContent = pkg;
    $("pending-version").textContent = detected;
    $("pending-updated").textContent = formatDate(data.updatedAt);

    setHashField("file-sha256", "", "首次同步完成后自动生成");
    setHashField("signer-sha256", "", "首次同步完成后自动提取");
    $("original-signer-row").classList.add("hidden");
    $("bundle-card").classList.add("hidden");
    $("build-run-link").classList.add("hidden");
    renderHistory(data.history || [], "");
  }

  function renderReady(data) {
    const latest = data.latest;
    $("loading-state").classList.add("hidden");
    $("pending-state").classList.add("hidden");
    $("ready-state").classList.remove("hidden");

    const format = (latest.format || "APK").toUpperCase();
    const abis = Array.isArray(latest.abis) && latest.abis.length > 0 ? latest.abis.join("/") : "arm64-v8a";
    $("release-badge").textContent = format === "APK" ? "推荐 · 单文件 APK 直接安装" : `官方原包 · ${format}`;
    $("release-arch").textContent = `${abis} · 含中文`;
    $("release-version").textContent = `v${latest.version}`;
    $("release-package").textContent = data.packageId || "notion.id";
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

    const dlBtn = $("download-btn");
    dlBtn.href = latest.downloadUrl || "#";
    if (latest.filename) {
      dlBtn.setAttribute("download", latest.filename);
    }
    $("download-btn-label").textContent =
      format === "APK"
        ? `下载单文件 APK（${formatBytes(latest.sizeBytes)}）`
        : `下载 ${format}（${formatBytes(latest.sizeBytes)}）`;

    const buildRunLink = $("build-run-link");
    if (latest.buildRunUrl) {
      buildRunLink.href = latest.buildRunUrl;
      buildRunLink.classList.remove("hidden");
    } else {
      buildRunLink.classList.add("hidden");
    }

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
    $("loading-state").classList.add("hidden");
    $("pending-state").classList.add("hidden");
    $("ready-state").classList.add("hidden");
    $("error-state").classList.remove("hidden");
    $("error-message").textContent = message;
  }

  function isInAppBrowser() {
    const search = (window.location && window.location.search) || "";
    try {
      const params = new URLSearchParams(search);
      if (params.get("preview_inapp") === "1" || params.get("preview_inapp") === "true") {
        return true;
      }
    } catch (_) {
      if (search.includes("preview_inapp=1")) return true;
    }
    const ua = (navigator && navigator.userAgent) || "";
    return /MicroMessenger|QQ\/|Weibo|DingTalk|AlipayClient|Feishu|Lark/i.test(ua);
  }

  function setupInAppBanner() {
    const banner = $("inapp-banner");
    if (!banner) return;
    if (!isInAppBrowser()) {
      banner.classList.add("hidden");
      return;
    }
    banner.classList.remove("hidden");

    const copyUrlBtn = $("inapp-copy-url");
    if (copyUrlBtn) {
      copyUrlBtn.addEventListener("click", async () => {
        const original = copyUrlBtn.textContent;
        const pageUrl = (window.location && window.location.href) || "https://notionapk.flyooo.uk/";
        try {
          await copyText(pageUrl);
          copyUrlBtn.textContent = "已复制";
        } catch (_) {
          copyUrlBtn.textContent = "复制失败";
        }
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
        openPopover({
          pinned: true,
          modal: !canHoverPopover(),
          triggerEl: trigger,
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
      });
    }

    entry.addEventListener("mouseenter", () => {
      if (!canHoverPopover() || isModal) return;
      clearHoverTimer();
      if (!isOpen) {
        openPopover({ pinned: false, modal: false });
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
        try {
          await copyText(text);
          copyBtn.textContent = "已复制";
        } catch (_) {
          copyBtn.textContent = "复制失败";
        }
        setTimeout(() => {
          copyBtn.textContent = originalLabel;
        }, 1500);
      });
    }
  }

  async function init() {
    setupInAppBanner();
    setupWechatPopover();
    bindCopyButtons();

    try {
      const resp = await fetch("./latest.json", { cache: "no-cache" });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const data = await resp.json();
      if (data && data.status === "ready" && data.latest && data.latest.downloadUrl) {
        renderReady(data);
      } else {
        renderPending(data || {});
      }
    } catch (err) {
      renderError(`读取 latest.json 失败：${err instanceof Error ? err.message : String(err)}`);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
