# なにわ介護ニュース

大阪の介護・障がい福祉の事業所のための、毎朝更新のニュースまとめサイト（GitHub Pagesで公開）。

- 記事・予定・けさの確認は `data.json` だけに書く。
- `python3 build.py` で、トップ・記事ごとのページ・分野別ページ・編集方針・sitemap.xml・robots.txt・feed.xml を作る。
- 見た目は `assets/style.css`、動きは `assets/app.js`。
- 毎朝の更新は、予定作業「なにわ介護ニュースの朝の更新」が data.json を書き換えて build.py を実行し、push する。
