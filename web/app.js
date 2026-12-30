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
      await navigator.clipboard.writeText(text);
      return;
    }
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    document.body.removeChild(area);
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
          setTimeout(() => {
            btn.textContent = originalLabel;
          }, 1500);
        } catch (_) {
          btn.textContent = "复制失败";
          setTimeout(() => {
            btn.textContent = originalLabel;
          }, 1500);
        }
      });
    });
  }

  function activateGuideTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      const isActive = btn.getAttribute("data-tab") === tabName;
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    const apkPanel = $("guide-apk");
    const apksPanel = $("guide-apks");
    if (apkPanel && apksPanel) {
      apkPanel.classList.toggle("hidden", tabName !== "apk");
      apksPanel.classList.toggle("hidden", tabName !== "apks");
    }
  }

  function bindGuideTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tab = btn.getAttribute("data-tab") || "apk";
        activateGuideTab(tab);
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

      if (item.format) {
        const fmtBadge = document.createElement("span");
        fmtBadge.className = "badge badge-format";
        fmtBadge.textContent = item.format;
        title.appendChild(fmtBadge);
      }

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

      if (item.downloadUrl) {
        const link = document.createElement("a");
        link.className = "history-dl";
        link.href = item.downloadUrl;
        link.setAttribute("download", item.filename || "");
        link.textContent = "下载";
        li.appendChild(link);
      }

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
    renderHistory(data.history || [], "");
  }

  function renderReady(data) {
    const latest = data.latest;
    $("loading-state").classList.add("hidden");
    $("pending-state").classList.add("hidden");
    $("ready-state").classList.remove("hidden");

    const format = (latest.format || "APK").toUpperCase();
    $("release-format").textContent = format;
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
    $("download-btn-label").textContent = `下载 ${format}（${formatBytes(latest.sizeBytes)}）`;

    const isSplit = format === "APKS" || format === "XAPK";
    $("split-hint").classList.toggle("hidden", !isSplit);
    activateGuideTab(isSplit ? "apks" : "apk");

    const splits = Array.isArray(latest.splits) ? latest.splits : [];
    const splitsDetails = $("splits-details");
    if (splits.length > 0) {
      $("splits-count").textContent = String(splits.length);
      const listEl = $("splits-list");
      listEl.innerHTML = "";
      splits.forEach((item) => {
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
      splitsDetails.classList.remove("hidden");
    } else {
      splitsDetails.classList.add("hidden");
    }

    setHashField("file-sha256", latest.sha256 || "", "暂无校验值");
    setHashField("signer-sha256", latest.signerSha256 || "", "未能提取签名指纹");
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

  async function init() {
    setupInAppBanner();
    bindCopyButtons();
    bindGuideTabs();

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
