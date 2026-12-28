# 熱・空気の原図を切り出す

アプリは外部ライブラリなしで動作します。開発時の抽出には Python 3 と PyMuPDF を使用します。

```sh
python tools/extract_slide_crops.py --heat-pdf /path/to/熱1-7.pdf --air-pdf /path/to/空気8-13.pdf
python tools/update_heat_air_images.py
python tests/test_heat_air_images.py
```

- `slide_crops.json`：173箇所の資料名・PDFページ・正規化した切り出し範囲・対応カードID。298枚を重複なく割り当てています。
- `extract_slide_crops.py`：元PDFの指定範囲を直接PNGへレンダリングします。描き直し、文字・矢印の追加、合成はしません。`slide-crops/catalog.json` に寸法・座標・SHA256・元ページの出典表示を記録します。`boundary-review.json` は文字の端が欠ける候補の検出結果です。埋め込み画像中の文字は検出できないため、目視確認も必要です。
- `update_heat_air_images.py`：⑥だけを変更し、16種類のCSV・原図一覧・旧URLの互換画像・画像更新表を再生成します。表面・①〜⑤は変更しません。初期版・前回版の画像URLから移行できます。
- `tests/test_heat_air_images.py`：旧画像の更新、独自画像・独自問題文の保護、オフライン復帰、通信中の編集、クラウド自動保存、学習履歴保持を検証します。

元の授業PDF、過去問写真、氏名・学籍番号をリポジトリに含めないでください。原図の文字・矢印・記号は変更しません。これまでの作図スクリプトは旧版用で、現在の画像には使用しません。

## 熱・空気の分類タグ

`python tools/apply_heat_air_tags.py` で、カタログとアプリ内の分類表を再生成します。熱142枚、空気156枚、テスト用190枚（過去問直結のみ、基礎28枚は除外）。先行5枚も対象です。分類表をアプリに埋め込むため、CSVからの追加時や保存済みカードの読み込み時に通信なしでタグが付きます。本文は変更せず、`priority.csv` も同じ190枚で再生成します。適用済みの印をカードに保持し、利用者が外したタグは再追加しません。`python tests/test_heat_air_tags.py` で分類件数と履歴保持・同期を検証します。

## 環境Bの試験メモ分類

`tools/environment_b_exam_runtime.js` は既存カードIDのみを使い、テスト用54枚・試験範囲91枚を分類します。`python tools/install_environment_b_runtime.py` でアプリ内の分類処理と説明を更新します。取り込み本文や画像は配布ツリーに置きません。`python tests/test_environment_b_exam.py` で既存95枚・非公開画像・履歴・メモの保持、一度だけの移行とバックアップ、タグによる絞り込み、クラウド保存と手動変更の保持を検証します。

## 英語の例文と配布イラストの対応

`study/english/scene-examples.json` が、画像を目視した英語271枚の確認記録です。旧例文・和訳を保持し、183組の差し替えを管理します。`python tools/build_english_scene_examples.py` で2種類のCSV・公式問題集9のJSON・画像一覧・アプリ内の更新表を再生成します。画像そのものは書き換えません。`tools/english_scene_runtime.js` は英語フォルダと配布画像・元の文章が一致する場合だけ④⑤を更新します。`python tests/test_english_scene_examples.py` で独自編集・他教科・履歴の保持、旧CSVの重複防止、Azure/Supabaseの一度だけの更新を検証します。
