# 1% Key Stick 製品仕様書

**製品名：** 1% Key Stick（1キーUSBハンコ型 電子名刺マクロキー）  
**版数：** v1.0（確定仕様）

---

## 1. プロジェクト概要・目的

### 1.1 コンセプト
名刺代わりに配布できる、超小型・超低コストの **1ボタン USB Type-A 直挿しマクロキー**。  
100%フルサイズキーボードの約1%（1キー）になぞらえた、ハンコのようにサッと挿して押すだけの電子名刺兼ショートカットデバイス。

### 1.2 想定利用フロー
1. **配布（初期状態）：** 制作者の名刺情報（Slot 1）と専用WebHID設定サイトURL（Slot 2）を書き込んだ状態で配布する。
2. **カスタマイズ：** 受け取った人は PC（Chrome / Edge）で専用WebHID設定サイトを開き、自分のメールアドレス・ローマ字姓名・SNS/ポートフォリオURL等に自由に書き換える。
3. **日常利用：** 筆箱やポーチに入れて持ち歩き、フォーム入力時などに PC（またはスマホ＋OTG変換）へ挿してボタンを押すだけで登録文字列を自動入力する。

### 1.3 目標コスト
* **目標原価：** 材料費 約 80〜120 円 / 個（大量配布可能な価格帯）

### 1.4 スコープ外（不採用とした項目）
* 複数ボタン構成（3キー等）、Cherry MX 互換スイッチ
* 複数 LED、WS2812 等のフルカラー LED
* JLCPCB PCBA（外注実装）、板厚 2.0mm 指定、両面リバーシブル USB 端子、ENIG（金メッキ）
* ボタン電池内蔵キャップ、3V 駆動、ディープスリープ制御
* 未使用ピンの拡張用スルーホール（TH）

---

## 2. ハードウェア・PCB仕様

JLCPCB への生基板発注＋自作リフロー実装を前提とする。

### 2.1 基板製造パラメータ
| 項目 | 仕様 |
| :--- | :--- |
| 層数 | 2層基板 |
| 板厚 | **1.6mm**（JLCPCB 最安標準厚） |
| 表面処理 | **LeadFree HASL**（鉛フリー半田レベラー） |
| 基板幅 | **12.0mm**（USB-A 端子幅と同一のストレート直角長方形） |
| 突出長 / 全長 | **突出長 36.0mm**（USB端子部 12.0mm を含む **全長 48.0mm**） |
| 外形処理 | 四隅直角（外周銅箔クリアランス `>= 0.5mm`、Top面 `Y=0` に挿入目安シルク線） |
| パネル面付け | 100×100mm 枠内に **7列 × 2段 = 14個（パネル外形 `96.0×98.0mm`、溝 `2.0mm`）** で **尻合わせマウスバイト面付け**（JLCPCB の幅15mm未満 V-Cut 追加料金を回避。上段0°・下段180°とし、タブは本体側 `v=6..10mm / 26..30mm` およびお尻中央 `u=4..8mm` のみ配置。USB端子3辺は完全ルーター仕上げ・バリゼロ） |

### 2.2 実装・レイアウト方針
* **Top面（`F.Cu`）片面 SMD 実装のみ：** 手はんだ部品ゼロ。0.2mm ノズル 3D プリントステンシル＋ホットプレートで一括リフローする。
* **Bottom面（`B.Cu`）完全フラット：** 部品・露出パッド・貫通 TH を一切配置しない。本体部（`Y ≤ 0`）のみソルダーマスク下に均一な GND ベタ（Copper Pour）を敷き、USB 舌部裏（`Y > 0`）は銅箔・ビア禁止（Keepout）とする。裏面全面を名刺デザイン（製品名・制作者名・SNS/連絡先・設定サイト URL / QR コード・簡易使い方ガイド等）のシルク印刷スペースとする。

### 2.3 USB Type-A 基板エッジ端子（`J1`）仕様
* **配置面：** Top面（`F.Cu`）のみの片面端子（一般的なノートPCの USB-A メスポートは内部プラスチック舌が上・金属接点が下向きのため、スイッチ・LED と同じ Top 面に配置）。
* **ピン配列：** Top 面を上・USB 先端を奥（上）に向けた状態で、**左から順に `1: VBUS`, `2: D-`, `3: D+`, `4: GND`**。
* **寸法目安：** 標準 USB-A 幅 `12.0mm` 内に 4 パッド配置、挿入長 約 `12mm`（パッド長 約 `7〜8mm`、先端面取り / セットバック 約 `0.5mm`）。
* **配線上の重要事項：** `D+`（`P3.6`）および `D-`（`P3.7`）ラインには **直列抵抗（22Ω 等）を入れないこと**。
* **1.6mm 厚の隙間対策（約 0.4mm 補填）：** 基板単体でも端子のハンダ盛り等で試用可能だが、標準運用としては USB 舌部の裏面（`B.Cu` 側）に PETG 製 0.4mm スペーサー（保護スリーブ一体、または 0.4mm 厚当て板／耐熱テープ）を添えて約 2.0mm 厚とする。

---

## 3. 部品表（BOM）・ピン割り当て・ネットリスト

### 3.1 確定 BOM（実装部品 8 点＋基板パターン 2 点）
受動部品および LED は手直し・ステンシル印刷のしやすさから `0805` サイズを基本とする。

| Ref | 種別 | 部品名 | パッケージ / 仕様 | 数量 | 役割・備考 |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **U1** | 実装 | WCH **CH552G** | SOP-16 (1.27mmピッチ) | 1 | AliExpress 調達。クリスタルレス、USB内蔵、128B DataFlash |
| **SW1** | 実装 | SMD タクトスイッチ（キャップ別売） | 6×6×7.3mm 4pin SMT（ピッチ `4.5mm` / 足幅 `9.3±0.3mm` / 先端 `2.4×2.4×1.8mm` 角軸、`C273530` 互換） | 1 | 本体のみ安価調達し、薄型キャップは 3D プリント製作 |
| **D1** | 実装 | 単色 SMD LED（赤色） | SMD 0805 (`Vf ≈ 1.8〜2.0V`) | 1 | 入手性・コスト重視で赤色を採用 |
| **R1** | 実装 | LED 電流制限抵抗 | SMD 0805 (`1kΩ` 目安 / 明るめなら `470Ω`) | 1 | 5V駆動・赤色LEDで `1kΩ` ≒ 約3mA（眩しすぎず視認性良好） |
| **C1** | 実装 | デカップリングコンデンサ | SMD 0805 (`0.1µF`) | 1 | `VCC`–`GND` 間（`U1` 至近） |
| **C2** | 実装 | LDO 用コンデンサ | SMD 0805 (`0.1µF`) | 1 | `V33`–`GND` 間（`U1` 至近） |
| **C3** | 実装 | 電源安定化コンデンサ（推奨） | SMD 0805 (`4.7µF`) | 1 | `VCC`–`GND` 間 |
| **R4** | 実装 | Boot 用プルアップ抵抗 | SMD 0805 (`1kΩ`) | 1 | `V33` ⇔ `JP1`（`R1` と共通化。PC側15kΩプルダウン対抗で `3.09V` 確保） |
| **J1** | 基板 | USB-A Male Edge | 基板エッジ端子（Top面のみ 4pin） | 1 | `1:VBUS, 2:D-, 3:D+, 4:GND` |
| **JP1** | 基板 | Boot テストパッド | 2pin パッド / ソルダジャンパ | 1 | ピンセット等でショートし強制 Boot 起動 |

### 3.2 CH552G（SOP-16）ピン割り当て

| Pin | 機能名 | ネット名 | 接続・備考 |
| :---: | :--- | :--- | :--- |
| 1 | `P3.2` | NC | 未接続（TH 穴も開けない） |
| 2 | `P1.4` | NC | 未接続 |
| 3 | `P1.5` | NC | 未接続 |
| **4** | **`P1.6`** | **`LED1_K`** | `D1(K←A)` – `R1` – `VCC`（アクティブ LOW 点灯） |
| **5** | **`P1.7`** | **`KEY1`** | `SW1` 経由 `GND`（内部プルアップ有効、押下で LOW） |
| 6 | `RST` | NC | 未接続（内部プルダウンあり） |
| 7 | `P3.1` | NC | 未接続 |
| 8 | `P3.0` | NC | 未接続 |
| 9 | `P1.1` | NC | 未接続 |
| 10 | `P3.3` | NC | 未接続 |
| 11 | `P3.4` | NC | 未接続 |
| **12** | **`P3.6/UDP`** | **`USB_DP`** | `J1 D+` 直結 ＋ `JP1` 経由 `R4` – `V33` |
| **13** | **`P3.7/UDM`** | **`USB_DM`** | `J1 D-` 直結 |
| **14** | **`GND`** | **`GND`** | `J1 GND`, `C1`, `C2`, `C3`, `SW1` |
| **15** | **`VCC`** | **`VCC`** | `J1 VBUS` (5V), `C1`, `C3`, `R1` |
| **16** | **`V33`** | **`V33`** | `C2` – `GND`, `R4` 接続（※**`VCC` と絶対に直結しないこと**） |

### 3.3 確定 KiCad ネットリスト（`.net` 雛形）
> ※ `SW1` および `J1` のフットプリント名は、実際の KiCad ライブラリ・購入スイッチに合わせて差し替えること。

```lisp
(export (version "E")
  (design
    (source "1pct_key_stick.kicad_sch")
    (date "2026-12-10")
    (tool "Final Spec Netlist"))
  (components
    (comp (ref "U1")
      (value "CH552G")
      (footprint "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"))
    (comp (ref "J1")
      (value "USB_A_Edge_Top")
      (footprint "Connector_USB:USB_A_PCB_Edge_Male_TopOnly"))
    (comp (ref "C1")
      (value "0.1uF")
      (footprint "Capacitor_SMD:C_0805_2012Metric"))
    (comp (ref "C2")
      (value "0.1uF")
      (footprint "Capacitor_SMD:C_0805_2012Metric"))
    (comp (ref "C3")
      (value "4.7uF")
      (footprint "Capacitor_SMD:C_0805_2012Metric"))
    (comp (ref "SW1")
      (value "SW_Tactile_SMD_Cap")
      (footprint "Button_Switch_SMD:SW_SPST_PTS645"))
    (comp (ref "D1")
      (value "LED_Red")
      (footprint "LED_SMD:LED_0805_2012Metric"))
    (comp (ref "R1")
      (value "1k")
      (footprint "Resistor_SMD:R_0805_2012Metric"))
    (comp (ref "R4")
      (value "1k")
      (footprint "Resistor_SMD:R_0805_2012Metric"))
    (comp (ref "JP1")
      (value "BOOT_PAD")
      (footprint "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm")))
  (nets
    (net (code "1") (name "VCC")
      (node (ref "J1") (pin "1") (pinfunction "VBUS"))
      (node (ref "U1") (pin "15") (pinfunction "VCC"))
      (node (ref "C1") (pin "1"))
      (node (ref "C3") (pin "1"))
      (node (ref "R1") (pin "1")))
    (net (code "2") (name "V33")
      (node (ref "U1") (pin "16") (pinfunction "V33"))
      (node (ref "C2") (pin "1"))
      (node (ref "R4") (pin "1")))
    (net (code "3") (name "GND")
      (node (ref "J1") (pin "4") (pinfunction "GND"))
      (node (ref "U1") (pin "14") (pinfunction "GND"))
      (node (ref "C1") (pin "2"))
      (node (ref "C2") (pin "2"))
      (node (ref "C3") (pin "2"))
      (node (ref "SW1") (pin "2")))
    (net (code "4") (name "USB_DP")
      (node (ref "J1") (pin "3") (pinfunction "D+"))
      (node (ref "U1") (pin "12") (pinfunction "P3.6/UDP"))
      (node (ref "JP1") (pin "2")))
    (net (code "5") (name "USB_DM")
      (node (ref "J1") (pin "2") (pinfunction "D-"))
      (node (ref "U1") (pin "13") (pinfunction "P3.7/UDM")))
    (net (code "6") (name "BOOT_PU")
      (node (ref "R4") (pin "2"))
      (node (ref "JP1") (pin "1")))
    (net (code "7") (name "KEY1")
      (node (ref "U1") (pin "5") (pinfunction "P1.7"))
      (node (ref "SW1") (pin "1")))
    (net (code "8") (name "LED1_A")
      (node (ref "R1") (pin "2"))
      (node (ref "D1") (pin "2") (pinfunction "A")))
    (net (code "9") (name "LED1_K")
      (node (ref "D1") (pin "1") (pinfunction "K"))
      (node (ref "U1") (pin "4") (pinfunction "P1.6")))
    (net (code "10") (name "unconnected-(U1-P3.2-Pad1)")
      (node (ref "U1") (pin "1") (pinfunction "P3.2")))
    (net (code "11") (name "unconnected-(U1-P1.4-Pad2)")
      (node (ref "U1") (pin "2") (pinfunction "P1.4")))
    (net (code "12") (name "unconnected-(U1-P1.5-Pad3)")
      (node (ref "U1") (pin "3") (pinfunction "P1.5")))
    (net (code "13") (name "unconnected-(U1-RST-Pad6)")
      (node (ref "U1") (pin "6") (pinfunction "RST")))
    (net (code "14") (name "unconnected-(U1-P3.1-Pad7)")
      (node (ref "U1") (pin "7") (pinfunction "P3.1")))
    (net (code "15") (name "unconnected-(U1-P3.0-Pad8)")
      (node (ref "U1") (pin "8") (pinfunction "P3.0")))
    (net (code "16") (name "unconnected-(U1-P1.1-Pad9)")
      (node (ref "U1") (pin "9") (pinfunction "P1.1")))
    (net (code "17") (name "unconnected-(U1-P3.3-Pad10)")
      (node (ref "U1") (pin "10") (pinfunction "P3.3")))
    (net (code "18") (name "unconnected-(U1-P3.4-Pad11)")
      (node (ref "U1") (pin "11") (pinfunction "P3.4")))))
```

---

## 4. ファームウェア仕様

開発環境は `ch55xduino` または SDCC を想定。

### 4.1 USB デバイス構成（USB Composite HID）
* **Product String：** `1% Key Stick`（想定）
* **Interface 0（Keyboard）：** 標準 USB HID キーボード（Boot Protocol 対応推奨。Windows / macOS / Linux / Android / iOS でドライバレス動作）。
* **Interface 1（WebHID）：** Vendor-defined HID インターフェース（Usage Page `0xFF00`、Usage `0x01`、64 バイト固定長レポート）。

### 4.2 スイッチ入力仕様（`SW1` / `P1.7`）
* **デバウンス処理：** 約 15〜20ms のチャタリング除去。
* **短押し / 長押し判定：**
  * **短押し（Slot 1）：** 通常のクリック（離した瞬間、または Slot 2 が空なら押した瞬間に即発火）でメインテキストを送出。
  * **長押し（Slot 2）：** 約 0.7〜0.8 秒ホールドで長押し成立とし、サブテキストを送出（Slot 2 が空の場合は短押しと同様に Slot 1 を送出）。
  * 長押しによる連続キーリピートは行わない。
* **文字・キーボード配列変換：**
  * DataFlash の配列フラグ（`0: JIS` / `1: US`）に応じ、ASCII 印字可能文字（`0x20〜0x7E`）および `\n`（Enter）を正しい HID キーコード＋Shift モディファイアへ変換して送信する。
  * JIS / US 配列で異なる記号（`@`, `_`, `:`, `-`, `+`, `=`, `&`, `(`, `)`, `"`, `'`, `/`, `\`, `~` 等）を正確にマッピングする。
  * スマホや一部入力欄での取りこぼし防止のため、各キー Press / Release 間に微小ウェイト（例：8〜15ms）を挿入する。

### 4.3 LED（`D1` / `P1.6`）動作仕様
| 状態 / イベント | LED 動作 |
| :--- | :--- |
| USB Enumerate 完了時 | 1〜2 回短く点滅（正常認識サイン） |
| 短押し・テキスト送信中 | 点灯（または送信に合わせて点滅） |
| 長押ししきい値（約 0.7〜0.8 秒）到達時 | 「パチッ」と合図点滅（長押し成立通知） |
| WebHID DataFlash 読み書き時 | アクセスランプとして高速点滅 |
| 待機時 | 消灯 |

### 4.4 ブートローダ復帰機能
* **ハードウェア：** `JP1` をショートしながら USB 接続（初回書込み・緊急復旧用）。
* **ソフトウェア：** 以下のいずれかで CH552 内蔵 USB ブートローダ（`0x3800`）へジャンプし、外装を付けたままでもファーム更新可能とする。
  1. **`SW1` を押し続けながら USB 接続**
  2. WebHID 経由の専用ブートローダ移行コマンド受信

---

## 5. DataFlash（128 バイト）メモリマップ仕様

| Offset | サイズ | 項目 | 仕様・備考 |
| :--- | :---: | :--- | :--- |
| `0x00` | 1B | **Magic Byte 1** | `0x5A` |
| `0x01` | 1B | **Magic Byte 2 / Version** | `0x01` |
| `0x02` | 1B | **Config Flags** | Bit 0: `0 = JIS` / `1 = US`、Bit 1: `0 = 低速（タイプライター風 195ms/文字＋LED同期点滅）` / `1 = 高速（20ms/文字）`（他ビット予約 `0`） |
| `0x03` | 1B | **Slot 1 長さ `len1`** | 短押しテキスト長（`0〜123`） |
| `0x04` | 1B | **Slot 2 長さ `len2`** | 長押しテキスト長（`0〜123`） |
| `0x05〜0x7F` | **123B** | **2 スロット共有テキストプール** | `Slot1(len1)` + `Slot2(len2)`（制約: `len1 + len2 <= 123`） |

* **工場出荷初期値（Magic 不一致時）：** ファーム内に埋め込んだ制作者の初期データ（Slot 1＝制作者の連絡先・名刺情報、Slot 2＝専用 WebHID 設定サイト URL）をロードし、DataFlash へ初期書き出しする。

---

## 6. 専用 WebHID 設定サイト仕様

### 6.1 公開形態・対応環境
* **公開形態：** GitHub Pages 等の HTTPS 静的サイト（HTML / CSS / Vanilla JS 推奨）。
* **対応環境：** 設定変更は **PC 版 Chrome / Edge** 専用。非対応ブラウザ（スマホブラウザ・Safari 等）で開いた場合は案内メッセージとともに「入力機能自体はスマホでも使えます」という補足を表示する。

### 6.2 WebHID 通信方式
64 バイト固定長レポートを用いたチャンク送受信プロトコルを実装する。
* `CMD_READ_CHUNK`：DataFlash 内容のチャンク読み出し
* `CMD_WRITE_COMMIT`：設定・テキストのチャンク書き込みおよび確定コミット
* （任意）工場出荷初期値リセットコマンド
* （任意）ブートローダ移行コマンド

### 6.3 UI 要素
1. **「デバイスを接続」ボタン**
2. **Slot 1（短押し）入力欄 ＋ Slot 2（長押し・任意）入力欄**（ASCII＋`\n` バリデーション、非 ASCII 文字入力時の警告表示）
3. **リアルタイム合計バイト数カウンター**（`合計 XX / 123 bytes`、超過時は保存不可）
4. **キーボード配列選択ラジオボタン**（`JIS配列` / `US配列・スマホ向け`）
5. **「デバイスに保存」ボタン**（保存完了通知）
6. **テスト入力欄**（保存直後に `SW1` を押して出力を即座に試せるテキストエリア）

---

## 7. メカ・3D プリント仕様（PETG・任意 / 製造治具）

1. **タクトスイッチ用 薄型キャップ（×1）：** `6×6×7.3mm` SMT スイッチの **`2.4×2.4×1.8mm` 角軸** に嵌合する押しボタンキャップ（3D プリント製作）。
2. **シンプル保護スリーブ ＋ 0.4mm 当て板（任意）：** 1.6mm 基板の USB 端子裏面に 0.4mm 厚の当て板を添えて約 2.0mm 厚にしつつ、スイッチ・LED 部が開口し裏面の名刺シルクを隠さない差し込み式スリーブ（または端子保護用の差し込みキャップ）。
3. **リフロー用 3D プリントステンシル（0.2mm ノズル用 / 分割後 1 枚単位）：**
   * 小型ホットプレート対応のため、分割後の単体基板（`12.0×48.0mm`）に上から被せる **1 枚用・上下逆さま印刷（鏡面スキージ面）** とする。
   * 厚み `0.20mm`（PETG・積層 `0.10mm × 2層`）、パッド開口部は実寸の 80〜85% 程度に縮小（USB 端子・Boot パッドは開口なし）。
   * ズレ防止として、**マウスバイト折り跡（左右 `v=6..10mm / 26..30mm`、お尻 `u=4..8mm`）を完全に避けた四隅 4 か所に L 字型の位置決め突起**（高さ `0.80mm` ＝積層 `0.10mm × 8層`、基板厚 `1.60mm ±10%` に対して確実な密着余裕を確保、お尻側コーナー `X方向 3.0mm × Y方向 4.5mm`、USB側コーナー `X方向 4.0mm × Y方向 8.0mm`）を設ける。

---

## 8. 今後の検討・詳細決定事項（実装フェーズで確定）
* USB VID / PID の選定（WebHID フィルタ用）および WebHID 64B パケットの詳細バイト定義
* 採用するタクトスイッチ（`SW1`）の具体型番・フットプリント確定
* 工場出荷時の初期テキスト（Slot 1 / Slot 2）および裏面名刺シルクのデザイン確定
* ファームウェア開発環境（`ch55xduino` / SDCC）および PCB 設計ツール（KiCad / EasyEDA Pro）の選定
