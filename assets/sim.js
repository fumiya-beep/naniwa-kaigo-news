// 賃上げシミュレーター：読者が月給と賃上げ額を動かして、年間の増加などを確かめる（賞与・税金・社会保険料は含まない簡易計算）
(function () {
  var yen = function (n) { return n.toLocaleString("ja-JP") + "円"; };
  document.querySelectorAll(".sim").forEach(function (el) {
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
