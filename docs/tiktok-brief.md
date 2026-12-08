# TikTok投稿のつくり方（Owner 2026-12-08「ChatGPTに簡単に言って全部作らせて。バズりそうなやつ。君は予約だけ」）

## ChatGPT（Codex）に渡す指示（これだけ）
> なにわ介護ニュースのTikTokの写真投稿を1本作って。大阪の介護・障がい福祉で働く人向けに、TikTokでバズりそうな内容と見せ方で。題材・題名・本文・画像（縦長9:16、JPEG、6〜8枚、1枚目が表紙）を全部あなたが決めて作って。中身は data.json の記事と glossary.json のことば辞典に書いてあることだけを使い、新しい事実は足さない。画像のデザインは assets/tiktok/ref-*.png に寄せる。最後の1枚は「『なにわ介護ニュース』で検索」。本文にURLは書かない。題名と同じ文を本文の1行目に入れない。今回の型は「{型}」。できたら out/ に 01.jpg〜 と、題名と本文を post.json（{"title":…,"text":…}）で保存して。

型は順に回す：週刊まとめ → 1テーマ深掘り → ことば解説 → …（伸びた型を増やす）

## Claudeがすること（予約と記録だけ）
1. stats/tiktok-log.md で次の型を見て、上の指示の {型} を入れて `codex exec --skip-git-repo-check --sandbox workspace-write "<指示>" -i assets/tiktok/ref-02.png < /dev/null` を作業フォルダで実行する。
2. できた画像をGoogleドライブのフォルダ「なにわ介護ニュース TikTok 初回投稿（非公開）」に入れてリンク共有し、post.json の題名と本文で Metricool に予約（TikTokだけ、翌日10時、autoPublish、表紙は1枚目、音楽は自動）。
3. stats/tiktok-log.md に1行足す。3日以上たった投稿は Metricool から再生・保存・シェアを取って書く。3つの型が2回ずつ出たら、伸びた型を多めに回す。
4. 画像ができていない・予約できない時だけ、理由を報告する。
