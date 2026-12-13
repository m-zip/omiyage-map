// 限定みやげ地図：地図・絞り込み・近くのお店・定休日表示・買い物リスト（日本語 / 韓国語）
var LANG = (document.documentElement.lang || "ja").slice(0, 2) === "ko" ? "ko" : "ja";
var I18N = {
  ja: {
    items: "品", only: "この店・この駅だけ", area: "地域限定", meibutsu: "地元の名物", keep: "日持ち", priceAsk: "価格は店頭で",
    hit: "件", none: "条件に合うお土産がありません。条件をゆるめてください。日持ちや価格がわからない品は、その条件を選ぶと表示されません。",
    city: { tokyo: "東京", osaka: "大阪" }, sep: "、", more: " ほか", about: "約", walk: function (m) { return "（徒歩" + m + "分）"; },
    far: "近くに掲載中のお店がありません。今は東京23区と大阪のお店だけを載せています。いちばん近いお店から順に出します。",
    near: function (n) { return "近い順に" + n + "か所を出しています（直線距離）。"; },
    noGeo: "このブラウザでは現在地を取得できません。上の地図や「条件で探す」からお店を探してください。",
    getting: "現在地を取得しています…", denied: "位置情報の利用が許可されていません。ブラウザやスマホの設定で、このサイトの位置情報を「許可」にしてから、もう一度押してください。",
    failed: "現在地を取得できませんでした。電波のよい場所で、もう一度押してください。", me: "現在地",
    week: "日月火水木金土", closedToday: function (d) { return "今日（" + d + "曜）は定休日"; },
    favAdd: "買い物リストに入れる", favRemove: "買い物リストから外す", favIn: "♥ 買い物リストに入っています", favOut: "♡ 買い物リストに入れる",
    empty: "リストはまだ空です。気になるお土産の♡を押すと、ここに追加されます。",
    summary: function (n, s) { return n + "品 ・ " + s + "か所"; }, hours: "営業", gmaps: "Googleマップ",
    clear: "リストを空にする", clearConfirm: "もう一度押すと全部消えます", moreBtn: function (n) { return "残り" + n + "件を表示"; }, count: function (n) { return "（" + n + "）"; }
  },
  ko: {
    items: "개 상품", only: "이 가게·이 역에서만", area: "지역 한정", meibutsu: "현지 명물", keep: "유통기한", priceAsk: "가격은 매장에서 확인",
    hit: "개", none: "조건에 맞는 선물이 없습니다. 조건을 완화해 보세요. 유통기한이나 가격을 모르는 상품은 그 조건을 고르면 표시되지 않습니다.",
    city: { tokyo: "도쿄", osaka: "오사카" }, sep: ", ", more: " 외", about: "약 ", walk: function (m) { return " (도보 " + m + "분)"; },
    far: "근처에 소개된 가게가 없습니다. 현재는 도쿄 23구와 오사카의 가게만 싣고 있습니다. 가장 가까운 가게부터 보여 드립니다.",
    near: function (n) { return "가까운 순으로 " + n + "곳을 보여 드립니다(직선거리)."; },
    noGeo: "이 브라우저에서는 현재 위치를 가져올 수 없습니다. 위의 지도나 ‘조건으로 찾기’에서 가게를 찾아 주세요.",
    getting: "현재 위치를 가져오는 중…", denied: "위치 정보 사용이 허용되지 않았습니다. 브라우저나 휴대폰 설정에서 이 사이트의 위치 정보를 ‘허용’으로 바꾼 뒤 다시 눌러 주세요.",
    failed: "현재 위치를 가져오지 못했습니다. 신호가 좋은 곳에서 다시 눌러 주세요.", me: "현재 위치",
    week: "일월화수목금토", closedToday: function (d) { return "오늘(" + d + "요일)은 정기휴일"; },
    favAdd: "쇼핑 리스트에 담기", favRemove: "쇼핑 리스트에서 빼기", favIn: "♥ 쇼핑 리스트에 담겨 있습니다", favOut: "♡ 쇼핑 리스트에 담기",
    empty: "리스트가 아직 비어 있습니다. 마음에 드는 선물의 ♡를 누르면 여기에 추가됩니다.",
    summary: function (n, s) { return n + "개 · " + s + "곳"; }, hours: "영업", gmaps: "Google 지도",
    clear: "리스트 비우기", clearConfirm: "한 번 더 누르면 모두 지워집니다", moreBtn: function (n) { return "나머지 " + n + "개 보기"; }, count: function (n) { return "(" + n + ")"; }
  }
}[LANG];

function __esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
function __jstDay() { return new Date(Date.now() + 9 * 3600 * 1000).getUTCDay(); }

// 各ページの <div class="map" data-map="ID"> に、<script type="application/json" id="ID"> の地点を描く
(function () {
  if (typeof L === "undefined") return;
  document.querySelectorAll("[data-map]").forEach(function (el) {
    var src = document.getElementById(el.dataset.map);
    if (!src) return;
    var d = JSON.parse(src.textContent);
    var map = L.map(el, { scrollWheelZoom: false });
    window.__maps = window.__maps || {};
    window.__maps[el.dataset.map] = map;
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);
    var bounds = [];
    d.points.forEach(function (p) {
      var icon = L.divIcon({ className: "", html: '<div class="pin ' + p.city + '">' + p.n + "</div>", iconSize: [28, 28], iconAnchor: [14, 14] });
      var m = L.marker([p.lat, p.lng], { icon: icon, title: p.name }).addTo(map);
      m.bindPopup('<a href="' + p.url + '">' + __esc(p.name) + "</a><br>" + p.count + I18N.items);
      bounds.push([p.lat, p.lng]);
    });
    if (bounds.length === 1) map.setView(bounds[0], 16);
    else map.fitBounds(bounds, { padding: [36, 36], maxZoom: 15 });
  });
})();

// トップページの絞り込み
(function () {
  var box = document.getElementById("finder-form");
  var src = document.getElementById("items-data");
  if (!box || !src) return;
  var items = JSON.parse(src.textContent);
  var out = document.getElementById("finder-results");
  var count = document.getElementById("finder-count");
  var f = { city: document.getElementById("f-city"), type: document.getElementById("f-type"), budget: document.getElementById("f-budget"), keep: document.getElementById("f-keep"), wrapped: document.getElementById("f-wrapped") };
  try {
    var saved = JSON.parse(localStorage.getItem("finder") || "{}");
    Object.keys(saved).forEach(function (k) { if (!f[k]) return; if (f[k].type === "checkbox") f[k].checked = saved[k]; else f[k].value = saved[k]; });
  } catch (e) {}
  var expanded = false;
  function run() {
    var budget = +f.budget.value, keep = +f.keep.value;
    var hit = items.filter(function (it) {
      if (f.city.value !== "all" && it.city !== f.city.value) return false;
      if (f.type.value !== "all" && it.type !== f.type.value) return false;
      if (budget && !(it.price_yen != null && it.price_yen <= budget)) return false;
      if (keep && !(it.keep_days != null && it.keep_days >= keep)) return false;
      if (f.wrapped.checked && it.wrapped !== true) return false;
      return true;
    });
    count.textContent = hit.length + I18N.hit;
    var rest = expanded ? 0 : Math.max(0, hit.length - 12);
    var shown = rest ? hit.slice(0, 12) : hit;
    out.innerHTML = (hit.length ? shown.map(function (it) {
      return '<a class="card c-' + it.city + '" href="' + it.url + '"><span class="name">' + __esc(it.name) + '</span>' +
        '<span class="meta">' + __esc(it.spot) + "（" + __esc(it.cityName) + "）</span>" +
        '<span class="row"><span class="tag ' + it.type + '">' + I18N[it.type] + "</span>" +
        (it.keep ? '<span class="tag plain">' + I18N.keep + " " + __esc(it.keep) + "</span>" : "") + "</span>" +
        '<span class="price">' + __esc(it.price || I18N.priceAsk) + "</span></a>";
    }).join("") : '<p class="result-count">' + I18N.none + "</p>") +
      (rest ? '<button type="button" class="btn more-btn" id="finder-more">' + I18N.moreBtn(rest) + "</button>" : "");
    var mb = document.getElementById("finder-more");
    if (mb) mb.addEventListener("click", function () { expanded = true; run(); });
    try { localStorage.setItem("finder", JSON.stringify({ city: f.city.value, type: f.type.value, budget: f.budget.value, keep: f.keep.value, wrapped: f.wrapped.checked })); } catch (e) {}
  }
  box.addEventListener("change", function () { expanded = false; run(); });
  run();
})();

// 現在地から近いお店
(function () {
  var btn = document.getElementById("near-btn");
  var src = document.getElementById("near-data");
  if (!btn || !src) return;
  var spots = JSON.parse(src.textContent);
  var msg = document.getElementById("near-msg");
  var list = document.getElementById("near-list");
  var userMarker = null;
  function dist(a, b, c, d) {
    var R = 6371, r = Math.PI / 180;
    var x = Math.sin((c - a) * r / 2), y = Math.sin((d - b) * r / 2);
    return 2 * R * Math.asin(Math.sqrt(x * x + Math.cos(a * r) * Math.cos(c * r) * y * y));
  }
  function fmt(km) {
    if (km < 1) return I18N.about + Math.round(km * 1000 / 10) * 10 + "m" + I18N.walk(Math.max(1, Math.round(km * 1000 / 80)));
    if (km < 3) return I18N.about + km.toFixed(1) + "km" + I18N.walk(Math.round(km * 1000 / 80));
    return I18N.about + (km < 100 ? km.toFixed(1) : Math.round(km)) + "km";
  }
  function show(lat, lng) {
    var ranked = spots.map(function (s) { return Object.assign({ d: dist(lat, lng, s.lat, s.lng) }, s); })
      .sort(function (a, b) { return a.d - b.d; });
    ranked = ranked.slice(0, ranked[0].d > 30 ? 3 : 8);
    msg.textContent = ranked[0].d > 30 ? I18N.far : I18N.near(ranked.length);
    list.innerHTML = ranked.map(function (s) {
      var its = s.items.slice(0, 3).join(I18N.sep) + (s.items.length > 3 ? I18N.more : "");
      return '<li><a class="card c-' + s.city + '" href="' + s.url + '"><span class="name">' + __esc(s.name) + '</span>' +
        '<span class="meta">' + __esc(I18N.city[s.city] || "") + " · " + __esc(s.sub) + '</span><span class="dist">' + fmt(s.d) + "</span>" +
        '<span class="meta">' + __esc(its) + "</span></a></li>";
    }).join("");
    var map = window.__maps && window.__maps["map-all"];
    if (map && typeof L !== "undefined") {
      if (userMarker) map.removeLayer(userMarker);
      userMarker = L.marker([lat, lng], { icon: L.divIcon({ className: "", html: '<div class="me-pin" aria-label="' + I18N.me + '"></div>', iconSize: [18, 18], iconAnchor: [9, 9] }), title: I18N.me }).addTo(map);
      var pts = [[lat, lng]].concat(ranked.slice(0, 3).map(function (s) { return [s.lat, s.lng]; }));
      if (ranked[0].d <= 30) map.fitBounds(pts, { padding: [40, 40], maxZoom: 16 });
    }
  }
  btn.addEventListener("click", function () {
    if (!navigator.geolocation) { msg.textContent = I18N.noGeo; return; }
    btn.disabled = true; msg.textContent = I18N.getting;
    navigator.geolocation.getCurrentPosition(function (pos) {
      btn.disabled = false; show(pos.coords.latitude, pos.coords.longitude);
    }, function (err) {
      btn.disabled = false;
      msg.textContent = err.code === 1 ? I18N.denied : I18N.failed;
    }, { enableHighAccuracy: false, timeout: 15000, maximumAge: 300000 });
  });
})();

// 定休日の目印（日本時間の曜日で判定）
(function () {
  var today = __jstDay();
  document.querySelectorAll(".closed-badge[data-closed]").forEach(function (el) {
    var closed = [];
    try { closed = JSON.parse(el.dataset.closed || "[]"); } catch (e) {}
    if (closed.indexOf(today) >= 0) { el.textContent = I18N.closedToday(I18N.week[today]); el.hidden = false; }
  });
})();

// 半年以上前の情報に注意を出す
(function () {
  document.querySelectorAll(".stale[data-checked]").forEach(function (el) {
    var t = Date.parse(el.dataset.checked);
    if (!isNaN(t) && Date.now() - t > 182 * 24 * 3600 * 1000) el.hidden = false;
  });
})();

// 買い物リスト（この端末のブラウザにだけ保存。日本語版と韓国語版で共通）
var Favs = (function () {
  var KEY = "favs";
  function read() { try { var v = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function write(v) { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) {} }
  var list = read();
  function has(id) { return list.indexOf(id) >= 0; }
  function paint() {
    document.querySelectorAll("[data-fav]").forEach(function (b) {
      var on = has(b.dataset.fav);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.setAttribute("aria-label", on ? I18N.favRemove : I18N.favAdd);
      b.textContent = b.classList.contains("big") ? (on ? I18N.favIn : I18N.favOut) : (on ? "♥" : "♡");
    });
    document.querySelectorAll(".fav-count").forEach(function (c) { c.textContent = list.length ? I18N.count(list.length) : ""; c.hidden = !list.length; });
  }
  function toggle(id) { list = has(id) ? list.filter(function (x) { return x !== id; }) : list.concat([id]); write(list); paint(); if (window.__renderFavList) window.__renderFavList(); }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-fav]");
    if (!b) return;
    ev.preventDefault(); toggle(b.dataset.fav);
  });
  paint();
  return { get: function () { return list.slice(); }, clear: function () { list = []; write(list); paint(); }, paint: paint };
})();

// 買い物リストのページ
(function () {
  var box = document.getElementById("fav-list"), src = document.getElementById("fav-data"), clear = document.getElementById("fav-clear");
  if (!box || !src) return;
  var all = JSON.parse(src.textContent), byId = {};
  all.forEach(function (it) { byId[it.id] = it; });
  var today = __jstDay();
  function render() {
    var ids = Favs.get().filter(function (id) { return byId[id]; });
    clear.hidden = !ids.length;
    if (!ids.length) { box.innerHTML = '<p class="result-count">' + I18N.empty + "</p>"; return; }
    var groups = {}, order = [];
    ids.forEach(function (id) { var it = byId[id]; if (!groups[it.spotId]) { groups[it.spotId] = []; order.push(it.spotId); } groups[it.spotId].push(it); });
    box.innerHTML = '<p class="result-count">' + I18N.summary(ids.length, order.length) + "</p>" + order.map(function (sid) {
      var its = groups[sid], s = its[0], closedToday = (s.closed || []).indexOf(today) >= 0;
      var jpSpot = LANG === "ko" ? '<span class="jp" lang="ja">' + __esc(s.spotJp) + "</span>" : "";
      return '<article class="spot c-' + s.city + '"><div class="spot-head"><div><h3><a href="' + s.spotUrl + '">' + __esc(s.spot) + "</a>" + jpSpot + "</h3>" +
        '<p class="where">' + I18N.hours + "：" + __esc(s.hours) + ' ・ <a href="' + s.gmaps + '" target="_blank" rel="noopener">' + I18N.gmaps + " ↗</a></p>" +
        (closedToday ? '<p class="hours"><span class="closed-badge">' + I18N.closedToday(I18N.week[today]) + "</span></p>" : "") + "</div></div>" +
        '<ul class="items">' + its.map(function (it) {
          var jp = LANG === "ko" ? ' <span class="jp" lang="ja">' + __esc(it.jp) + "</span>" : "";
          return '<li><a href="' + it.url + '">' + __esc(it.name) + "</a>" + '<span class="price">' + __esc(it.price || I18N.priceAsk) + "</span>" +
            '<button type="button" class="fav" data-fav="' + it.id + '">♥</button>' +
            '<span class="sub">' + (it.keep ? I18N.keep + " " + __esc(it.keep) : "") + jp + "</span></li>";
        }).join("") + "</ul></article>";
    }).join("");
    Favs.paint();
  }
  window.__renderFavList = render;
  var armed = false;
  clear.addEventListener("click", function () {
    if (!armed) { armed = true; clear.textContent = I18N.clearConfirm; setTimeout(function () { armed = false; clear.textContent = I18N.clear; }, 4000); return; }
    armed = false; clear.textContent = I18N.clear; Favs.clear(); render();
  });
  render();
})();
