# 英語カードの発音記号

英語のカードだけに、LINKAGE CLUBの発音記号一覧で学びやすい学習用表記を表示します。元データは米語の広い音韻表記によるIPAで、表示時に記号を統一します。カードの表・裏・カード管理で共通の記号を表示し、既存の7列・カードID・画像・タグ・学習履歴は変更しません。

- 公開中の318枚と初期カードに必要な語はHTML内の小さな辞書に含め、通信なしで表示します。
- そのほかの語では静的なCMU由来の辞書（126,054見出し）を1回読み込みます。単語・例文・認証情報を外部APIへ送りません。辞書はサービスワーカーでも保存し、準備完了後のオフライン利用に対応します。
- CMUdictのARPABETをIPAへ変換し、辞書の代替発音も保持します。単音節の強勢は省略し、語彙的な主強勢・副強勢を表示します。基本語の発音は補正データを優先します。buffet、implement、transferなどは意味・品詞に合わせて読み分けます。
- 熟語は各語の基本発音をつなげた表記です。実際の会話のイントネーション、すべての連結・脱落・弱化を表す精密な音声転写ではありません。
- `〈A〉` `〈B〉` `〈O〉` `〈人〉` などは置き換える箇所で、そのまま読む音ではありません。括弧・選択肢は表面の構文に対応します。
- 辞書にない造語・固有名詞などは、発音を推測して埋めず「発音辞書に未収録」と表示します。

`card-pronunciations.json` の `ipa` は318枚の表示用表記、`sourceIpa` は変換前のIPAです。`provenance.json` は出典と元データのハッシュです。元のCMUdictのライセンスは `CMUDICT-LICENSE.txt` を参照してください。

再生成はCMUdictの `cmudict.dict` と `LICENSE` を `/tmp/` に配置し、`python tools/build_english_pronunciation.py`、`python tools/install_english_pronunciation.py` の順で行います。対応表は `tests/test_english_pronunciation.py` で出力・検証します。

## 参考サイトに合わせた表記

https://basic.linkage-club.com/hatuonkigo （2026-12-12確認）。ɪ→i、ɛ→e、ʊ→u、ɹ→r、aɪ→ai、aʊ→au、eɪ→ei、ɔɪ→ɔi、oʊ→ou、tʃ→ʧ、dʒ→ʤ、ɡ→gとします。米語のr音を落とさないためɝː→əːr、ɚ→ərと表示します。参考サイトは音と記号の学習ガイドであり、個々の単語の発音辞書ではありません。

語ごとの照合にはCambridge Dictionaryのaccommodate、implement、transfer、wheelbarrow、generator、corral各項目も参照しました。米語の基本的な読みを優先し、任意の副強勢を整理しました。カードの「データ」には参考サイトと記号の読み方への案内があります。
