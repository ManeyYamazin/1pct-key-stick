/**
 * 1% Key Stick — WebHID Configurator (Vanilla JS)
 *
 * Protocol matches firmware/keystick_fw/keystick_fw.ino:
 *   - VID 0x1209 / PID 0x5521 / Usage Page 0xFF00 / Usage 0x01
 *   - Fixed 64-byte reports (reportId = 0)
 *   - 128-byte DataFlash:
 *       [0x00] Magic1 (0x5A)
 *       [0x01] Magic2 (0x01)
 *       [0x02] Flags  (Bit0: 0=JIS, 1=US | Bit1: 0=Slow Typewriter, 1=Fast)
 *       [0x03] len1   (0..123)
 *       [0x04] len2   (0..123, len1 + len2 <= 123)
 *       [0x05..0x7F] Shared 123B ASCII text pool (Slot1 + Slot2)
 */

(() => {
  "use strict";

  // -------------------------------------------------------------------------
  // Protocol Constants
  // -------------------------------------------------------------------------
  const USB_VID = 0x1209;
  const USB_PID = 0x5521;
  const USAGE_PAGE = 0xff00;
  const USAGE_ID = 0x01;

  const REPORT_SIZE = 64;
  const DF_SIZE = 128;
  const DF_OFF_FLAGS = 0x02;
  const DF_OFF_LEN1 = 0x03;
  const DF_OFF_LEN2 = 0x04;
  const DF_OFF_POOL = 0x05;
  const MAX_POOL_BYTES = 123;
  const MAX_CHUNK_BYTES = 60;

  const CMD_GET_INFO = 0x01;
  const CMD_READ_CHUNK = 0x02;
  const CMD_WRITE_CHUNK = 0x03;
  const CMD_WRITE_COMMIT = 0x04;
  const CMD_FACTORY_RESET = 0x05;
  const CMD_BOOTLOADER = 0xf0;

  const STATUS_OK = 0x00;

  // -------------------------------------------------------------------------
  // DOM References
  // -------------------------------------------------------------------------
  const el = {
    headerLed: document.getElementById("headerLed"),
    svgSleeveBody: document.getElementById("svgSleeveBody"),
    svgCapBody: document.getElementById("svgCapBody"),
    colorDots: document.querySelectorAll(".color-dot"),
    fwBadge: document.getElementById("fwBadge"),
    unsupportedBanner: document.getElementById("unsupportedBanner"),
    statusDot: document.getElementById("statusDot"),
    statusText: document.getElementById("statusText"),
    statusSub: document.getElementById("statusSub"),
    btnConnect: document.getElementById("btnConnect"),
    btnDisconnect: document.getElementById("btnDisconnect"),
    editorSection: document.getElementById("editorSection"),
    totalByteBadge: document.getElementById("totalByteBadge"),
    meterSlot1: document.getElementById("meterSlot1"),
    meterSlot2: document.getElementById("meterSlot2"),
    slot1Bytes: document.getElementById("slot1Bytes"),
    slot2Bytes: document.getElementById("slot2Bytes"),
    remainBytes: document.getElementById("remainBytes"),
    slot1Input: document.getElementById("slot1Input"),
    slot2Input: document.getElementById("slot2Input"),
    slot1Error: document.getElementById("slot1Error"),
    slot2Error: document.getElementById("slot2Error"),
    layoutRadios: document.querySelectorAll('input[name="layout"]'),
    speedRadios: document.querySelectorAll('input[name="speed"]'),
    btnSave: document.getElementById("btnSave"),
    btnReload: document.getElementById("btnReload"),
    testInput: document.getElementById("testInput"),
    btnClearTest: document.getElementById("btnClearTest"),
    btnFactoryReset: document.getElementById("btnFactoryReset"),
    btnBootloader: document.getElementById("btnBootloader"),
    commLog: document.getElementById("commLog"),
    btnClearLog: document.getElementById("btnClearLog"),
    toast: document.getElementById("toast"),
  };

  // -------------------------------------------------------------------------
  // State
  // -------------------------------------------------------------------------
  let hidDevice = null;
  let pendingResolver = null;
  let busy = false;
  let toastTimer = null;

  // -------------------------------------------------------------------------
  // Miniature Sleeve Color Switcher
  // -------------------------------------------------------------------------
  function applySleeveColor(btn) {
    if (!btn || !el.svgSleeveBody || !el.svgCapBody) return;
    el.svgSleeveBody.setAttribute("fill", btn.dataset.sleeve);
    el.svgCapBody.setAttribute("fill", btn.dataset.sleeve);
    el.colorDots.forEach((d) => d.classList.toggle("active", d === btn));
    try {
      localStorage.setItem("keystick_sleeve_color", btn.dataset.sleeve);
    } catch (_) {}
  }

  el.colorDots.forEach((btn) => {
    btn.addEventListener("click", () => applySleeveColor(btn));
  });

  try {
    const saved = localStorage.getItem("keystick_sleeve_color");
    if (saved) {
      const match = Array.from(el.colorDots).find((b) => b.dataset.sleeve === saved);
      if (match) applySleeveColor(match);
    }
  } catch (_) {}

  // -------------------------------------------------------------------------
  // Utilities
  // -------------------------------------------------------------------------
  function flashLed(ms = 220) {
    el.headerLed.classList.add("active");
    setTimeout(() => el.headerLed.classList.remove("active"), ms);
  }

  function showToast(msg, type = "ok") {
    el.toast.textContent = msg;
    el.toast.className = `toast show ${type}`;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.toast.classList.remove("show"), 2800);
  }

  function appendLog(dir, bytes) {
    const now = new Date().toTimeString().slice(0, 8);
    const preview = Array.from(bytes.slice(0, 12))
      .map((b) => b.toString(16).padStart(2, "0").toUpperCase())
      .join(" ");
    const line = `[${now}] ${dir}: ${preview} ...`;
    if (el.commLog.textContent === "待機中...") {
      el.commLog.textContent = line;
    } else {
      el.commLog.textContent += "\n" + line;
    }
    el.commLog.scrollTop = el.commLog.scrollHeight;
  }

  function bytesToAscii(u8) {
    let s = "";
    for (let i = 0; i < u8.length; i++) {
      s += String.fromCharCode(u8[i]);
    }
    return s;
  }

  function normalizeText(str) {
    return str.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  }

  function validateAscii(raw) {
    const str = normalizeText(raw);
    const bad = [];
    const bytes = [];
    for (const ch of str) {
      const code = ch.codePointAt(0);
      if ((code >= 0x20 && code <= 0x7e) || code === 0x0a || code === 0x09) {
        bytes.push(code);
      } else if (!bad.includes(ch)) {
        bad.push(ch);
      }
    }
    return { valid: bad.length === 0, bytes: new Uint8Array(bytes), badChars: bad };
  }

  // -------------------------------------------------------------------------
  // Low-Level WebHID 64-byte Transaction
  // -------------------------------------------------------------------------
  function onInputReport(event) {
    const u8 = new Uint8Array(event.data.buffer, event.data.byteOffset, event.data.byteLength);
    appendLog("RX", u8);
    if (pendingResolver) {
      const resolve = pendingResolver;
      pendingResolver = null;
      resolve(u8);
    }
  }

  async function sendCommand(payload) {
    const tx = new Uint8Array(REPORT_SIZE);
    tx.set(payload.slice(0, REPORT_SIZE));
    appendLog("TX", tx);
    flashLed(140);

    if (!hidDevice || !hidDevice.opened) {
      throw new Error("デバイスが接続されていません");
    }

    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        if (pendingResolver) {
          pendingResolver = null;
          reject(new Error("デバイスからの応答がタイムアウトしました"));
        }
      }, 2500);

      pendingResolver = (rx) => {
        clearTimeout(timer);
        if (rx[0] !== tx[0]) {
          reject(new Error(`応答コマンド不一致 (期待: 0x${tx[0].toString(16)}, 受信: 0x${rx[0].toString(16)})`));
          return;
        }
        resolve(rx);
      };

      hidDevice.sendReport(0, tx).catch((err) => {
        clearTimeout(timer);
        pendingResolver = null;
        reject(err);
      });
    });
  }

  // -------------------------------------------------------------------------
  // High-Level Device Operations
  // -------------------------------------------------------------------------
  async function readDeviceConfig() {
    const info = await sendCommand([CMD_GET_INFO]);
    if (info[1] !== STATUS_OK) {
      throw new Error(`情報取得エラー (status=${info[1]})`);
    }
    el.fwBadge.textContent = `FW v${info[2]}.${info[3]}`;
    el.fwBadge.hidden = false;

    const df = new Uint8Array(DF_SIZE);
    for (let offset = 0; offset < DF_SIZE; offset += MAX_CHUNK_BYTES) {
      const reqLen = Math.min(MAX_CHUNK_BYTES, DF_SIZE - offset);
      const rx = await sendCommand([CMD_READ_CHUNK, offset, reqLen]);
      if (rx[1] !== STATUS_OK) {
        throw new Error(`読み出しエラー (offset=${offset}, status=${rx[1]})`);
      }
      const actual = rx[3];
      for (let i = 0; i < actual && offset + i < DF_SIZE; i++) {
        df[offset + i] = rx[4 + i];
      }
    }

    const flags = df[DF_OFF_FLAGS] & 0x03;
    const layoutBit = flags & 0x01;
    const speedBit = flags & 0x02;
    const len1 = Math.min(df[DF_OFF_LEN1], MAX_POOL_BYTES);
    const len2 = Math.min(df[DF_OFF_LEN2], MAX_POOL_BYTES - len1);

    el.slot1Input.value = bytesToAscii(df.slice(DF_OFF_POOL, DF_OFF_POOL + len1));
    el.slot2Input.value = bytesToAscii(df.slice(DF_OFF_POOL + len1, DF_OFF_POOL + len1 + len2));

    el.layoutRadios.forEach((r) => {
      r.checked = Number(r.value) === layoutBit;
    });
    el.speedRadios.forEach((r) => {
      r.checked = Number(r.value) === speedBit;
    });

    updateValidationUI();
  }

  async function saveDeviceConfig() {
    const v1 = validateAscii(el.slot1Input.value);
    const v2 = validateAscii(el.slot2Input.value);
    const total = v1.bytes.length + v2.bytes.length;
    if (!v1.valid || !v2.valid || total > MAX_POOL_BYTES) {
      showToast("入力内容を確認してください", "err");
      return;
    }

    const layoutRadio = document.querySelector('input[name="layout"]:checked');
    const speedRadio = document.querySelector('input[name="speed"]:checked');
    const flags =
      ((layoutRadio ? Number(layoutRadio.value) : 0) & 0x01) |
      ((speedRadio ? Number(speedRadio.value) : 0) & 0x02);

    const pool = new Uint8Array(total);
    pool.set(v1.bytes, 0);
    pool.set(v2.bytes, v1.bytes.length);

    for (let offset = 0; offset < total; offset += MAX_CHUNK_BYTES) {
      const chunkLen = Math.min(MAX_CHUNK_BYTES, total - offset);
      const pkt = new Uint8Array(3 + chunkLen);
      pkt[0] = CMD_WRITE_CHUNK;
      pkt[1] = offset;
      pkt[2] = chunkLen;
      pkt.set(pool.slice(offset, offset + chunkLen), 3);

      const rx = await sendCommand(pkt);
      if (rx[1] !== STATUS_OK) {
        throw new Error(`チャンク送信エラー (offset=${offset}, status=${rx[1]})`);
      }
    }

    const commitRx = await sendCommand([CMD_WRITE_COMMIT, flags, v1.bytes.length, v2.bytes.length]);
    if (commitRx[1] !== STATUS_OK) {
      throw new Error(`DataFlash 書き込みエラー (status=${commitRx[1]})`);
    }

    flashLed(450);
    showToast("デバイスに保存しました", "ok");
  }

  // -------------------------------------------------------------------------
  // UI State & Validation
  // -------------------------------------------------------------------------
  function isConnected() {
    return Boolean(hidDevice && hidDevice.opened);
  }

  function setConnectedUI(connected, label = "", sub = "") {
    el.btnConnect.hidden = connected;
    el.btnDisconnect.hidden = !connected;

    el.statusDot.className = "status-dot" + (connected ? " connected" : "");
    el.statusText.textContent = connected ? label : "未接続";
    el.statusSub.textContent = connected ? sub : "USB ポートに挿して接続してください";

    if (!connected) {
      el.fwBadge.hidden = true;
    }

    el.editorSection.setAttribute("aria-disabled", String(!connected));
    el.slot1Input.disabled = !connected;
    el.slot2Input.disabled = !connected;
    el.layoutRadios.forEach((r) => (r.disabled = !connected));
    el.speedRadios.forEach((r) => (r.disabled = !connected));
    el.btnReload.disabled = !connected;
    el.btnFactoryReset.disabled = !connected;
    el.btnBootloader.disabled = !connected;

    updateValidationUI();
  }

  function updateValidationUI() {
    const v1 = validateAscii(el.slot1Input.value);
    const v2 = validateAscii(el.slot2Input.value);
    const len1 = v1.bytes.length;
    const len2 = v2.bytes.length;
    const total = len1 + len2;
    const remain = MAX_POOL_BYTES - total;
    const over = total > MAX_POOL_BYTES;

    el.slot1Bytes.textContent = String(len1);
    el.slot2Bytes.textContent = String(len2);
    el.totalByteBadge.textContent = `${total} / ${MAX_POOL_BYTES} B`;
    el.totalByteBadge.className = "byte-badge" + (over ? " over" : total > 100 ? " warn" : "");
    el.remainBytes.textContent = over ? `${-remain} B 超過` : `残り ${remain} B`;

    const pct1 = Math.min(100, (len1 / MAX_POOL_BYTES) * 100);
    const pct2 = Math.min(100 - pct1, (len2 / MAX_POOL_BYTES) * 100);
    el.meterSlot1.style.width = `${pct1}%`;
    el.meterSlot2.style.width = `${pct2}%`;
    el.meterSlot1.classList.toggle("over", over);
    el.meterSlot2.classList.toggle("over", over);

    el.slot1Input.classList.toggle("invalid", !v1.valid);
    if (!v1.valid) {
      el.slot1Error.textContent = `半角ASCII以外の文字が含まれています: ${v1.badChars.map((c) => `「${c}」`).join(" ")}`;
      el.slot1Error.hidden = false;
    } else {
      el.slot1Error.hidden = true;
    }

    el.slot2Input.classList.toggle("invalid", !v2.valid);
    if (!v2.valid) {
      el.slot2Error.textContent = `半角ASCII以外の文字が含まれています: ${v2.badChars.map((c) => `「${c}」`).join(" ")}`;
      el.slot2Error.hidden = false;
    } else {
      el.slot2Error.hidden = true;
    }

    el.btnSave.disabled = !isConnected() || busy || !v1.valid || !v2.valid || over;
  }

  async function withBusy(fn) {
    if (busy) return;
    busy = true;
    updateValidationUI();
    try {
      await fn();
    } catch (err) {
      console.error(err);
      showToast(err.message || String(err), "err");
    } finally {
      busy = false;
      updateValidationUI();
    }
  }

  // -------------------------------------------------------------------------
  // Event Handlers
  // -------------------------------------------------------------------------
  el.btnConnect.addEventListener("click", () =>
    withBusy(async () => {
      if (!("hid" in navigator)) {
        showToast("PC版 Chrome / Edge で開いてください", "err");
        return;
      }
      const devices = await navigator.hid.requestDevice({
        filters: [{ vendorId: USB_VID, productId: USB_PID, usagePage: USAGE_PAGE, usage: USAGE_ID }],
      });
      if (!devices.length) return;

      hidDevice = devices[0];
      if (!hidDevice.opened) {
        await hidDevice.open();
      }
      hidDevice.addEventListener("inputreport", onInputReport);
      setConnectedUI(
        true,
        `${hidDevice.productName || "1% Key Stick"} に接続済み`,
        `VID: 0x${USB_VID.toString(16).toUpperCase()} / PID: 0x${USB_PID.toString(16).toUpperCase()}`
      );
      await readDeviceConfig();
      showToast("デバイス設定を読み込みました", "ok");
    })
  );

  async function disconnect() {
    if (hidDevice) {
      hidDevice.removeEventListener("inputreport", onInputReport);
      if (hidDevice.opened) {
        try {
          await hidDevice.close();
        } catch (_) {}
      }
      hidDevice = null;
    }
    pendingResolver = null;
    setConnectedUI(false);
  }

  el.btnDisconnect.addEventListener("click", () =>
    withBusy(async () => {
      await disconnect();
      showToast("切断しました", "ok");
    })
  );

  el.btnSave.addEventListener("click", () => withBusy(saveDeviceConfig));

  el.btnReload.addEventListener("click", () =>
    withBusy(async () => {
      await readDeviceConfig();
      showToast("デバイスから再読み込みしました", "ok");
    })
  );

  el.btnFactoryReset.addEventListener("click", () =>
    withBusy(async () => {
      if (!confirm("登録内容を工場出荷初期値にリセットしますか？")) return;
      const rx = await sendCommand([CMD_FACTORY_RESET, 0xa5, 0x5a]);
      if (rx[1] !== STATUS_OK) {
        throw new Error(`リセット失敗 (status=${rx[1]})`);
      }
      await readDeviceConfig();
      showToast("工場出荷初期値にリセットしました", "ok");
    })
  );

  el.btnBootloader.addEventListener("click", () =>
    withBusy(async () => {
      if (!confirm("デバイスを CH552 ブートローダ（ファーム書込み）モードへ移行しますか？")) return;
      const rx = await sendCommand([CMD_BOOTLOADER, 0xb0, 0x07]);
      if (rx[1] !== STATUS_OK) {
        throw new Error(`移行失敗 (status=${rx[1]})`);
      }
      await disconnect();
      showToast("ブートローダモードへ移行しました", "ok");
    })
  );

  el.slot1Input.addEventListener("input", updateValidationUI);
  el.slot2Input.addEventListener("input", updateValidationUI);
  el.btnClearTest.addEventListener("click", () => {
    el.testInput.value = "";
    el.testInput.focus();
  });
  el.btnClearLog.addEventListener("click", () => {
    el.commLog.textContent = "待機中...";
  });

  if ("hid" in navigator) {
    navigator.hid.addEventListener("disconnect", (ev) => {
      if (hidDevice && ev.device === hidDevice) {
        disconnect();
        showToast("デバイスが取り外されました", "err");
      }
    });
  } else {
    el.unsupportedBanner.hidden = false;
    el.btnConnect.disabled = true;
    el.statusSub.textContent = "PC版 Chrome / Edge で開くとデバイスを接続できます";
  }

  setConnectedUI(false);
})();
