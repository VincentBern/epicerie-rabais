#!/usr/bin/env python3
"""Génère le site statique (GitHub Pages) à partir des fichiers data/AAAA-MM-JJ.json.

Usage: python3 build_page.py
Produit:
  - index.html: l'application complète (toutes les semaines sont intégrées dans la page;
    le choix des épiceries, la recherche et l'historique des prix se font côté navigateur)
  - archive/AAAA-MM-JJ.html: simples redirections vers index.html#AAAA-MM-JJ (anciens liens)

Une semaine = un fichier JSON: {start, end, comment, items: [{p, cat, id?, <épicerie>: offre}]}
où "rec": true marque un produit recommandé (filtre « Recommandés » de la page; sans aucun "rec" dans une semaine, tout est affiché)
et <épicerie> est l'une des clés de STORES (maxi, iga, metro, provigo, superc, adonis)
et offre = {price, unit?, regular?, note?}. Le champ "best" des anciennes données est ignoré:
le meilleur prix est recalculé dans le navigateur selon les épiceries choisies.
L'historique d'un aliment relie les semaines par le nom du produit (p), ou par "id" s'il est fourni.
"""
import glob
import json
import os
import re
import unicodedata

from categories import CATEGORIES, classify

ROOT = os.path.dirname(os.path.abspath(__file__))

# Ordre = ordre d'affichage. Couleurs: palette catégorielle validée (clair / sombre),
# la couleur suit l'épicerie, jamais son rang.
STORES = [
    {"id": "maxi", "name": "Maxi", "light": "#2a78d6", "dark": "#3987e5"},
    {"id": "iga", "name": "IGA", "light": "#eb6834", "dark": "#d95926"},
    {"id": "metro", "name": "Metro", "light": "#1baf7a", "dark": "#199e70"},
    {"id": "provigo", "name": "Provigo", "light": "#eda100", "dark": "#c98500"},
    {"id": "superc", "name": "Super C", "light": "#e87ba4", "dark": "#d55181"},
    {"id": "adonis", "name": "Adonis", "light": "#008300", "dark": "#008300"},
]
META_KEYS = {"p", "cat", "id", "best", "rec"}

CSS = """
:root{--bg:#fff;--fg:#1d1d1b;--muted:#6b6b66;--line:#e3e1da;--panel:#f6f5f0;--best:#1a7f4b;--accent:#1d1d1b;--accent-fg:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#1b1b19;--fg:#f1efe8;--muted:#a3a29a;--line:#333330;--panel:#252523;--best:#5fcf93;--accent:#f1efe8;--accent-fg:#1b1b19}}
__STORECSS__
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html.lock{overflow:hidden}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:560px;margin:0 auto;padding:16px 12px 48px}
h1{font-size:20px;margin:4px 0 2px}
h2{font-size:15px;margin:18px 0 8px}
button{font:inherit;color:inherit;cursor:pointer}
.sub{color:var(--muted);font-size:14px;margin:0 0 12px}
.lbl{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);margin:14px 0 6px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{display:inline-flex;align-items:center;gap:7px;min-height:44px;padding:0 14px;border:1.5px solid var(--line);border-radius:22px;background:var(--bg)}
.chip[aria-pressed=true]{border-color:var(--accent);background:var(--panel);font-weight:600}
.chip .n{font-size:12px;color:var(--muted);font-weight:400}
.chip.empty:not([aria-pressed=true]){color:var(--muted)}
.status{font-size:13px;color:var(--muted);margin:8px 0 0}
.status:empty{display:none}
.weeknav{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:12px 0 8px}
.weeknav button{width:44px;height:44px;border:1.5px solid var(--line);border-radius:22px;background:var(--bg);font-size:20px;line-height:1}
.weeknav button:disabled{opacity:.35;cursor:default}
.weeknav .wl{flex:1;text-align:center;font-weight:600;font-size:15px}
.search{width:100%;height:44px;padding:0 14px;border:1.5px solid var(--line);border-radius:22px;background:var(--bg);color:var(--fg);font:16px system-ui,sans-serif}
.count{font-size:13px;color:var(--muted);margin:10px 0 4px}
.modes{display:flex;gap:8px;margin:10px 0 0}
.modes .chip{flex:1;justify-content:center;padding:0 8px}
.star{color:var(--best);font-size:13px}
.pct{display:inline-block;margin-left:6px;padding:0 6px;border-radius:9px;background:var(--panel);border:1px solid var(--line);color:var(--best);font-size:12px;font-weight:600;white-space:nowrap}
table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:15px}
th,td{text-align:left;padding:9px 4px;border-bottom:1px solid var(--line);vertical-align:top}
thead th{position:sticky;top:0;z-index:2;background:var(--bg);font-size:12px;color:var(--muted);font-weight:600;vertical-align:bottom;overflow-wrap:anywhere}
th.s,td.pc{text-align:right}
th.s svg{display:block;margin:0 0 3px auto}
tr.cat td{background:var(--panel);padding:0;text-align:left}
button.catbtn{display:flex;align-items:center;gap:8px;width:100%;min-height:44px;padding:4px 10px 4px 6px;border:0;background:none;text-align:left;font-size:15px;font-weight:600}
button.catbtn .chev{flex:none;width:9px;height:9px;margin:0 5px 0 4px;border:solid var(--muted);border-width:0 2px 2px 0;transform:rotate(-45deg)}
button.catbtn[aria-expanded=true] .chev{transform:translateY(-2px) rotate(45deg)}
button.catbtn .cn{flex:1}
button.catbtn .n{font-size:13px;font-weight:400;color:var(--muted);font-variant-numeric:tabular-nums}
.catbar{display:flex;justify-content:flex-end}
.catbar button{min-height:44px;padding:0 6px;border:0;background:none;font-size:14px;color:var(--muted);text-decoration:underline;text-underline-offset:3px}
tbody tr:not(.cat){cursor:pointer}
button.prod{border:0;background:none;padding:0;text-align:left;line-height:1.3;font-size:15px;overflow-wrap:anywhere}
td.pc{white-space:nowrap}
.pr{font-variant-numeric:tabular-nums}
.pr sup{color:var(--muted)}
.un,.rg{display:block;font-size:11px;color:var(--muted)}
.rg{text-decoration:line-through}
td.best .pr{font-weight:700;color:var(--best)}
td.none{color:var(--muted)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.empty-msg{color:var(--muted);padding:16px 0}
.legend{margin-top:16px;font-size:13px;color:var(--muted)}
.legend p{margin:6px 0}
dialog{border:0;padding:0;width:100%;max-width:560px;margin:auto auto 0;border-radius:18px 18px 0 0;background:var(--bg);color:var(--fg);max-height:88vh;max-height:88dvh;overflow:hidden}
dialog[open]{display:flex;flex-direction:column}
dialog::backdrop{background:rgba(0,0,0,.5)}
.sheet-head{display:flex;align-items:flex-start;gap:8px;padding:14px 12px 8px 16px;border-bottom:1px solid var(--line)}
.sheet-head h2{flex:1;margin:0;font-size:18px;line-height:1.25}
.sheet-head .cat{font-size:12px;color:var(--muted);font-weight:400;display:block;margin-top:2px;text-transform:uppercase;letter-spacing:.04em}
.x{width:44px;height:44px;border:0;background:none;font-size:26px;line-height:1;flex:none}
.sheet-body{overflow-y:auto;padding:4px 16px 28px;overscroll-behavior:contain}
.row{display:flex;align-items:baseline;gap:8px;padding:9px 0;border-bottom:1px solid var(--line)}
.row .nm{display:flex;align-items:center;gap:7px;flex:1}
.row .note{display:block;font-size:12px;color:var(--muted)}
.row .v{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.row .v small{font-weight:400;color:var(--muted)}
.badge{display:inline-block;font-size:11px;font-weight:600;color:var(--best);border:1px solid var(--best);border-radius:10px;padding:0 7px;margin-left:6px;white-space:nowrap}
.hint{color:var(--muted);font-size:14px;margin:8px 0}
.readout{min-height:44px;font-size:13px;margin:6px 0 2px}
.readout b{display:block;font-size:13px}
.readout span{display:inline-flex;align-items:center;gap:5px;margin-right:12px;white-space:nowrap}
svg.chart{width:100%;height:auto;display:block;touch-action:pan-y}
svg.chart text{fill:var(--muted);font-size:10px;font-family:system-ui,sans-serif}
.mini{width:100%;border-collapse:collapse;font-size:13px;margin-top:8px}
.mini th,.mini td{padding:6px 3px;font-size:13px;position:static;background:none;text-transform:none;letter-spacing:0}
.mini th{color:var(--muted);font-weight:600}
.mini td:first-child,.mini th:first-child{text-align:left}
.mini td,.mini th{text-align:right}
details summary{cursor:pointer;min-height:44px;display:flex;align-items:center;font-size:14px}
@media(min-width:1000px){
  main{max-width:1240px;display:grid;grid-template-columns:300px minmax(0,1fr);gap:0 40px;align-items:start;padding:28px 28px 64px}
  .side{position:sticky;top:20px;max-height:calc(100dvh - 40px);overflow-y:auto;padding-right:4px}
  .side h1{font-size:24px}
  .content{min-width:0}
  .count{margin-top:14px}
  table{font-size:16px}
  th,td{padding:11px 8px}
  thead th{top:0}
  tbody tr:not(.cat):hover td{background:var(--panel)}
  button.prod{font-size:16px}
  .legend{max-width:720px}
  /* fiche produit: panneau à droite au lieu de la feuille du bas */
  dialog{margin:0 0 0 auto;height:100dvh;max-height:100dvh;max-width:540px;border-radius:0}
  .sheet-body{padding:8px 24px 40px}
}
"""

JS = r"""
(function(){
var D = __DATA__;
var STORES = D.stores, WEEKS = D.weeks;           // WEEKS: plus récente d'abord
var BYID = {}; STORES.forEach(function(s){ BYID[s.id] = s; });
var MAX = window.matchMedia && window.matchMedia("(min-width:1000px)").matches ? 6 : 4;                                       // épiceries affichées à la fois (lisibilité sur téléphone)
var MONTHS = ["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."];
var KEY = "epicerie.stores";
var SHAPES = [[0,0],[4,45],[3,-90],[4,0],[3,90],[6,0]]; // cercle, carré, triangle, losange, triangle inversé, hexagone

function $(s){ return document.querySelector(s); }
function fmtD(iso){ var p = iso.split("-"); return (+p[2]) + " " + MONTHS[+p[1]-1]; }
function fmtRange(a,b){ var x=a.split("-"), y=b.split("-");
  return (x[1]===y[1]) ? (+x[2]) + " au " + (+y[2]) + " " + MONTHS[+y[1]-1] : fmtD(a) + " au " + fmtD(b); }
function money(n){ return n.toFixed(2).replace(".", ","); }
function norm(s){ return s.replace(/œ/g,"oe").replace(/Œ/g,"oe").normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase(); }
function slug(s){ return norm(s).replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,""); }
function keyOf(it){ return it.id || slug(it.p); }

function h(tag, attrs){
  var e = document.createElement(tag), k, i, kids = Array.prototype.slice.call(arguments, 2);
  for (k in (attrs||{})){
    if (k === "class") e.className = attrs[k];
    else if (k.slice(0,2) === "on") e.addEventListener(k.slice(2), attrs[k]);
    else e.setAttribute(k, attrs[k]);
  }
  (function add(list){ list.forEach(function(c){
    if (c == null || c === false) return;
    if (Array.isArray(c)) return add(c);
    e.append(c.nodeType ? c : document.createTextNode(String(c)));
  }); })(kids);
  return e;
}
var NS = "http://www.w3.org/2000/svg";
function s(tag, attrs){
  var e = document.createElementNS(NS, tag), k;
  for (k in (attrs||{})) e.setAttribute(k, attrs[k]);
  for (var i = 2; i < arguments.length; i++) if (arguments[i] != null) e.append(arguments[i].nodeType ? arguments[i] : document.createTextNode(String(arguments[i])));
  return e;
}

/* Marqueur: forme + couleur propres à chaque épicerie (jamais la couleur seule) */
function shape(store, cx, cy, r){
  var idx = STORES.indexOf(store), sh = idx < 0 ? [0,0] : SHAPES[idx % SHAPES.length], fill = "fill:var(--c-" + store.id + ");stroke:var(--bg);stroke-width:2";
  if (sh[0] === 0) return s("circle", {cx:cx, cy:cy, r:r, style:fill});
  var pts = [], n = sh[0], rot = sh[1] * Math.PI / 180, rr = sh[0] === 4 && sh[1] === 45 ? r * 1.05 : r * 1.2;
  for (var i = 0; i < n; i++){ var a = rot + i * 2 * Math.PI / n; pts.push((cx + rr*Math.cos(a)).toFixed(1) + "," + (cy + rr*Math.sin(a)).toFixed(1)); }
  return s("polygon", {points: pts.join(" "), style: fill});
}
function icon(store, size){
  var r = size / 2 - 1.5;
  return s("svg", {width:size, height:size, viewBox:"0 0 " + size + " " + size, "aria-hidden":"true", style:"flex:none"}, shape(store, size/2, size/2, r));
}

/* Prix: on ne compare que des unités compatibles ($/lb et $/kg se convertissent) */
function kind(o){
  var u = o.unit || "$";
  if (u === "$/lb") return {k:"w", v:o.price * 2.20462};
  if (u === "$/kg") return {k:"w", v:o.price};
  return {k:u, v:o.price};
}
function toUnit(o, unit){
  var u = o.unit || "$";
  if (u === unit) return o.price;
  if (u === "$/lb" && unit === "$/kg") return o.price * 2.20462;
  if (u === "$/kg" && unit === "$/lb") return o.price / 2.20462;
  return null;
}
function has(o){ return !!o && o.price != null; }

function bests(it, ids){
  var arr = [];
  if (ids.length < 2) return {};
  ids.forEach(function(id){ if (has(it[id])) arr.push([id, kind(it[id])]); });
  if (!arr.length) return {};
  var k = arr[0][1].k;
  if (arr.some(function(a){ return a[1].k !== k; })) return {};
  var min = Math.min.apply(null, arr.map(function(a){ return a[1].v; }));
  var win = arr.filter(function(a){ return Math.abs(a[1].v - min) < 0.005; });
  if (arr.length > 1 && win.length > 1) return {};       // égalité: aucun gagnant
  var r = {}; r[win[0][0]] = true; return r;
}

/* ---------- état ---------- */
var REC_KEY = "epicerie.recOnly";
var SORT_KEY = "epicerie.sortPct";
var sel = loadSel(), q = "", wi = 0, statusTimer, recOnly = loadRec(), sortPct = loadSort();
function loadSort(){ try { return localStorage.getItem(SORT_KEY) === "1"; } catch (e) { return false; } }
function saveSort(){ try { localStorage.setItem(SORT_KEY, sortPct ? "1" : "0"); } catch (e) {} }
function renderSort(){
  $("#sortCat").setAttribute("aria-pressed", String(!sortPct));
  $("#sortPct").setAttribute("aria-pressed", String(sortPct));
}
/* % de rabais d'un produit: le plus gros parmi les épiceries choisies (prix vs prix régulier de la même offre) */
function discount(it, cs){
  var best = null;
  cs.forEach(function(c){
    var o = it[c.id];
    if (has(o) && o.regular != null && o.regular > 0 && o.price >= 0 && o.price < o.regular){
      var d = 1 - o.price / o.regular;
      if (best === null || d > best) best = d;
    }
  });
  return best;
}
function loadRec(){ try { return localStorage.getItem(REC_KEY) !== "0"; } catch (e) { return true; } }
function saveRec(){ try { localStorage.setItem(REC_KEY, recOnly ? "1" : "0"); } catch (e) {} }
function renderMode(){
  $("#modeRec").setAttribute("aria-pressed", String(recOnly));
  $("#modeAll").setAttribute("aria-pressed", String(!recOnly));
}
function loadSel(){
  try {
    var a = JSON.parse(localStorage.getItem(KEY));
    if (Array.isArray(a)){ var ok = a.filter(function(id){ return BYID[id]; }).slice(0, MAX); if (ok.length) return ok; }
  } catch (e) {}
  return ["maxi", "iga"];
}
function saveSel(){ try { localStorage.setItem(KEY, JSON.stringify(sel)); } catch (e) {} }
function say(msg){
  var el = $("#status"); el.textContent = msg; clearTimeout(statusTimer);
  if (msg) statusTimer = setTimeout(function(){ el.textContent = ""; }, 4000);
}
function cols(){ return STORES.filter(function(st){ return sel.indexOf(st.id) >= 0; }); }

/* catégories repliées ou dépliées: choix mémorisé séparément pour « Recommandés » (dépliées au départ)
   et « Tous les spéciaux » (repliées au départ, la liste est longue) */
var CAT_KEY = "epicerie.cats", catOpen = loadCats();
function loadCats(){
  try { var o = JSON.parse(localStorage.getItem(CAT_KEY)); if (o && o.rec && o.all) return o; } catch (e) {}
  return {rec:{}, all:{}};
}
function saveCats(){ try { localStorage.setItem(CAT_KEY, JSON.stringify(catOpen)); } catch (e) {} }
function isOpen(mode, c){ var v = catOpen[mode][c]; return v == null ? mode === "rec" : v; }

/* index: semaine -> clé de produit -> produit */
var IDX = {};
WEEKS.forEach(function(w){ var m = {}; w.items.forEach(function(it){ (m[keyOf(it)] = m[keyOf(it)] || []).push(it); }); IDX[w.start] = m; });
var ALL = {id:"all", name:"Meilleur prix"};   // courbe globale: toutes épiceries confondues

function initWeek(){
  var hsh = location.hash.replace("#", "");
  for (var i = 0; i < WEEKS.length; i++) if (WEEKS[i].start === hsh) return i;
  return 0;
}

/* ---------- en-tête: épiceries + semaine ---------- */
function renderChips(){
  var wk = WEEKS[wi], box = $("#chips"); box.textContent = "";
  var missing = [];
  STORES.forEach(function(st){
    var n = wk.items.filter(function(it){ return has(it[st.id]); }).length;
    var on = sel.indexOf(st.id) >= 0;
    if (on && !n) missing.push(st.name);
    box.append(h("button", {type:"button", "class":"chip" + (n ? "" : " empty"), "aria-pressed":String(on),
      onclick:function(){ toggle(st.id); }},
      icon(st, 12), st.name, h("span", {"class":"n"}, n ? String(n) : "—")));
  });
  $("#nodata").textContent = missing.length ? "Pas encore de données cette semaine pour : " + missing.join(", ") + "." : "";
}
function toggle(id){
  var i = sel.indexOf(id);
  if (i >= 0){
    if (sel.length === 1){ say("Garde au moins une épicerie."); return; }
    sel.splice(i, 1);
  } else {
    if (sel.length >= MAX){ say("Maximum " + MAX + " épiceries à la fois pour garder le tableau lisible. Retires-en une d'abord."); return; }
    sel.push(id);
  }
  saveSel(); renderChips(); renderTable();
}
function renderWeek(){
  var wk = WEEKS[wi];
  $("#wlabel").textContent = "Semaine du " + fmtRange(wk.start, wk.end);
  $("#older").disabled = wi >= WEEKS.length - 1;
  $("#newer").disabled = wi <= 0;
  $("#comment").textContent = wk.comment || "";
  if (wi === 0) history.replaceState(null, "", location.pathname + location.search);
  else history.replaceState(null, "", "#" + wk.start);
}
function go(d){ wi = Math.min(WEEKS.length - 1, Math.max(0, wi + d)); renderWeek(); renderChips(); renderTable(); }

/* ---------- tableau comparatif ---------- */
function cell(o, best){
  var td = h("td", {"class":"pc" + (best ? " best" : "") + (has(o) ? "" : " none")});
  if (!has(o)){ td.textContent = "—"; td.append(h("span", {"class":"sr"}, "pas de prix")); return td; }
  td.append(h("span", {"class":"pr"}, money(o.price), o.note ? h("sup", null, "*") : null));
  if (o.unit && o.unit !== "$") td.append(h("span", {"class":"un"}, o.unit));
  if (o.regular != null) td.append(h("span", {"class":"rg"}, "rég. " + money(o.regular)));
  return td;
}
function renderTable(){
  var wk = WEEKS[wi], cs = cols(), nq = norm(q.trim()), box = $("#tableBox"), hidden = 0, shown = 0, groups = [], lowrec = 0;
  // Filtre « Recommandés »: seulement sans recherche, et seulement si la semaine contient des produits marqués
  var useRec = recOnly && !nq && wk.items.some(function(it){ return it.rec; });
  box.textContent = "";
  var nodisc = 0;
  wk.items.forEach(function(it){
    if (!cs.some(function(c){ return has(it[c.id]); })){ hidden++; return; }
    if (nq && norm(it.p).indexOf(nq) < 0) return;
    if (useRec && !it.rec){ lowrec++; return; }
    shown++;
    if (sortPct){
      var dd = discount(it, cs); if (dd === null) nodisc++;
      if (!groups.length) groups.push({c:null, items:[]});
      groups[0].items.push(it); return;
    }
    var c = it.cat || "Autres", g = groups.filter(function(x){ return x.c === c; })[0];
    if (!g){ g = {c:c, items:[]}; groups.push(g); }
    g.items.push(it);
  });
  if (!sortPct) groups.sort(function(a, b){ return D.cats.indexOf(a.c) - D.cats.indexOf(b.c); });
  if (sortPct && groups.length){
    // plus gros % d'abord; sans prix régulier à la fin (ordre de la circulaire conservé)
    var ranked = groups[0].items.map(function(it, i){ return {it:it, d:discount(it, cs), i:i}; });
    ranked.sort(function(a, b){
      if ((a.d === null) !== (b.d === null)) return a.d === null ? 1 : -1;
      return (b.d || 0) - (a.d || 0) || a.i - b.i;
    });
    groups[0].items = ranked.map(function(r){ return r.it; });
  }
  $("#count").textContent = shown + (shown > 1 ? " produits" : " produit") +
    (sortPct && nodisc ? " · " + nodisc + " sans prix régulier, à la fin" : "") +
    (lowrec ? " · " + lowrec + " autres spéciaux masqués" : "") +
    (hidden && !nq ? " · " + hidden + " sans prix dans tes épiceries" : "") +
    (nq && recOnly ? " · recherche dans tous les spéciaux" : "");
  if (!shown){
    box.append(h("p", {"class":"empty-msg"}, nq ? "Aucun résultat pour « " + q.trim() + " »."
      : useRec ? "Aucun spécial recommandé pour tes épiceries cette semaine. Touche « Tous les spéciaux » pour tout voir."
      : "Aucun prix cette semaine pour tes épiceries. Essaie d'en ajouter une autre."));
    return;
  }
  var w = cs.length <= 2 ? 27 : cs.length === 3 ? 22 : cs.length === 4 ? 18 : cs.length === 5 ? 15 : 13;
  var colgroup = h("colgroup", null, h("col"), cs.map(function(){ return h("col", {style:"width:" + w + "%"}); }));
  var head = h("tr", null, h("th", null, "Produit"), cs.map(function(c){ return h("th", {"class":"s"}, icon(c, 12), c.name); }));
  // Une recherche déplie toujours tout, sans toucher aux choix mémorisés
  var mode = useRec ? "rec" : "all", bodies = [], sections = [];
  var allBtn = h("button", {type:"button", onclick:function(){
    var open = !sections.every(function(x){ return x.open; });
    sections.forEach(function(x){ x.set(open); }); syncAll();
  }});
  function syncAll(){ allBtn.textContent = sections.every(function(x){ return x.open; }) ? "Tout replier" : "Tout déplier"; }
  groups.forEach(function(g, gi){
    var body = h("tbody", {id:"cat" + gi});
    if (g.c !== null){
      var btn = h("button", {type:"button", "class":"catbtn", "aria-controls":"cat" + gi, onclick:function(){ sec.set(!sec.open); syncAll(); }},
        h("span", {"class":"chev", "aria-hidden":"true"}), h("span", {"class":"cn"}, g.c), h("span", {"class":"n"}, String(g.items.length)));
      var sec = {open:nq ? true : isOpen(mode, g.c),
        show:function(){ btn.setAttribute("aria-expanded", String(sec.open)); body.hidden = !sec.open; },
        set:function(v){ sec.open = v; if (!nq){ catOpen[mode][g.c] = v; saveCats(); } sec.show(); }};
      sec.show(); sections.push(sec);
      bodies.push(h("tbody", null, h("tr", {"class":"cat"}, h("td", {colspan:String(cs.length + 1)}, btn))));
    }
    bodies.push(body);
    g.items.forEach(function(it){
      var b = bests(it, cs.map(function(c){ return c.id; }));
      var tr = h("tr", {onclick:function(){ openSheet(it); }},
        h("td", null, h("button", {type:"button", "class":"prod", "aria-haspopup":"dialog",
          onclick:function(e){ e.stopPropagation(); openSheet(it); }},
          it.rec && !useRec ? h("span", {"class":"star"}, "★ ") : null, it.p,
          sortPct && discount(it, cs) !== null ? h("span", {"class":"pct"}, "−" + Math.round(discount(it, cs) * 100) + " %") : null)),
        cs.map(function(c){ return cell(it[c.id], !!b[c.id]); }));
      body.append(tr);
    });
  });
  if (sections.length > 1){ syncAll(); box.append(h("div", {"class":"catbar"}, allBtn)); }
  box.append(h("table", null, colgroup, h("thead", null, head), bodies));
}

/* ---------- fiche produit + historique ---------- */
var dlg = $("#sheet"), sheetBody = $("#sheetBody");
$("#sheetClose").addEventListener("click", function(){ dlg.close(); });
dlg.addEventListener("click", function(e){ if (e.target === dlg) dlg.close(); });
dlg.addEventListener("close", function(){ document.documentElement.classList.remove("lock"); });

function unitLabel(pk){ return pk === "g" ? "$/100 g" : pk === "ml" ? "$/100 ml" : "$/unité"; }
function mu(n){ return n.toFixed(2).replace(".", ","); }   // prix normalisés arrondis au cent

/* Historique global: même aliment (id canonique) malgré marques et formats, prix ramené au 100 g / 100 ml / unité,
   meilleur prix de la semaine toutes épiceries confondues + une courbe par épicerie choisie. */
function history_(it, cs){
  var k = keyOf(it), chron = WEEKS.slice().reverse(), pk = null, names = {};
  cs.concat(STORES.filter(function(st){ return cs.indexOf(st) < 0; })).forEach(function(st){
    var o = it[st.id]; if (!pk && has(o) && o.pu != null) pk = o.pk;
  });
  WEEKS.forEach(function(w){ (IDX[w.start][k] || []).forEach(function(p){ names[p.p] = 1; }); });
  if (!pk) return {pk:null, rows:[], names:Object.keys(names)};
  var rows = chron.map(function(w){
    var r = {week:w, vals:{}, all:null, approx:false};
    (IDX[w.start][k] || []).forEach(function(p){
      STORES.forEach(function(st){
        var o = p[st.id];
        if (!has(o) || o.pu == null || o.pk !== pk) return;
        if (r.vals[st.id] == null || o.pu < r.vals[st.id]) r.vals[st.id] = o.pu;
        if (o.ax) r.approx = true;
      });
    });
    STORES.forEach(function(st){ var v = r.vals[st.id]; if (v != null && (r.all == null || v < r.all)) r.all = v; });
    return r;
  });
  var first = -1, last = -1;
  rows.forEach(function(r, i){ if (r.all != null){ if (first < 0) first = i; last = i; } });
  return {pk:pk, rows: first < 0 ? [] : rows.slice(first, last + 1), names:Object.keys(names)};
}
function openSheet(it){
  var cs = cols(), wk = WEEKS[wi], H = history_(it, cs);
  sheetBody.textContent = "";
  $("#sheetTitle").textContent = it.p;
  $("#sheetCat").textContent = it.cat || "";

  sheetBody.append(h("h2", null, "Semaine du " + fmtRange(wk.start, wk.end)));
  cs.forEach(function(c){
    var o = it[c.id];
    sheetBody.append(h("div", {"class":"row"},
      h("div", {"class":"nm"}, icon(c, 14), h("div", null, c.name, has(o) && o.note ? h("span", {"class":"note"}, o.note) : null)),
      has(o) ? h("div", {"class":"v"}, money(o.price) + " $", o.unit && o.unit !== "$" ? h("small", null, " " + o.unit.replace("$", "")) : null,
        o.regular != null ? h("small", null, h("br"), "rég. " + money(o.regular) + " $") : null,
        o.pu != null ? h("small", null, h("br"), (o.ax ? "≈ " : "") + mu(o.pu) + " " + unitLabel(o.pk)) : null)
      : h("div", {"class":"v", style:"font-weight:400;color:var(--muted)"}, "—")));
  });

  sheetBody.append(h("h2", null, "Historique du prix"));
  var rows = H.rows;
  if (!H.pk){
    sheetBody.append(h("p", {"class":"hint"}, "Format de l'emballage inconnu : impossible de ramener le prix au 100 g, donc pas d'historique comparable pour cet aliment."));
  } else if (rows.length < 2){
    sheetBody.append(h("p", {"class":"hint"}, "Une seule semaine de prix pour cet aliment (tous formats, toutes épiceries). Il n'était pas en rabais avant, ou son format n'était pas connu."));
  } else {
    var series = [{store:ALL, vals:rows.map(function(r){ return r.all; }), all:true}].concat(cs.map(function(c){
      return {store:c, vals:rows.map(function(r){ return r.vals[c.id] != null ? r.vals[c.id] : null; })};
    }).filter(function(x){ return x.vals.some(function(v){ return v != null; }); }));
    var approx = rows.some(function(r){ return r.approx; });
    sheetBody.append(h("p", {"class":"hint"}, "Meilleur prix toutes épiceries confondues, marques et formats regroupés, en " + unitLabel(H.pk) + " · " + rows.length + " semaines." + (approx ? " Certains formats sont des fourchettes: prix approximatif." : "")));
    sheetBody.append(chart(series, rows, H.pk));
    sheetBody.append(stats(series, rows, wk));
    sheetBody.append(weekTable(rows, series));
  }
  if (H.names.length > 1) sheetBody.append(h("details", null, h("summary", null, "Produits regroupés (" + H.names.length + ")"), h("p", {"class":"hint"}, H.names.join(" · "))));
  document.documentElement.classList.add("lock");
  dlg.showModal();
  sheetBody.scrollTop = 0;
}
function stats(series, rows, wk){
  var tb = h("tbody"), cur_i = -1;
  rows.forEach(function(r, i){ if (r.week.start === wk.start) cur_i = i; });
  series.forEach(function(sr){
    var v = sr.vals.filter(function(x){ return x != null; }), cur = cur_i >= 0 ? sr.vals[cur_i] : null;
    var min = Math.min.apply(null, v), avg = v.reduce(function(a, b){ return a + b; }, 0) / v.length;
    var low = cur != null && v.length >= 2 && cur <= min + 0.00005;
    tb.append(h("tr", null,
      h("td", null, h("span", {"class":"nm", style:"display:inline-flex;align-items:center;gap:6px"}, icon(sr.store, 12), sr.store.name)),
      h("td", null, cur != null ? mu(cur) : "—", low ? h("span", {"class":"badge"}, "au plus bas") : null),
      h("td", null, mu(min)), h("td", null, mu(avg)), h("td", null, String(v.length))));
  });
  return h("table", {"class":"mini"}, h("thead", null, h("tr", null, h("th", null, "Épicerie"), h("th", null, "Cette sem."), h("th", null, "Plus bas"), h("th", null, "Moyenne"), h("th", null, "Sem."))), tb);
}
function weekTable(rows, series){
  var tb = h("tbody");
  rows.slice().reverse().forEach(function(r){
    tb.append(h("tr", null, h("td", null, fmtD(r.week.start)),
      series.map(function(sr){ var j = rows.indexOf(r), v = sr.vals[j]; return h("td", null, v != null ? mu(v) : "—"); })));
  });
  return h("details", null, h("summary", null, "Voir les prix semaine par semaine"),
    h("table", {"class":"mini"}, h("thead", null, h("tr", null, h("th", null, "Semaine du"),
      series.map(function(sr){ return h("th", null, sr.store.name); }))), tb));
}
function niceTicks(lo, hi){
  var span = hi - lo;
  if (span < 0.02){ lo -= 0.01; hi += 0.01; span = hi - lo; }
  var raw = span / 3, pow = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / pow;
  var step = Math.max(0.01, (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * pow);
  var t0 = Math.max(0, Math.floor(lo / step + 1e-9) * step), t1 = Math.ceil(hi / step - 1e-9) * step, out = [];
  for (var v = t0; v <= t1 + step / 2; v += step) out.push(Math.round(v * 10000) / 10000);
  return out;
}
function chart(series, rows, unit){
  var W = 320, Hh = 180, L = 40, R = 14, T = 14, B = 28, n = rows.length;
  var all = [].concat.apply([], series.map(function(x){ return x.vals.filter(function(v){ return v != null; }); }));
  var tk = niceTicks(Math.min.apply(null, all), Math.max.apply(null, all)), lo = tk[0], hi = tk[tk.length - 1];
  function X(j){ return L + j * (W - L - R) / (n - 1); }
  function Y(v){ return T + (hi - v) / (hi - lo) * (Hh - T - B); }
  var svg = s("svg", {viewBox:"0 0 " + W + " " + Hh, "class":"chart", role:"img", "aria-label":"Courbe de l'historique des prix"});
  var gid = "g" + Math.floor(Math.random() * 1e6);
  svg.append(s("defs", null, s("linearGradient", {id:gid, x1:"0", y1:"0", x2:"0", y2:"1"},
    s("stop", {offset:"0", "stop-color":"var(--c-all)", "stop-opacity":".16"}), s("stop", {offset:"1", "stop-color":"var(--c-all)", "stop-opacity":"0"}))));
  tk.forEach(function(v){
    svg.append(s("line", {x1:L, x2:W - R, y1:Y(v), y2:Y(v), stroke:"var(--line)", "stroke-width":"1", opacity:".8"}));
    svg.append(s("text", {x:L - 6, y:Y(v) + 3, "text-anchor":"end"}, money(v)));
  });
  rows.forEach(function(r, j){
    if (n <= 6 || j === 0 || j === n - 1) svg.append(s("text", {x:X(j), y:Hh - 9, "text-anchor":j === 0 ? "start" : j === n - 1 ? "end" : "middle"}, fmtD(r.week.start)));
  });
  var xh = s("line", {y1:T, y2:Hh - B, stroke:"var(--muted)", "stroke-width":"1", "stroke-dasharray":"2 4", style:"display:none"});
  svg.append(xh);
  function pts(sr){ var o = []; sr.vals.forEach(function(v, j){ if (v != null) o.push([j, v]); }); return o; }
  function P(p){ return X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1); }
  // zone sous la courbe globale
  var g = series.filter(function(x){ return x.all; })[0];
  if (g){ var gp = pts(g); if (gp.length > 1) svg.append(s("path", {d:"M" + gp.map(P).join(" L") + " L" + X(gp[gp.length - 1][0]).toFixed(1) + " " + (Hh - B) + " L" + X(gp[0][0]).toFixed(1) + " " + (Hh - B) + " Z", fill:"url(#" + gid + ")"})); }
  // traits: d'abord les épiceries (fins), puis la courbe globale par-dessus; plein = semaines consécutives, pointillé = semaines sans rabais entre deux points
  series.slice().sort(function(a, b){ return (a.all ? 1 : 0) - (b.all ? 1 : 0); }).forEach(function(sr){
    var p = pts(sr), run = [], col = "var(--c-" + sr.store.id + ")", wd = sr.all ? 2.5 : 1.75;
    function flush(){ if (run.length > 1) svg.append(s("path", {d:"M" + run.map(P).join(" L"), fill:"none", style:"stroke:" + col, "stroke-width":wd, "stroke-linejoin":"round", "stroke-linecap":"round", opacity:sr.all ? "1" : ".9"})); run = []; }
    p.forEach(function(pt, i){
      if (i > 0 && pt[0] - p[i - 1][0] > 1){
        flush();
        svg.append(s("path", {d:"M" + P(p[i - 1]) + " L" + P(pt), fill:"none", style:"stroke:" + col, "stroke-width":sr.all ? 1.75 : 1.25, "stroke-dasharray":"1 5", "stroke-linecap":"round", opacity:".7"}));
      }
      run.push(pt);
    });
    flush();
  });
  series.slice().sort(function(a, b){ return (a.all ? 1 : 0) - (b.all ? 1 : 0); }).forEach(function(sr){
    sr.vals.forEach(function(v, j){ if (v != null) svg.append(shape(sr.store, X(j), Y(v), sr.all ? 4 : 3.5)); });
  });

  var readout = h("div", {"class":"readout", "aria-live":"polite"});
  function show(j){
    xh.setAttribute("x1", X(j)); xh.setAttribute("x2", X(j)); xh.style.display = "";
    readout.textContent = "";
    readout.append(h("b", null, "Semaine du " + fmtD(rows[j].week.start)));
    series.forEach(function(sr){
      var v = sr.vals[j];
      readout.append(h("span", null, icon(sr.store, 11), sr.store.name + " " + (v != null ? mu(v) : "—")));
    });
  }
  var hit = s("rect", {x:L - 10, y:0, width:W - L + 10, height:Hh, fill:"transparent"});
  function onPoint(e){
    var r = svg.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * W;
    show(Math.max(0, Math.min(n - 1, Math.round((x - L) / ((W - L - R) / (n - 1))))));
  }
  hit.addEventListener("pointermove", onPoint); hit.addEventListener("pointerdown", onPoint);
  svg.append(hit);
  show(n - 1);
  var wrap = h("div", null, readout, svg);
  return wrap;
}

/* ---------- démarrage ---------- */
$("#older").addEventListener("click", function(){ go(1); });
$("#newer").addEventListener("click", function(){ go(-1); });
$("#q").addEventListener("input", function(e){ q = e.target.value; renderTable(); });
$("#modeRec").addEventListener("click", function(){ recOnly = true; saveRec(); renderMode(); renderTable(); });
$("#modeAll").addEventListener("click", function(){ recOnly = false; saveRec(); renderMode(); renderTable(); });
$("#sortCat").addEventListener("click", function(){ sortPct = false; saveSort(); renderSort(); renderTable(); });
$("#sortPct").addEventListener("click", function(){ sortPct = true; saveSort(); renderSort(); renderTable(); });
wi = initWeek();
renderSort(); renderMode(); renderWeek(); renderChips(); renderTable();
})();
"""

PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rabais d'épicerie – région de Québec</title><style>__CSS__</style></head>
<body><main>
<aside class="side">
<h1>Rabais d'épicerie</h1>
<p class="sub">Circulaires de la semaine · région de Québec</p>

<div class="lbl" id="mystores">Mes épiceries</div>
<div class="chips" id="chips" role="group" aria-labelledby="mystores"></div>
<p class="status" id="status" role="status" aria-live="polite"></p>
<p class="status" id="nodata"></p>

<div class="weeknav">
  <button type="button" id="older" aria-label="Semaine précédente">‹</button>
  <div class="wl" id="wlabel"></div>
  <button type="button" id="newer" aria-label="Semaine suivante">›</button>
</div>

<input class="search" id="q" type="search" placeholder="Chercher un aliment (ex. poulet)" aria-label="Chercher un aliment" autocomplete="off">
<div class="modes" role="group" aria-label="Quels spéciaux afficher">
  <button type="button" class="chip" id="modeRec" aria-pressed="true">★ Recommandés</button>
  <button type="button" class="chip" id="modeAll" aria-pressed="false">Tous les spéciaux</button>
</div>
<div class="modes" role="group" aria-label="Ordre du tableau">
  <button type="button" class="chip" id="sortCat" aria-pressed="true">Par catégorie</button>
  <button type="button" class="chip" id="sortPct" aria-pressed="false">% de rabais ↓</button>
</div>
<div class="count" id="count"></div>
</aside>
<section class="content">
<div id="tableBox"><noscript><p class="empty-msg">Cette page demande JavaScript pour afficher le tableau.</p></noscript></div>

<div class="legend">
<p>★ Recommandés = les rabais qui valent vraiment la peine (bon rabais ou aliment de base à bas prix). « Tous les spéciaux » affiche l'ensemble des rabais relevés; la recherche fouille toujours dans tous les spéciaux.</p>
<p>Touche une catégorie pour la replier ou la déplier; ton choix est gardé sur cet appareil. Viandes et poissons nature surgelés restent avec les viandes et les poissons.</p>
<p>Tri « % de rabais »: le rabais est calculé entre le prix en spécial et le prix régulier indiqué dans la circulaire, pour la meilleure de tes épiceries choisies. Les produits sans prix régulier sont à la fin.</p>
<p>Touche un produit pour voir le détail et l'historique de son prix. En gras vert: le meilleur prix entre tes épiceries. * = note dans le détail (limite d'achat, prix membre, une seule source…). Prix en dollars; l'unité (/lb, /kg) est sous le prix.</p>
<p id="comment"></p>
<p>Prix tirés des circulaires et des sites des épiceries, à valider en magasin: ils peuvent varier selon la succursale. Projet personnel, non affilié à Maxi, IGA, Metro, Provigo, Super C ni Adonis.</p>
</div>
</section>
</main>

<dialog id="sheet" aria-labelledby="sheetTitle">
  <div class="sheet-head"><h2><span id="sheetTitle"></span><span class="cat" id="sheetCat"></span></h2><button type="button" class="x" id="sheetClose" aria-label="Fermer">×</button></div>
  <div class="sheet-body" id="sheetBody"></div>
</dialog>
<script>__JS__</script>
</body></html>
"""

REDIRECT = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0;url=../index.html#{start}">
<link rel="canonical" href="../index.html#{start}">
<title>Rabais d'épicerie</title></head>
<body><p><a href="../index.html#{start}">Voir la semaine du {start}</a></p></body></html>
"""


# ---------------------------------------------------------------------------
# Catalogue canonique: même aliment malgré les marques et les formats, prix normalisé
# ---------------------------------------------------------------------------
with open(os.path.join(ROOT, "canon.json"), encoding="utf-8") as _fh:
    CANON = json.load(_fh)
_ALIAS = {name: cid for cid, names in CANON["aliases"].items() for name in names}
_BRANDS = sorted(CANON["brands"], key=len, reverse=True)
_NUM = r"(\d+(?:[.,]\d+)?)"
_UNIT = r"(kg|lb|ml|g|l)"
_TO_BASE = {"g": ("g", 1.0), "kg": ("g", 1000.0), "lb": ("g", 453.592), "ml": ("ml", 1.0), "l": ("ml", 1000.0)}


def plain(s):
    s = s.replace("œ", "oe").replace("Œ", "oe").replace("’", "'")
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _f(x):
    return float(x.replace(",", "."))


def parse_size(text):
    """Format d'un emballage -> (quantité, genre, approx) ou None.
    genre: 'g' (grammes), 'ml' (millilitres) ou 'ea' (unités). approx=True si fourchette (milieu)."""
    t = plain(text or "")
    m = re.search(r"(\d+)(?:-(\d+))?\s*[x×]\s*" + _NUM + r"\s*" + _UNIT + r"\b", t)
    if m:
        n = (int(m.group(1)) + int(m.group(2))) / 2 if m.group(2) else int(m.group(1))
        kind, mult = _TO_BASE[m.group(4)]
        return (n * _f(m.group(3)) * mult, kind, bool(m.group(2)))
    m = re.search(_NUM + r"\s*" + _UNIT + r"?\s*[-/]\s*" + _NUM + r"\s*" + _UNIT + r"\b", t)
    if m:
        ub = m.group(4); ua = m.group(2) or ub
        if _TO_BASE[ua][0] == _TO_BASE[ub][0]:
            a = _f(m.group(1)) * _TO_BASE[ua][1]; b = _f(m.group(3)) * _TO_BASE[ub][1]
            return ((a + b) / 2, _TO_BASE[ub][0], True)
    m = re.search(_NUM + r"\s*" + _UNIT + r"\b", t)
    if m:
        kind, mult = _TO_BASE[m.group(2)]
        return (_f(m.group(1)) * mult, kind, False)
    m = re.search(r"\((?:sac de )?(\d+)\)", t) or re.search(r"\b(\d+)\s*un\b", t)
    if m:
        return (float(m.group(1)), "ea", False)
    return None


def clean_name(p):
    t = plain(p)
    t = re.sub(r"\([^)]*\)", " ", t)
    t = re.sub(r"\d+(?:-\d+)?\s*[x×]\s*" + _NUM + r"\s*" + _UNIT + r"\b", " ", t)
    t = re.sub(_NUM + r"\s*" + _UNIT + r"?\s*[-/]\s*" + _NUM + r"\s*" + _UNIT + r"\b", " ", t)
    t = re.sub(_NUM + r"\s*" + _UNIT + r"\b", " ", t)
    t = re.sub(r"\b\d+(?:-\d+)?\s*un\.?", " ", t)
    for b in _BRANDS:
        t = re.sub(r"(?<![\w'])" + re.escape(b) + r"(?![\w'])", " ", t)
    t = t.replace("sans nom", " ")
    t = re.sub(r"\s+", " ", re.sub(r"[,;]", " ", t)).strip(" -/")
    t = re.sub(r"\s+(de|du|a|ou|et|en)$", "", t)
    return t


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", plain(s)).strip("-")


def canon_id(p):
    c = clean_name(p)
    return _ALIAS.get(c) or slug(c) or slug(p)


def unit_price(o, pname):
    """Prix normalisé d'une offre: (valeur, genre, approx). 'g': $/100 g, 'ml': $/100 ml, 'ea': $/unité."""
    price = o.get("price")
    if price is None:
        return None
    u = o.get("unit", "$")
    if u == "$/lb":
        return (price / 4.53592, "g", False)
    if u == "$/kg":
        return (price / 10.0, "g", False)
    if u != "$":
        return None
    sz = parse_size(o.get("size") or pname)
    if not sz or sz[0] <= 0:
        return None
    qty, kind, approx = sz
    return (price / qty * (100.0 if kind in ("g", "ml") else 1.0), kind, approx)


def enrich(week, known):
    """Ajoute id canonique et prix normalisé (pu/pk) à chaque offre; ne modifie pas les fichiers data/.
    Remplace aussi `cat` par le rayon affiché (voir categories.py)."""
    for it in week["items"]:
        if not it.get("id"):
            it["id"] = canon_id(it["p"])
        it["cat"] = classify(it["p"], it.get("cat"), plain)
        for k in known:
            o = it.get(k)
            if isinstance(o, dict):
                up = unit_price(o, it["p"])
                if up:
                    o["pu"] = round(up[0], 4)
                    o["pk"] = up[1]
                    if up[2]:
                        o["ax"] = 1



def store_css():
    light = "".join(f"--c-{s['id']}:{s['light']};" for s in STORES)
    dark = "".join(f"--c-{s['id']}:{s['dark']};" for s in STORES)
    light += "--c-all:#1d1d1f;"
    dark += "--c-all:#f5f5f7;"
    return f":root{{{light}}}@media(prefers-color-scheme:dark){{:root{{{dark}}}}}"


def load_weeks():
    known = {s["id"] for s in STORES}
    weeks = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            w = json.load(fh)
        for it in w["items"]:
            for k in it:
                if k not in known and k not in META_KEYS:
                    print(f"Avertissement: clé inconnue '{k}' ({it.get('p')}) dans {os.path.basename(f)}")
        enrich(w, known)
        weeks.append(w)
    weeks.sort(key=lambda w: w["start"], reverse=True)
    return weeks


def report_ids(weeks):
    """Contrôle: regroupements par id et offres sans prix normalisé (python3 build_page.py --ids)."""
    names, miss = {}, {}
    for w in weeks:
        for it in w["items"]:
            names.setdefault(it["id"], set()).add(it["p"])
            for s in STORES:
                o = it.get(s["id"])
                if isinstance(o, dict) and "pu" not in o:
                    miss[it["p"]] = miss.get(it["p"], 0) + 1
    print("== id regroupant plusieurs noms ==")
    for k, v in sorted(names.items()):
        if len(v) > 1:
            print(f"{k}: {' | '.join(sorted(v))}")
    print("== offres sans prix normalisé (format inconnu) ==")
    for p, n in sorted(miss.items(), key=lambda x: -x[1]):
        print(f"{n} × {p}")


def report_cats(weeks):
    """Contrôle: produits de chaque rayon, toutes semaines confondues (python3 build_page.py --cats)."""
    by = {c: set() for c in CATEGORIES}
    for w in weeks:
        for it in w["items"]:
            by[it["cat"]].add(it["p"])
    for c, names in by.items():
        print(f"== {c} ({len(names)}) ==")
        print(" | ".join(sorted(names)))


def main():
    weeks = load_weeks()
    if "--cats" in __import__("sys").argv:
        report_cats(weeks)
    if "--ids" in __import__("sys").argv:
        report_ids(weeks)
    if not weeks:
        raise SystemExit("Aucune donnée dans data/")
    data = {"stores": [{"id": s["id"], "name": s["name"]} for s in STORES], "cats": CATEGORIES, "weeks": weeks}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    js = JS.replace("__DATA__", blob)
    css = CSS.replace("__STORECSS__", store_css())
    page = PAGE.replace("__CSS__", css).replace("__JS__", js)
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    os.makedirs(os.path.join(ROOT, "archive"), exist_ok=True)
    for w in weeks:
        with open(os.path.join(ROOT, "archive", f"{w['start']}.html"), "w", encoding="utf-8") as fh:
            fh.write(REDIRECT.format(start=w["start"]))
    open(os.path.join(ROOT, ".nojekyll"), "w").close()
    print(f"OK: {len(weeks)} semaine(s), plus récente: {weeks[0]['start']}")


if __name__ == "__main__":
    main()
