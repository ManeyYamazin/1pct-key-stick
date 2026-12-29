# 1% Key Stick — CH552G ファームウェア（`ch55xduino`）

## 1. Arduino IDE セットアップ手順（初回のみ）

1. Arduino IDE の **ファイル → 基本設定** を開き、「追加のボードマネージャのURL」に以下を追加：
   ```text
   https://raw.githubusercontent.com/DeqingSun/ch55xduino/ch55xduino/package_ch55xduino_mcs51_index.json
   ```
2. **ツール → ボード → ボードマネージャ** で `ch55xduino` を検索してインストール。
3. [keystick_fw.ino](keystick_fw.ino) を開き、**ツール** メニューを以下に設定：

| 項目 | 設定値 |
| :--- | :--- |
| **Board** | `CH552 Board` |
| **Clock Source** | `16 MHz (internal)`（または `24 MHz (internal)`） |
| **USB Settings** | **`USER CODE w/ 266B USB ram`**（※必須！） |
| **Upload Method** | `USB` |

---

## 2. 書き込み手順

### 初回書き込み（新品 CH552G / 緊急復旧）
1. 新品（空）の CH552G はそのまま PC の USB ポートへ挿すと自動でブートローダー（`VID 4348 / PID 55E0`）に入ります（書き込み済みチップの強制復旧時は `JP1` をショートしながら USB 接続。`R4 = 1kΩ` 推奨）。
2. Windows で初回認識時にドライバ未導入の場合は、[Zadig](https://zadig.akeo.ie/) で `4348:55E0` に **`WinUSB`**（または `libusbK`）を割り当てます。
3. Arduino IDE の **「マイコンボードに書き込む」** を実行。

### 2回目以降の更新（スリーブ装着のまま可能！）
* **先に書き込み待ち受けを開始した状態で、`SW1` ボタンを押したまま PC の USB ポートへ挿す**と、赤色 LED が 3 回点滅して自動で CH552 内蔵ブートローダ（`0x3800`）に入ります。
* または専用 WebHID サイトから「ブートローダー起動」（`CMD_BOOTLOADER`）を送信してもブートローダへ移行できます。

---

## 3. 動作仕様サマリ（FW v1.1）

* **ピン割り当て**：`P1.6 (Pin 4)` = `D1` 赤LED（Active LOW）、`P1.7 (Pin 5)` = `SW1`（`INPUT_PULLUP`）
* **USB 構成（Composite HID）**：
  * `VID = 0x1209` / `PID = 0x5521`（開発用プレースホルダ）
  * **Interface 0**：Boot Keyboard（EP1 IN / 8B、Win/Mac/Linux/Android/iOS ドライバレス）
  * **Interface 1**：Vendor WebHID（Usage Page `0xFF00` / Usage `0x01` / EP2 IN+OUT 64B / Report ID なし）
* **入力動作**：
  * **短押し**：Slot 1 テキストを送出（Slot 2 が空なら押した瞬間に即発火）
  * **長押し（0.75秒）**：合図点滅後に Slot 2 テキストを送出（リピートなし）
  * **配列・スピード設定（DataFlash `flags`）**：
    * `Bit 0`：キーボード配列（`0 = JIS` / `1 = US`、ASCII 全95文字＋`\n`/`\t` 対応）
    * `Bit 1`：入力スピード（`0 = 低速タイプライター風 195ms/文字＋LED同期点滅（標準）` / `1 = 高速 20ms/文字＋入力中LED点灯`）

---

## 4. WebHID 64バイト通信プロトコル定義（設定サイトと共有）

すべての送受信は **64バイト固定長（`reportId = 0`）**。

| CMD | 名前 | Host → Device (`sendReport`) | Device → Host (`inputreport`) |
| :---: | :--- | :--- | :--- |
| `0x01` | `CMD_GET_INFO` | `[0x01]` | `[0x01, status, verMaj, verMin, flags, len1, len2, maxPool(123)]` |
| `0x02` | `CMD_READ_CHUNK` | `[0x02, offset(0..127), len(1..60)]` | `[0x02, status, offset, actualLen, data...]` |
| `0x03` | `CMD_WRITE_CHUNK` | `[0x03, poolOffset(0..122), len(1..60), data...]` | `[0x03, status, poolOffset, len]` |
| `0x04` | `CMD_WRITE_COMMIT` | `[0x04, flags, len1, len2]` | `[0x04, status, flags, len1, len2]` |
| `0x05` | `CMD_FACTORY_RESET` | `[0x05, 0xA5, 0x5A]` | `[0x05, status]` |
| `0xF0` | `CMD_BOOTLOADER` | `[0xF0, 0xB0, 0x07]` | `[0xF0, status]`（送信後 100ms で `0x3800` へジャンプ） |

ステータスコード：`0x00 = OK`, `0x01 = 不明コマンド`, `0x02 = 長さエラー`, `0x03 = 確認キー不一致`
