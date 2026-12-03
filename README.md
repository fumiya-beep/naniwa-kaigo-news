# なにわ介護ニュース

大阪の介護・障がい福祉の事業所のための、毎朝更新のニュースまとめサイト（GitHub Pagesで公開）。

- 記事・予定・けさの確認は `data.json` だけに書く。
- `python3 build.py` で、トップ・記事ごとのページ・分野別ページ・編集方針・sitemap.xml・robots.txt・feed.xml を作る。
- カレンダーを変えたら `python3 build.py` のあと `node tools/make_calendar_pdf.js` を実行してPDFを作る。
- 見た目は `assets/style.css`、動きは `assets/app.js`。
- `assets/chara/` のキャラクターを直したら `python3 tools/make_illust.py` を実行して、場面の絵とバナーを作り直す。
- 毎朝の更新は、予定作業「なにわ介護ニュースの朝の更新」が data.json を書き換えて build.py を実行し、push する。

## 記事の本文の書き方

記事（`items` の1件）には、要約（`summary`）のほかに次の2つを書けます。どちらも記事ページに出ます。

- `three`：「ざっくり3行で」の箱に出す、ちょうど3つの短い文。
- `body`：見出しで区切った本文。節ごとに `h`（見出し）と、`p`（見出しの直後の段落。1つ140字まで）、`list`（箇条書き）、`after`（箇条書きや表のあとの段落）、`table`（`head` と `rows`。列の数をそろえる。3列以上はスマホでカード表示）、`note`（小さな注意書き）を組み合わせます。

長い文章にせず、見出し・箇条書き・表で見せるのが決まりです。`python3 build.py` が、3行かどうか・段落の長さ・表の列の数を確かめます。

## 保存版まとめ

`data.json` の `guides` に、ずっと使えるまとめ（しめ切り・補助金・運営指導・基礎知識）を書きます。`guides/<id>.html` に出て、トップの「保存版まとめ」に絵つきで並びます。

- `id`・`illust`（`assets/illust/` の絵）・`card`（トップに出す一言）は変えない。
- `asOf` は、中身を原文で確かめた日。受付状況やしめ切りが変わったら直して、この日付も更新する。
- 中身の書き方は記事と同じ（`three`・`summary`・`body`・`todo`・`sources`）。

記事の絵は、`topics` から自動で選ばれます（障がい→大阪→お金→制度の順）。
