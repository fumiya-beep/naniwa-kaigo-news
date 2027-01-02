# 朝の更新の手順（毎朝6:43・この会話で自動実行）

Ownerの決定（2026-12-08）：この会話で更新して公開まで届ける。文章の下書きと画像はCodex（ChatGPTのモデル・画像生成）に作らせ、Claudeは情報集め・原文の確認・公開を受け持つ。人の手（共有リンクの貼り付けなど）を待たずに動く。トークンを無駄にしない。

## 決まり（毎回）
- いちばん大事なのは意味と事実をまちがえないこと。確かめきれないものは載せない（翌朝にまわす）。単独で別の意味になる言葉は正式名（介護保険被保険者証、〇〇の受給者証）で書く。
- 書き方は docs/writing-style.md の型。「案」「つまり」「ざっくり」と国・府・市の略し方は使わない。たこやん（morning・todo）は敬語なしのやわらかい関西弁。
- 書き換えるのは data.json・glossary.json・shorui.json・stats/・assets/illust/・assets/photo/ だけ。build.py・tools・キャラクター・見た目（CSS）は変えない。CareOps の作業場所（/home/user/care-ops-*）は触らない。
- 強制 push はしない。個人情報・処分された事業所名・作り物の数字や声は載せない。

## 手順（短く）
1. `cd /home/user/naniwa-kaigo-news && git checkout main && git pull`。data.json を scratchpad に写す。
2. stats/morning-carryover.md があれば先に読む（載せたら該当行を消し、空になったらファイルを消す）。`python3 tools/check_sources.py` で、前回から変わった公式ページと新しいリンクの文字だけを見る（全ページは読まない）。あわせて WebSearch を1〜2回（直近の大阪の介護・障がい福祉のニュース）。
3. 載せる候補を最大3件に絞る。各候補は原文（PDFは pdftotext）を Claude が取り寄せ、必要な部分だけを文字にして scratchpad に置く。
4. **文章の下書きは Codex**：`codex exec --sandbox workspace-write "<指示>" < /dev/null`。指示には、原文の文字ファイルの場所・出典URL・確かめた数字と日付、「数字・日付・固有名詞を変えない／git操作をしない／data.json の該当項目だけ書く／docs/writing-style.md に従う」を書く。続報は元の記事を直し modifiedAt と updatedNote を書く。
5. **画像は Codex の画像生成**（ChatGPT）：新しい記事1件につき1枚まで。人の顔・実在のロゴを入れない（文字や数字を入れる時は、指示した文のとおりかをClaudeが確かめる）、生成りと濃紺を基調の落ち着いたイラスト。保存後に `python3 -c` で横1200px・JPEG（品質85）に縮め、`assets/photo/<記事id>-1.jpg` に置き、本文の節の `img`（src と、内容を表す alt）に入れる。数字や日付を見せる図も、Codexの画像生成で作る（Owner 12/8「毎回そのやり方で」。Claudeが自分で図を描かない）。図に入れる文字・数字は指示に一字一句書き、できた画像をClaudeが見て、資料と一字一句合うかを1回確かめる。合わなければCodexに作り直しを頼む（3回まで。直らなければ図なしで公開）。
6. 毎朝必ず更新：updatedAt、morning（「おはよう！」から1〜2文、checked は実際に開けた所だけ）、log の先頭1件（10件まで）、featured、points（3つ）、calendar（足すときは status に予定／確定）。
7. 公開前の確認は1回だけ：前日と今日の data.json を比べた差分の文と出典URLを、Agent（別の担当）に渡し「意味のずれと、数字・日付・条件を原文と照らして」と頼む。出た所を直すか消す。
8. `python3.11 build.py && python3 tools/check_jiten.py`。コミット（日本語の題名＋Co-Authored-By と Claude-Session の行）して `git -c push.negotiate=true push origin main`。数分後に公開サイトの data.json の updatedAt を curl で確かめる。
9. `python3 tools/check_sources.py --save` で今日の状態を記録。
10. 報告は4行以内：サイトに届いたか／新着と主な見出し／直した・載せなかったもの／確かめられなかった情報源。

## 週1回だけ（月曜）
- 保存版まとめ・ことば辞典・書類ナビの見直し（締切の過ぎたもの、書類ナビのリンク切れを curl で確かめ、開けないものは報告。勝手に消さない）。
- `python3 tools/snapshot_stats.py`（閲覧の傾向のメモ。数字をサイトに書かない）。
- Googleの検索に載り始めたかを WebSearch（`site:fumiya-beep.github.io naniwa-kaigo-news`）で1回確かめ、報告に1行書く（1/2 Owner「様子見る」。Search Consoleのサイトマップは「取得できませんでした」のままだが、公開URLのテストは合格。1月中旬になっても1件も載らなければ別の手を考える）。

## 新着が無い日
変わったページも新しいニュースも無ければ、記事は書かず、updatedAt・morning・log・points だけ更新して公開する（Codex は呼ばない）。
