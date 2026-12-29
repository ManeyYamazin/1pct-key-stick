# Hardware / PCB 製造ガイド

単体サイズ `12.0 × 48.0 mm`（2層 / `1.6 mm` / `LeadFree HASL`）の基板ガーバーおよびパネル化ツール一式です。

## 発注用ガーバー ZIP（`releases/`）

| ファイル | 面付け方式 | 枚数 / サイズ | 備考 |
| :--- | :--- | :---: | :--- |
| **`1pct_Key_Stick_Panel_7x2_MouseBite_96x98mm.zip`** | **マウスバイト（推奨・本採用）** | 14枚 / `96×98 mm` | **最安**（JLCPCB の幅 15mm 未満 V-Cut 追加料金を回避）。USB 端子 3 辺すべて滑らかなルーター仕上げ |
| `1pct_Key_Stick_Panel_8x2_VCut_96x96mm.zip` | V-Cut（参考用） | 16枚 / `96×96 mm` | 幅 12mm のため JLCPCB 審査で小型 V-Cut 追加料金（+$15.71 前後）が発生します |
| `gerber_single.zip` | 単体（EasyEDA Pro 元データ） | 1枚 / `12×48 mm` | 少量試作・再パネル化用ソース |

---

## JLCPCB 推奨発注設定（7×2 マウスバイト版）

`releases/1pct_Key_Stick_Panel_7x2_MouseBite_96x98mm.zip` をアップロードして以下を選択：

* **Layers / Thickness**: `2 Layers` / `1.6 mm`
* **Dimensions**: `96 × 98 mm`（自動認識）
* **Different Design**: `1`
* **Delivery Format**: `Panel by Customer`（`Column: 7`, `Row: 2`）
* **Panel Qty**: `5`（計 70 枚）
* **PCB Color / Silkscreen**: `Green` / `White`
* **Surface Finish**: **`LeadFree HASL`**（配布製品のため無鉛推奨）
* **Via Covering**: `Tented`
* **Mark on PCB**: `Remove Mark`
* **Shipping (Japan)**: `OCS NEP`（10×10cm 以内・軽量向け最安便）
* **PCB Remark**:
  ```text
  7x2 Mouse-bite (stamp hole) panel (96x98mm, 2.0mm routing slots, NO V-Cut). NPTH stamp holes in Drill_NPTH_Through.DRL.
  ```

---

## パネル再生成スクリプト（`scripts/`）

```bash
python hardware/scripts/panelize_mousebite.py
python hardware/scripts/panelize_vcut.py
```

依存ライブラリ：`Pillow`（プレビュー PNG 出力用）
