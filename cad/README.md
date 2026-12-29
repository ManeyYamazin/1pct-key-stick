# 3D プリントパーツ（CAD）

発注基板のガーバー（`GTP` / `GBO`）および `SW1`（`6×6×7.3 mm` SMT）寸法からパラメトリック生成した STL / 3MF ファイル群です。

![Mechanical Fit Overlay](previews/preview_overlay_fit.png)

## ファイル一覧

| パーツ | STL | 3MF (Bambu Studio) | 外形サイズ | 推奨素材 / 設定 |
| :--- | :--- | :--- | :---: | :--- |
| **リフロー用ステンシル（1枚用）** | `stl/1pct_stencil_single.stl` | `3mf/1pct_stencil_single.3mf` | `20.0 × 56.0 × 1.00 mm` | **0.2mm ノズル** / PETG / 積層 `0.10 mm`（膜 2 層 `0.20 mm`＋四隅 L 字突起 `0.80 mm`）。そのまま上下逆さま配置（Z=0 がスキージ面） |
| **超薄型保護スリーブ＋USB当て板** | `stl/1pct_case_sleeve.stl` | `3mf/1pct_case_sleeve&cap.3mf` | `15.6 × 55.8 × 2.80 mm` | **0.4mm ノズル推奨** / PETG / 積層 `0.20 mm` / `Arachne` / 壁 `4` / ベッド `65℃` / ブリムなし。底面下配置、フラット先端 `0.40 mm` USB 当て板・シルク専用 L 字くり抜き・右寄せ三角ストラップホール一体 |
| **SW1 用フルスカートキャップ** | `stl/1pct_switch_cap.stl` | `3mf/1pct_case_sleeve&cap.3mf` | `10.0 × 10.0 × 6.00 mm` | **0.4mm ノズル推奨**（キャップ単体のみ `XY穴補正 +0.03 mm`）/ PETG / 積層 `0.20 mm` / サポート不要。押し面下配置、角型シルエット＋トップ強めフィレット、`6×6` スイッチ本体を覆うスカート構造（軸穴 `2.49 mm`） |
| **クリームハンダ用専用ヘラ** | `stl/1pct_paste_squeegee.stl` | — | `16.0 × 54.0 × 4.20 mm` | PETG / PLA / 積層 `0.20 mm` / サポート不要。20mm ステンシルのマステを避けて 12mm 基板全面を一発で均せる幅 16mm・刃先 `0.60 mm`・滑り止めリブ付き |

## 寸法の微調整（再生成）

実物基板やプリンタ個体差に合わせてクリアランスを調整したい場合は `cad/generate_cad.py` の定数を編集して再実行します：

```bash
python cad/generate_cad.py
```

依存ライブラリ：`numpy`, `trimesh`, `matplotlib`
