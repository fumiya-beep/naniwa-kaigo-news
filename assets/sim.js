// 賃上げシミュレーター：読者が月給と賃上げ額を動かして、年間の増加などを確かめる（賞与・税金・社会保険料は含まない簡易計算）
(function () {
  var yen = function (n) { return n.toLocaleString("ja-JP") + "円"; };
  document.querySelectorAll(".sim:not(.sim-shogu):not(.sim-easy)").forEach(function (el) {
    var base = el.querySelector("[name=base]"), up = el.querySelector("[name=up]");
    var o = function (k) { return el.querySelector("[data-o=" + k + "]"); };
    function draw() {
      var b = +base.value, u = +up.value, yb = b * 12, ya = (b + u) * 12;
      o("base").textContent = yen(b); o("up").textContent = yen(u);
      o("after").textContent = yen(b + u); o("year").textContent = "+" + yen(u * 12);
      o("five").textContent = "+" + yen(u * 60); o("yb").textContent = yen(yb); o("ya").textContent = yen(ya);
      var max = Math.max(ya, 1);
      el.querySelector(".bar.before span").style.width = (yb / max * 100) + "%";
      el.querySelector(".bar.after span").style.width = "100%";
    }
    base.addEventListener("input", draw); up.addEventListener("input", draw); draw();
  });
})();
// 処遇改善加算シミュレーター：2026年6月以降の加算率（記事の表と同じ値）で、事業所の加算額と1人あたりの配分を試算する
(function () {
  var K = ["Ⅰロ", "Ⅰイ", "Ⅱロ", "Ⅱイ", "Ⅲ", "Ⅳ"];
  var R = {
    "訪問介護": [28.7, 27.0, 26.6, 24.9, 20.7, 17.0],
    "デイサービス": [12.0, 11.1, 11.8, 10.9, 9.9, 8.3],
    "特別養護老人ホーム": [17.6, 16.3, 17.2, 15.9, 13.6, 11.3],
    "グループホーム": [22.8, 21.0, 22.0, 20.2, 17.9, 14.9],
    "介護老人保健施設": [9.7, 9.0, 9.3, 8.6, 6.9, 5.9],
    "訪問看護": [1.8], "訪問リハビリテーション": [1.5], "居宅介護支援": [2.1], "介護予防支援": [2.1]
  };
  var yen = function (n) { return Math.round(n).toLocaleString("ja-JP") + "円"; };
  document.querySelectorAll(".sim-shogu").forEach(function (el) {
    var f = function (n) { return el.querySelector("[name=" + n + "]"); };
    var o = function (k) { return el.querySelector("[data-o=" + k + "]"); };
    var svc = f("svc"), kb = f("kubun");
    Object.keys(R).forEach(function (k) { svc.add(new Option(k, k)); });
    function fillKubun() {
      var r = R[svc.value], keep = kb.selectedIndex; kb.innerHTML = "";
      if (r.length === 1) kb.add(new Option("新設の加算（" + r[0] + "%）", 0));
      else r.forEach(function (v, i) { kb.add(new Option("処遇改善加算" + K[i] + "（" + v + "%）", i)); });
      kb.selectedIndex = Math.min(Math.max(keep, 0), r.length - 1);
    }
    function draw() {
      var rate = R[svc.value][+kb.value] / 100, rev = +f("rev").value, full = +f("full").value, part = +f("part").value,
          ratio = +f("ratio").value / 100, hou = +f("hou").value / 100;
      var kasan = rev * rate, gen = kasan * (1 - hou), fte = full + part * ratio, pf = fte ? gen / fte : 0, pp = pf * ratio;
      o("rev").textContent = yen(rev); o("full").textContent = full + "人"; o("part").textContent = part + "人";
      o("ratio").textContent = Math.round(ratio * 100) + "%"; o("hou").textContent = Math.round(hou * 100) + "%";
      o("kasan").textContent = yen(kasan); o("kyear").textContent = yen(kasan * 12); o("gen").textContent = yen(gen);
      o("pf").textContent = yen(pf); o("pfy").textContent = "年間 " + yen(pf * 12);
      o("pp").textContent = yen(pp); o("ppy").textContent = "年間 " + yen(pp * 12);
    }
    svc.addEventListener("change", function () { fillKubun(); draw(); });
    el.querySelectorAll("select,input").forEach(function (x) { x.addEventListener("input", draw); x.addEventListener("change", draw); });
    fillKubun(); draw();
  });
})();
// 処遇改善かんたん計算機（訪問介護）
(function () {
  var yen = function (n) { return Math.round(n).toLocaleString("ja-JP") + "円"; };
  document.querySelectorAll(".sim-easy").forEach(function (el) {
    var f = function (n) { return el.querySelector("[name=" + n + "]"); };
    var o = function (k) { return el.querySelector("[data-o=" + k + "]"); };
    function draw() {
      var rev = +f("rev").value, rate = +f("kubun").value / 100, n = +f("n").value, hou = +f("hou").value / 100;
      var kasan = rev * rate, hk = kasan * hou, gen = kasan - hk, per = gen / n;
      o("rev").textContent = yen(rev); o("n").textContent = n + "人"; o("hou").textContent = Math.round(hou * 100) + "%";
      o("kasan").textContent = yen(kasan); o("gen").textContent = yen(gen); o("hk").textContent = yen(hk);
      o("per").textContent = yen(per); o("pery").textContent = "12か月分：約" + yen(per * 12);
    }
    el.querySelectorAll("select,input").forEach(function (x) { x.addEventListener("input", draw); x.addEventListener("change", draw); });
    draw();
  });
})();
// 処遇改善加算 基礎知識テスト
(function () {
  document.querySelectorAll(".quiz").forEach(function (el) {
    var qs = el.querySelectorAll(".qz"), score = el.querySelector("[data-o=score]");
    function count() {
      var ok = el.querySelectorAll(".qz.ok").length; score.textContent = ok + "/" + qs.length + "問";
    }
    qs.forEach(function (q) {
      q.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () {
          if (q.classList.contains("done")) return;
          var right = b.dataset.i === q.dataset.a;
          q.classList.add("done", right ? "ok" : "ng"); b.classList.add(right ? "pick-ok" : "pick-ng");
          q.querySelector('button[data-i="' + q.dataset.a + '"]').classList.add("pick-ok");
          q.querySelector(".qz-r").textContent = right ? "正解です" : "答えは緑のものです";
          count();
        });
      });
    });
    el.querySelector(".qz-reset").addEventListener("click", function () {
      qs.forEach(function (q) { q.classList.remove("done", "ok", "ng"); q.querySelector(".qz-r").textContent = "";
        q.querySelectorAll("button").forEach(function (b) { b.classList.remove("pick-ok", "pick-ng"); }); });
      count();
    });
  });
})();
