// なにわ介護ニュース：絞り込み・検索・予定の残り日数・共有ボタン
(function () {
  function dayDiff(iso) {
    var t = new Date(iso + "T00:00:00+09:00");
    return Math.ceil((t - new Date()) / 86400000);
  }
  document.querySelectorAll("[data-left]").forEach(function (n) {
    var d = dayDiff(n.getAttribute("data-left"));
    n.textContent = d > 0 ? "あと" + d + "日" : "まもなく";
  });

  var entries = Array.prototype.slice.call(document.querySelectorAll(".list .entry"));
  var count = document.getElementById("count");
  if (entries.length && count) {
    var state = { topic: "all", role: "all", q: "" };
    var apply = function () {
      var n = 0;
      entries.forEach(function (e) {
        var t = (e.dataset.topic || "").split(" "), r = (e.dataset.role || "").split(" ");
        var ok = (state.topic === "all" || t.indexOf(state.topic) !== -1) &&
          (state.role === "all" || r.indexOf(state.role) !== -1) &&
          (!state.q || e.textContent.indexOf(state.q) !== -1);
        e.hidden = !ok;
        if (ok) n++;
      });
      count.textContent = n ? n + "本を表示しています" : "条件に合う記事はありません。絞り込みを「すべて」に戻してください。";
    };
    document.querySelectorAll(".chips").forEach(function (g) {
      var key = g.getAttribute("data-group");
      g.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () {
          state[key] = b.getAttribute("data-v");
          g.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
          apply();
        });
      });
    });
    var q = document.getElementById("q");
    if (q) q.addEventListener("input", function () { state.q = q.value.trim(); apply(); });
    apply();
  }

  var url = (document.querySelector('link[rel="canonical"]') || {}).href || location.href.split("#")[0];
  var text = document.title;
  var set = function (id, href) { var a = document.getElementById(id); if (a) a.href = href; };
  set("share-line", "https://social-plugins.line.me/lineit/share?url=" + encodeURIComponent(url));
  set("share-x", "https://twitter.com/intent/tweet?text=" + encodeURIComponent(text) + "&url=" + encodeURIComponent(url));
  set("share-fb", "https://www.facebook.com/sharer/sharer.php?u=" + encodeURIComponent(url));
  var copy = document.getElementById("copy"), status = document.getElementById("copy-status");
  if (copy && status) copy.addEventListener("click", function () {
    var fail = function () { status.textContent = url; };
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(function () { status.textContent = "リンクをコピーしました"; }, fail);
      else fail();
    } catch (e) { fail(); }
  });
})();

// 辞典へのリンクの説明の吹き出しは assets/glossary-pop.js が出す（ここでは何もしない）。
