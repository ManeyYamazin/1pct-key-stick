# 1% Key Stick

名刺代わりに配布できる、超小型・超低コストの **1ボタン USB Type-A 直挿し電子名刺マクロキー（通称：USBハンコ）**。  
100% フルサイズキーボードの約 1%（1キー）になぞらえ、PC やスマホ（＋OTG変換）へサッと挿して押すだけで登録文字列を自動入力します。

![1% Key Stick 8 Color Lineup](docs/images/product_lineup.jpg)

## 製品写真・動作デモ

| 表面（Top / スリーブ＆キャップ装着） | 裏面（Bottom / シルク専用窓） |
| :---: | :---: |
| ![Product Front](docs/images/product_front.jpg) | ![Product Back](docs/images/product_back.jpg) |

<p align="center">
  <img src="docs/images/demo_typing.gif" width="320" alt="1% Key Stick 動作デモ（タイプライター風自動入力＋LED同期点滅）" />
  <br />
  <sub>PC の USB ポートに挿してボタンを押すだけで、LED 点滅とともに登録文字列を自動入力</sub>
</p>

## 主な特徴

* **超低コスト設計**：WCH **CH552G**（クリスタルレス・USB内蔵・128B DataFlash）＋片面 SMD 全 6 種 8 点のミニマル構成（材料費 約 80〜120 円 / 個）
* **USB Type-A 直挿し生基板**：`12.0 × 48.0 mm` / `1.6 mm` 厚 / `LeadFree HASL`。裏面は部品・スルーホール一切なしの完全フラット名刺面（`1% Key Stick / REV.1.0`）
* **ドライバレス動作（Composite HID）**：
  * **Interface 0**：標準 Boot Keyboard（Windows / macOS / Linux / Android / iOS）
  * **Interface 1**：Vendor WebHID（`Usage Page 0xFF00 / Usage 0x01`、64B 固定長）
* **ブラウザから自由に書き換え**：専用 WebHID 設定サイト（[https://maneyyamazin.github.io/1pct-key-stick/](https://maneyyamazin.github.io/1pct-key-stick/) / PC 版 Chrome・Edge）で、Slot 1（短押し）・Slot 2（長押し 0.75秒）の合計 **123 bytes**、**JIS / US 配列**、および **入力スピード（低速タイプライター風・LED同期点滅 / 高速実用モード）** を自由に書き換え可能
* **DIY 3Dプリント周辺パーツ**：0.2mm ノズル用 1 枚単位リフローステンシル、クリームハンダ専用ヘラ、PETG 超薄型保護スリーブ（`0.40 mm` USB 当て板＆三角ストラップホール一体）、フルスカート型スイッチキャップまで一式を同梱

---

## リポジトリ構成

```text
.
├── README.md                    # 本ドキュメント
├── LICENSE                      # MIT License
├── .github/workflows/
│   └── deploy-pages.yml         # web/ を GitHub Pages へ自動デプロイ
├── docs/
│   ├── SPEC.md                  # 製品確定仕様書（回路・ピン配列・DataFlash・UI仕様）
│   ├── BOM_AliExpress.md        # 実装部品リスト（70台分調達メモ・SW1実測寸法）
│   └── images/                  # 実装マップ・README 用プレビュー画像
├── hardware/
│   ├── README.md                # JLCPCB 発注手順・パネル仕様
│   ├── releases/                # 発注用ガーバー ZIP（推奨: 7x2 マウスバイト版）
│   ├── gerber/                  # 展開済みガーバー（single / panel_7x2_mousebite / panel_8x2_vcut）
│   ├── previews/                # ガーバー検証レンダリング画像
│   └── scripts/                 # パネル化スクリプト（Python）
├── cad/
│   ├── README.md                # 3D プリントパーツ仕様・印刷設定
│   ├── stl/                     # ステンシル / ヘラ / 保護スリーブ / スイッチキャップ STL
│   ├── 3mf/                     # Bambu Studio プロジェクトファイル
│   ├── previews/                # 3D / 断面適合プレビュー
│   └── generate_cad.py          # パラメトリック STL 生成スクリプト
├── firmware/
│   └── keystick_fw/             # CH552G ファームウェア v1.1（Arduino IDE + ch55xduino）
│       ├── keystick_fw.ino
│       ├── README.md            # ビルド・書き込み手順・WebHID 64B プロトコル仕様
│       └── src/keystickUsb/     # Composite HID スタック & JIS/US キーマップ
└── web/                         # 専用 WebHID 設定サイト（GitHub Pages 公開対象）
    ├── .nojekyll
    ├── index.html
    ├── style.css
    └── app.js
```

---

## クイックスタート

1. **仕様・BOM を確認**：[docs/SPEC.md](docs/SPEC.md) / [docs/BOM_AliExpress.md](docs/BOM_AliExpress.md)
2. **基板を発注**：[hardware/README.md](hardware/README.md) の手順で `hardware/releases/1pct_Key_Stick_Panel_7x2_MouseBite_96x98mm.zip` を JLCPCB へ発注
3. **ステンシル・ケースを印刷＆実装**：[cad/README.md](cad/README.md) と [部品実装マップ](docs/images/assembly_guide.png) を参照してリフロー＆ケース装着
4. **ファームウェアを書き込み**：[firmware/keystick_fw/README.md](firmware/keystick_fw/README.md) の手順で Arduino IDE (`ch55xduino`) から書き込み
5. **WebHID 設定サイトを GitHub Pages で公開**：
   - `main` ブランチへ push 後、GitHub リポジトリの **Settings → Pages → Build and deployment → Source: `GitHub Actions`** を選択
   - `.github/workflows/deploy-pages.yml` が自動で `web/` をデプロイし、`https://<username>.github.io/<repo>/` で公開されます（初回のみ Actions タブから手動実行または `web/` の更新 push で反映）

---

## 部品実装マップ（Top面）

![SMD Assembly Guide](docs/images/assembly_guide.png)

---

## ハードウェア・CAD プレビュー

![CAD Mechanical Fit Overview](docs/images/cad_fit_overlay.png)

| 表面（Top / 7×2 マウスバイトパネル） | 裏面（Bottom） |
| :---: | :---: |
| ![PCB Top](docs/images/pcb_mousebite_top.png) | ![PCB Bottom](docs/images/pcb_mousebite_bottom.png) |

## ライセンス

[MIT License](LICENSE)
