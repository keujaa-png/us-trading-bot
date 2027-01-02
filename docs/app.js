// Suivi des robots sur les comptes fictifs Alpaca et IBKR. Lecture seule : l'app ne contient aucune clé et ne peut passer aucun ordre.
import { createChart, AreaSeries, LineSeries, CrosshairMode } from "./lightweight-charts.js";

const DEPOT = "keujaa-png/us-trading-bot", BRUT = `https://raw.githubusercontent.com/${DEPOT}/donnees/etat.json`, API = `https://api.github.com/repos/${DEPOT}`;
const $ = i => document.getElementById(i), esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const store = { get(k, d) { try { const v = localStorage.getItem("robots." + k); return v === null ? d : JSON.parse(v) } catch { return d } }, set(k, v) { try { localStorage.setItem("robots." + k, JSON.stringify(v)) } catch {} } };
const ALPACA = {
  base: { n: "Dual Momentum", d: "Suit les secteurs les plus forts et la tendance du S&P 500 et du Nasdaq. Change en fin de mois, ou de semaine si la tendance tourne." },
  zone: { n: "Zone de bruit", d: "Parie sur la hausse (TQQQ) ou la baisse (SQQQ) du Nasdaq quand QQQ sort de son amplitude normale. Sort quand QQQ repasse son prix moyen du jour. Contrôle toutes les 30 min, tout est fermé avant la clôture.", ref: "Au test : 44 % de trades gagnants, les gains sont plus gros que les pertes." },
  soir: { n: "Achat du soir", d: "Achète le Nasdaq ×3 (TQQQ) à la clôture quand QQQ finit près de son plus bas du jour, et le revend à l'ouverture.", ref: "Au test : 57 % de nuits gagnantes, environ 45 nuits par an." },
  protection: { n: "Protection krach", d: "Quand la peur à 1 mois dépasse la peur à 3 mois : 10 % du compte sur VIXY si le S&P 500 est sous sa moyenne 50 jours, 20 % s'il est aussi sous sa moyenne 200 jours.", ref: "Au test : 3 alertes sur 10 gagnantes. C'est une assurance." },
  tresor: { n: "Trésor fin de mois", d: "Achète les obligations longues du Trésor américain (TMF, levier ×3) pour les 5 dernières séances du mois, puis revend tout.", ref: "Au test : 58 % de mois gagnants." }
};
const IBKR = {
  base: ALPACA.base,
  zone: { ...ALPACA.zone, d: "Parie sur la hausse ou la baisse du Nasdaq avec des contrats à terme (MNQ) quand QQQ sort de son amplitude normale. Contrôle toutes les 30 min, tout est fermé avant la clôture." },
  soir: { ...ALPACA.soir, d: "Achète le Nasdaq (contrats MNQ) à la clôture quand QQQ finit près de son plus bas du jour, et le revend à l'ouverture." },
  protection: ALPACA.protection,
  deux_ans: { n: "Trésor 2 ans", d: "Suit la tendance des obligations américaines à 2 ans, 3 fois le capital. Achète si elles battent le cash sur 9 et 12 mois, vend si elles font moins bien. Décide une fois par mois." },
  mois: { n: "Fin de mois", d: "Achète les obligations longues des États-Unis, du Canada et de l'Australie les 5 dernières séances du mois, puis les vend à découvert les 5 premières séances du mois suivant." },
  fonds: { n: "Fonds de pension", d: "Devance les gros fonds qui remettent leur portefeuille à 60 % d'actions et 40 % d'obligations : S&P 500 contre Trésor à 10 ans. Recalculé chaque soir." }
};
const NOM = { TQQQ: "Nasdaq ×3", SQQQ: "Nasdaq ×3 à la baisse", XLK: "Technologie", XLF: "Finance", XLV: "Santé", XLE: "Énergie", XLI: "Industrie", XLP: "Conso de base", XLU: "Services publics", XLY: "Conso plaisir", XLB: "Matériaux", GLD: "Or", IEF: "Obligations", BIL: "Bons du Trésor", SSO: "S&P 500 x2", QLD: "Nasdaq x2", QQQ: "Nasdaq 100", VIXY: "Peur (VIX)", TMF: "Trésor long ×3", MNQ: "Nasdaq, futures", MES: "S&P 500, futures", ZT: "Trésor 2 ans", ZN: "Trésor 10 ans", UB: "Trésor 30 ans", MWN: "Trésor 30 ans", CGB: "Canada 10 ans", XT: "Australie 10 ans" };
let src = store.get("src", "alpaca"), S = src === "ibkr" ? IBKR : ALPACA, D = { alpaca: store.get("etat", null), ibkr: store.get("etatIbkr", null) }, E = D[src], ALA = store.get("alertes", []), alertes = [], robot = null, gist = store.get("gist", ""), err = "", occupe = false, plage = store.get("plage", "Tout"), filtre = "tout", ch = null;

// ---------- mise en forme
const nf = (v, d = 2) => Number(v).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const usd = (v, d = 0) => nf(v, d) + " $", sg = v => v > 0 ? "+" : v < 0 ? "−" : "", cl = v => v > 0 ? "up" : v < 0 ? "dn" : "";
const pc = (v, d = 2) => `${sg(+v.toFixed(d + 2))}${nf(Math.abs(v * 100), d)} %`, ga = (v, d = 0) => `${sg(Math.round(v * 100))}${nf(Math.abs(v), d)} $`;
const heure = t => new Date(t).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }), jourL = t => new Date(t).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" }), jourC = s => new Date(s + "T12:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
const moisL = m => { const s = new Date(m + "-15T12:00:00").toLocaleDateString("fr-FR", { month: "long", year: "numeric" }); return s[0].toUpperCase() + s.slice(1) };
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim(), age = () => E ? (Date.now() - Date.parse(E.maj)) / 6e4 : 1e9;
const kv = (a, b, c = "") => `<div class="kv"><span>${a}</span><b class="${c}">${b}</b></div>`, jrs = n => n <= 1 ? "depuis 1 jour" : `depuis ${n} jours`;

// ---------- calculs
const depart = () => E.jours[0]?.[1] || E.compte.capital;
const serie = () => E.jours;   // capital de fin de journée ; le dernier point est le jour en cours
function pertes() { let h = 0, pire = 0, now = 0; for (const [, v] of serie()) { h = Math.max(h, v); now = v / h - 1; pire = Math.min(pire, now) } return { pire, now } }
function parStrat() {
  const o = {}; let autres = 0;
  for (const k of Object.keys(S).slice(1)) { const r = E.resultats[k] || { trades: [], ouvert: 0 }, t = r.trades, g = t.reduce((a, x) => a + x.gain, 0) + r.ouvert; autres += g; o[k] = { gain: g, n: t.length, ok: t.filter(x => x.gain > 0).length, t, ouvert: r.ouvert } }
  o.base = { gain: E.compte.capital - depart() - autres, t: [] }; return o;
}
const NQ = ["QQQ", "TQQQ", "SQQQ", "MNQ"], ib = () => src === "ibkr", choisir = s => { src = s; S = ib() ? IBKR : ALPACA; E = D[s]; filtre = "tout"; store.set("src", s); voirAlertes(); charger() };
const voirAlertes = () => alertes = ib() ? (E?.alertes || []).map(a => ({ ...a, open: Date.now() - Date.parse(a.t) < 864e5 })) : ALA;
function etatStrat(k) {   // [texte, classe de la pastille]
  const p = E.positions, s = E.signaux, q = p.find(x => NQ.includes(x.s));
  if (k === "base") { const n = p.filter(x => x.qui === "base" && x.s !== "BIL" && x.s !== "IEF").reduce((a, x) => a + x.part, 0); return [n > .01 ? `Investi à ${nf(n * 100, 0)} %` : "À l'abri", n > .01 ? "on" : ""] }
  if (k === "protection") return p.some(x => x.s === "VIXY") ? ["Déclenchée", "w"] : ["En veille", ""];
  if (["deux_ans", "mois", "fonds"].includes(k)) { const x = p.filter(x => x.qui === k), a = x.find(x => x.s === "MES") || x[0]; return a ? [`${a.q > 0 ? "Acheteur" : "Vendeur"}${k === "fonds" ? " S&P 500" : ""}`, "on"] : ["En attente", ""] }
  if (k === "tresor") return p.some(x => x.s === "TMF") ? ["En position", "on"] : ["En attente", ""];
  if (q) { const soir = !E.ouvert || E.ordres.find(o => NQ.includes(o.s) && o.etat === "filled")?.qui === "soir"; if (soir === (k === "soir")) return [(q.q > 0) !== (q.s === "SQQQ") ? "À la hausse" : "À la baisse", "on"] }
  return ["En attente", ""];
}
function regime() { const b = E.regime?.bourse; return !b ? null : b.panique ? "panique" : b.fond }
const RG = { hausse: ["Hausse", "Le S&P 500 et le Nasdaq sont au-dessus de leur tendance de fond."], baisse: ["Baisse", "Le S&P 500 et le Nasdaq sont sous leur tendance de fond."], mitigé: ["Mitigé", "L'un des deux grands indices est en hausse de fond, l'autre en baisse."], panique: ["Panique", "La peur à 1 mois dépasse la peur à 3 mois. Risque de chute brutale."] };
function sante() {   // [niveau, texte]
  const ouvertes = alertes.filter(a => a.open).length;
  if (ouvertes) return ["e", ouvertes > 1 ? `${ouvertes} problèmes en cours` : "Un problème en cours"];
  if (!E) return ["o", err || (ib() ? "Pas encore branché" : "Chargement…")];
  if (E.ouvert && age() > (ib() ? 40 : 25)) return ["w", "Données en retard"]; if (age() > 200) return ["w", "Robot silencieux"];
  if (!ib() && robot === false) return ["w", "Robot à l'arrêt"]; const h = E.sante;
  if (h?.robot.n === "r") return ["e", "Recul trop fort : arrêt conseillé"]; if (h && Object.values(h).some(x => x.n === "r")) return ["w", "Une stratégie à couper"]; return ["", "Tout fonctionne"];
}

// ---------- écrans
function vCompte() {
  const c = E.compte, d0 = depart(), j = c.capital - c.veille, tot = c.capital / d0 - 1, sp = E.spy.length > 1 ? E.spy.at(-1)[1] / E.spy[0][1] - 1 : null, p = pertes(), st = parStrat(), r = regime(), [n, t] = sante();
  return `<h1>Portefeuille <span class="pill">Argent fictif</span>${E.levier > 1 ? ` <span class="pill on">Levier ×${nf(E.levier, 2)}</span>` : ""}</h1><p class="big">${usd(c.capital, 2)}</p>
  <p><b class="${cl(j)}">${ga(j)} (${pc(j / c.veille)})</b> <span class="mut">${E.ouvert ? "aujourd'hui" : "dernière séance"}</span></p>
  ${n === "e" || n === "w" ? `<a class="note ${n}" href="#alertes"><b>${esc(t)}</b><br><span class="mut s">Touche pour voir</span></a>` : ""}
  <div class="seg" role="group" aria-label="Période">${["1J", "1S", "1M", "3M", "Tout"].map(x => `<button data-plage="${x}" aria-pressed="${x === plage}">${x}</button>`).join("")}</div>
  <div id="cread"></div><div id="chart"></div>
  <dl class="st"><div><dt>Depuis le début</dt><dd class="${cl(tot)}">${pc(tot)}</dd></div><div><dt>S&amp;P 500</dt><dd class="${cl(sp)}">${sp === null ? "–" : pc(sp)}</dd></div><div><dt>Écart</dt><dd class="${cl(tot - sp)}">${sp === null ? "–" : pc(tot - sp)}</dd></div>
  <div><dt>Perte max</dt><dd>${nf(Math.abs(p.pire) * 100, 1)} %</dd></div><div><dt>Sous le sommet</dt><dd>${nf(Math.abs(p.now) * 100, 1)} %</dd></div><div><dt>Exposé à la Bourse</dt><dd>${nf(E.regime?.expo ?? 0, 2)}x</dd></div></dl>
  ${r ? `<a class="note" href="#regime">Régime : <b class="${r === "hausse" ? "up" : r === "mitigé" ? "warn" : "dn"}">${RG[r][0]}</b> <span class="mut">· S&amp;P 500 ${E.regime.bourse.SPY.hausse ? "en hausse" : "en baisse"}, Nasdaq ${E.regime.bourse.QQQ.hausse ? "en hausse" : "en baisse"}</span></a>` : ""}
  <h2>Gain par stratégie</h2>${Object.keys(S).map(k => { const [x] = etatStrat(k); return `<a class="row" href="#strategies/${k}"><span class="nm"><i class="bar" style="background:var(--c-${k})"></i><span><b>${S[k].n}</b><span class="s">${x}</span></span></span><span><b class="${cl(Math.round(st[k].gain))}">${ga(st[k].gain)}</b><span class="s">${pc(st[k].gain / d0)}</span></span></a>` }).join("")}
  <h2>Perf par mois</h2><table><thead><tr><th>Mois</th><th>Toi</th><th>S&amp;P 500</th></tr></thead><tbody>${!E.mois.length ? `<tr><td class="mut">Après la première séance</td><td></td><td></td></tr>` : E.mois.slice().reverse().map(m => `<tr><td>${moisL(m.m)}</td><td class="${cl(m.p)}"><b>${pc(m.p)}</b></td><td class="${cl(m.spy)}">${m.spy === null ? "–" : pc(m.spy)}</td></tr>`).join("")}</tbody></table>
  <h2>Positions</h2>${E.positions.slice().sort((a, b) => Math.abs(b.val) - Math.abs(a.val)).map(p => `<div class="row"><span><b>${esc(NOM[p.s] || p.s)}</b><span class="s">${esc(p.s)} · ${nf(Math.abs(p.part) * 100, 0)} % du compte${p.q < 0 ? " · vendeur" : ""}</span></span><span><b>${usd(Math.abs(p.val))}</b><span class="s ${cl(p.gain)}">${ga(p.gain)} (${pc(p.gpct)})</span></span></div>`).join("") || `<p class="empty">Aucune position.</p>`}
  ${kv("Pouvoir d'achat restant", usd(c.pouvoir))}
  ${E.dividendes?.length ? `<h2>Dividendes</h2><p class="mut">${ga(E.dividendes.reduce((a, d) => a + d.net, 0))} après l'impôt américain (30 %, sauf sur les bons du Trésor). Ton compte fictif ne les verse pas : l'app les ajoute au capital et à la perf.</p>${E.dividendes.slice(-8).reverse().map(d => kv(`${esc(NOM[d.s] || d.s)}, payé le ${new Date(d.j + "T12:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long" })}`, ga(d.net), "up")).join("")}` : ""}`;
}
function jauge(min, max, v, zones, bas) {   // zones : [de, à, couleur] ; bas : [[valeur, texte]]
  const x = a => Math.max(0, Math.min(100, (a - min) / (max - min) * 100)), al = p => p < 14 ? " l" : p > 86 ? " r" : "";
  return `<div class="g">${zones.map(([a, b, c]) => `<i style="left:${x(a)}%;width:${x(b) - x(a)}%;background:${c}"></i>`).join("")}<u style="left:${x(v[0])}%"></u><em class="t${al(x(v[0]))}" style="left:${x(v[0])}%">${v[1]}</em>${bas.map(([a, t]) => `<em class="d${al(x(a))}" style="left:${x(a)}%">${t}</em>`).join("")}</div>`;
}
function vRegime() {
  const b = E.regime?.bourse, r = regime(), v = E.signaux.vix, z = E.signaux.zone, zj = z && E.ouvert && Date.now() - Date.parse(z.t) < 45 * 6e4;
  const ligne = (n, s, x) => `<div class="row"><span><b>${n}</b><span class="s">${jrs(x.depuis)} de Bourse</span><span class="s">bascule ${x.hausse ? "sous" : "au-dessus de"} ${nf(x.seuil, 0)} $ (${s})</span></span><span><b class="${x.hausse ? "up" : "dn"}">${x.hausse ? "Hausse" : "Baisse"}</b><span class="s">${nf(x.prix, 2)} $</span><span class="s">${pc(x.ecart, 1)} du seuil</span></span></div>`;
  return `<h1>Bourse américaine</h1>${r ? `<p class="rg ${r}">${RG[r][0]}</p><p class="mut">${RG[r][1]}</p>${ligne("S&amp;P 500", "SPY", b.SPY)}${ligne("Nasdaq 100", "QQQ", b.QQQ)}` : `<p class="empty">Régime indisponible pour le moment.</p>`}
  <div class="row"><span><b>Dans la journée</b><span class="s">${zj ? `Contrôle de ${heure(z.t)}` : E.ouvert ? "Premier contrôle à 10h00, New York" : "Bourse fermée"}</span></span><span><b class="${zj ? cl(z.position) : ""}">${!zj ? "–" : z.position > 0 ? "Acheteur" : z.position < 0 ? "Vendeur" : "Neutre"}</b><span class="s">zone de bruit</span></span></div>
  ${zj ? jauge(z.bas - (z.haut - z.bas) * .35, z.haut + (z.haut - z.bas) * .35, [z.prix, nf(z.prix, 2)], [[z.bas, z.haut, "#3a545d"]], [[z.bas, "vend sous " + nf(Math.min(z.bas, z.vwap), 0)], [z.haut, "achète sur " + nf(Math.max(z.haut, z.vwap), 0)]]) : ""}
  <h2>Ce que fait le robot</h2>${kv("Exposition à la Bourse", nf(E.regime?.expo ?? 0, 2) + "x")}${kv("Détient", E.positions.filter(p => p.s !== "BIL" && p.s !== "IEF" && (!p.fut || p.s === "MNQ" || p.s === "MES")).sort((a, b) => Math.abs(b.part) - Math.abs(a.part)).map(p => `${p.q < 0 ? "vendeur " : ""}${esc(NOM[p.s] || p.s)} ${nf(Math.abs(p.part) * 100, 0)} %`).join("<br>") || "rien")}${kv("À l'abri", nf(E.positions.filter(p => p.s === "BIL" || p.s === "IEF").reduce((a, p) => a + p.part, 0) * 100, 0) + " %")}
  <p class="s mut">1x : comme détenir le S&amp;P 500 avec tout le compte.</p>
  ${v ? `<h2>Peur</h2><p class="mut">Alerte quand le VIX passe au-dessus du VIX 3 mois.</p>${jauge(Math.min(v.vix, v.vix3m) * .8, Math.max(v.vix, v.vix3m) * 1.2, [v.vix, "VIX " + nf(v.vix, 1)], [[0, v.vix3m, "color-mix(in srgb,var(--up) 45%,transparent)"], [v.vix3m, 999, "color-mix(in srgb,var(--dn) 55%,transparent)"]], [[v.vix3m, "3 mois " + nf(v.vix3m, 1)]])}` : ""}`;
}
const SIMU = `<p class="note">Simulation 2011-2026 : <b>+50 % par an</b>, perte max <b>13 %</b>. En vrai, compte plutôt 30 à 40 % par an, et une perte qui peut aller vers 25 %.</p>`;
function vAttente() {   // compte IBKR pas encore branché
  return `<h1>Compte IBKR <span class="pill">Argent fictif</span></h1><p class="rg mitigé" style="font-size:26px">Pas encore branché</p><p class="mut">Les robots publient ce compte dès qu'ils tournent sur ton serveur.</p>${SIMU}<h2>Les ${Object.keys(IBKR).length} stratégies</h2>` + Object.keys(IBKR).map(k => `<section class="card"><div class="hd"><h3><i class="key" style="background:var(--c-${k})"></i>${IBKR[k].n}</h3></div><p class="mut s">${IBKR[k].d}</p></section>`).join("");
}
const VO = { v: ["Normal", "up"], o: ["À surveiller", "warn"], r: ["À couper", "dn"] }, feu = x => `<i class="feu ${x.n}"></i>`;
function vSante() {   // voyants : la stratégie marche-t-elle encore ?
  const s = E.sante, c = E.controle; if (!s) return ""; const r = s.robot, l = Object.keys(S).filter(k => s[k]);
  const ligne = (n, x, t) => `<div class="row"><span><b>${n}</b><span class="s">${esc(x.d)}</span></span><span class="${VO[x.n][1]}">${feu(x)}<b>${t || VO[x.n][0]}</b></span></div>`;
  return `<h2>Les stratégies marchent-elles encore ?</h2>${ligne("Robot entier", r, r.n === "r" ? "Arrêt conseillé" : "")}${l.map(k => ligne(S[k].n, s[k])).join("")}
  <h2>Réel contre simulation</h2>${c ? ["zone", "soir"].filter(k => c[k]?.jours).map(k => { const x = c[k]; return `<div class="row"><span><b>${S[k].n}</b><span class="s">${x.jours} séance${x.jours > 1 ? "s" : ""}, mêmes décisions ${x.jours - x.differents.length} fois sur ${x.jours}</span><span class="s">réel ${pc(x.reel, 1)}, simulation ${pc(x.simule, 1)}</span></span><span class="${VO[x.n][1]}">${feu(x)}<b>${x.n === "v" ? "Conforme" : "Écart"}</b></span></div>` }).join("") : `<p class="empty">Commence après la séance du 4 janvier.</p>`}
  <p class="s mut">Orange : résultat qui n'arrive qu'une fois sur 20 quand tout va bien. Rouge : trop loin de la simulation, ou perte sur 3 ans. Rien ne s'arrête tout seul : c'est toi qui décides.</p>`;
}
function courbeTrades(t, k) {   // petit cumul des gains
  if (t.length < 2) return ""; let c = 0; const y = [0, ...t.map(x => c += x.gain)], lo = Math.min(...y), hi = Math.max(...y), h = hi - lo || 1;
  return `<svg viewBox="0 0 300 60" preserveAspectRatio="none" style="width:100%;height:60px;display:block;margin:10px 0 4px" role="img" aria-label="Gain cumulé"><line x1="0" x2="300" y1="${56 - (0 - lo) / h * 52}" y2="${56 - (0 - lo) / h * 52}" stroke="var(--line)"/><polyline fill="none" stroke="var(--c-${k})" stroke-width="2" vector-effect="non-scaling-stroke" points="${y.map((v, i) => `${(i / (y.length - 1) * 300).toFixed(1)},${(56 - (v - lo) / h * 52).toFixed(1)}`).join(" ")}"/></svg>`;
}
function vStrategies() {
  const st = parStrat(), s = E.signaux, d0 = depart();
  const detail = {
    base: () => { const b = s.base || {}; return (b.tendance || []).map(x => kv(x.s === "SPY" ? "S&amp;P 500, tendance de fond" : "Nasdaq 100, tendance de fond", `${pc(x.ecart, 1)}`, cl(x.ecart))).join("") + ((b.classement || []).length ? `<div class="kv"><span>Secteurs les plus forts</span><b>${b.classement.slice(0, 3).map(x => esc(NOM[x.s] || x.s)).join(", ")}</b></div>` : "") + (b.filtres ? kv("Crédit risqué (HYG)", b.filtres.credit ? "En hausse" : "En baisse, levier réduit", b.filtres.credit ? "up" : "dn") + kv("Pays émergents (VWO)", b.filtres.emergents ? "En hausse" : "En baisse, levier réduit", b.filtres.emergents ? "up" : "dn") : "") + (b.fin_mois ? kv("Prochaine révision", jourC(b.fin_mois)) : "") },
    zone: () => { const z = s.zone; if (!z) return kv("Dernier contrôle", "pas encore"); const m = (z.haut - z.bas) * .35 || 1; return jauge(z.bas - m, z.haut + m, [z.prix, nf(z.prix, 2)], [[z.bas, z.haut, "#3a545d"]], [[z.bas, nf(z.bas, 0)], [z.haut, nf(z.haut, 0)]]) + `<p class="s mut">QQQ au contrôle de ${heure(z.t)}. Pari sur la hausse au-dessus de la zone grise, sur la baisse en dessous.</p>${z.expo ? kv("Taille visée", nf(z.expo, 2) + "x le capital") : ""}` },
    soir: () => { const x = s.soir; return x ? jauge(0, 1, [x.place, nf(x.place * 100, 0) + " %"], [[0, x.seuil, "color-mix(in srgb,var(--c-soir) 65%,transparent)"]], [[0, "plus bas"], [1, "plus haut"]]) + `<p class="s mut">Place de QQQ dans sa journée. Achat s'il finit dans la partie violette (moins de ${nf(x.seuil * 100, 0)} %).</p>` : "" },
    protection: () => s.vix ? kv("VIX", nf(s.vix.vix, 1)) + kv("VIX 3 mois", nf(s.vix.vix3m, 1)) + kv("Alerte", s.vix.vix <= s.vix.vix3m ? "Non" : s.vix.part === 0 ? "Sans achat, S&amp;P 500 solide" : s.vix.part ? "Oui, " + nf(s.vix.part * 100, 0) + " %" : "Oui", s.vix.vix > s.vix.vix3m && s.vix.part !== 0 ? "warn" : "") : "",
    tresor: () => s.tresor ? (s.tresor.achat ? kv("Prochain achat", jourC(s.tresor.achat)) : "") + (s.tresor.vente ? kv("Prochaine vente", jourC(s.tresor.vente)) : "") : "",
    deux_ans: () => tenus("deux_ans"), fonds: () => tenus("fonds"), mois: () => (s.mois?.achat ? kv("Prochain achat", jourC(s.mois.achat)) : "") + tenus("mois")
  }, tenus = k => E.positions.filter(p => p.qui === k).map(p => kv(`${p.q > 0 ? "Acheteur" : "Vendeur"}, ${esc(NOM[p.s] || p.s)}`, `${nf(Math.abs(p.part) * 100, 0)} % du compte`)).join("");
  return `<h1>Les ${Object.keys(S).length} stratégies</h1>${ib() ? SIMU : ""}` + Object.keys(S).map(k => { const [t, c] = etatStrat(k), r = st[k]; return `<section class="card" id="s-${k}"><div class="hd"><h3><i class="key" style="background:var(--c-${k})"></i>${S[k].n}</h3><span class="pill ${c}">${t}</span></div>
    <p class="mut s">${S[k].d}</p>${kv("Gain", `${ga(r.gain)} (${pc(r.gain / d0)})`, cl(Math.round(r.gain)))}${k === "base" ? "" : kv("Trades gagnants", r.n ? `${r.ok} sur ${r.n}` : "aucun trade fini")}${courbeTrades(r.t, k)}${detail[k]()}${E.sante?.[k] ? `<div class="kv"><span>Santé</span><b class="${VO[E.sante[k].n][1]}">${feu(E.sante[k])}${VO[E.sante[k].n][0]}</b></div>` : ""}${S[k].ref ? `<p class="s mut">${S[k].ref}</p>` : ""}</section>` }).join("");
}
function vOrdres() {
  const l = E.ordres.filter(o => filtre === "tout" || o.qui === filtre); let j = "", h = "";
  for (const o of l) { const d = jourL(o.t); if (d !== j) h += `<p class="day">${d[0].toUpperCase() + d.slice(1)}</p>`; j = d; const ok = o.etat === "filled", ko = ["rejected", "canceled", "expired"].includes(o.etat);
    h += `<div class="row"><span class="nm"><i class="bar" style="background:var(--c-${o.qui})"></i><span><b>${o.sens > 0 ? "Achat" : "Vente"} ${esc(NOM[o.s] || o.s)}</b><span class="s">${heure(o.t)} · ${S[o.qui].n}</span></span></span><span><b>${ok && o.prix ? usd(o.val ?? o.q * o.prix) : nf(o.q, 0) + (o.fut ? " contrats" : " titres")}</b><span class="s ${ko ? "dn" : ""}">${ok ? o.fut ? `${nf(o.q, 0)} à ${nf(o.prix, 2)}` : `à ${nf(o.prix, 2)} $` : ko ? { rejected: "refusé", canceled: "annulé", expired: "expiré" }[o.etat] : "en attente"}</span></span></div>` }
  return `<h1>Ordres</h1><div class="chips" role="group" aria-label="Stratégie"><button data-f="tout" aria-pressed="${filtre === "tout"}">Tous</button>${Object.keys(S).map(k => `<button data-f="${k}" aria-pressed="${filtre === k}">${S[k].n}</button>`).join("")}</div>${h || `<p class="empty">Aucun ordre pour cette stratégie.</p>`}<p class="s mut">Heures de ton téléphone.</p>`;
}
function vAlertes() {
  const [n, t] = sante(), pr = E?.prochain, noms = { zone: "contrôle de la zone de bruit", "zone-fin": "fermeture de la zone de bruit", base: "Dual Momentum", "soir-vente": "revente de l'achat du soir", "soir-achat": "achat du soir", "protection-lecture": "lecture du VIX", protection: "protection krach", tresor: "Trésor fin de mois", taux: "obligations et fonds de pension", australie: "Australie fin de mois" };
  const a = x => ib() ? `<div class="row"><span><b>${jourL(x.t).replace(/^./, c => c.toUpperCase())}, ${heure(x.t)}</b><span class="s">${esc(x.txt)}</span></span><span class="${x.open ? "dn" : "mut"}">${x.open ? "Récent" : "Ancien"}</span></div>` : `<a class="row" href="${esc(x.url)}" target="_blank" rel="noopener"><span><b>${jourL(x.t).replace(/^./, c => c.toUpperCase())}</b><span class="s">${esc(x.txt)}</span></span><span class="${x.open ? "dn" : "mut"}">${x.open ? "En cours" : "Réglé"}</span></a>`;
  return `<h1>État des robots</h1><p class="rg ${n === "e" ? "baisse" : n ? "mitigé" : "hausse"}" style="font-size:26px">${esc(t)}</p>
  ${E ? kv("Dernières données", `${jourC(E.maj.slice(0, 10))}, ${heure(E.maj)}`) : ""}${ib() ? kv("Robot", "Sur ton serveur") : kv("Robot sur GitHub", robot === null ? "–" : robot ? "En marche" : "À l'arrêt", robot === false ? "warn" : "")}${pr ? kv("Prochain rendez-vous", `${jourC(pr.t.slice(0, 10))}, ${heure(pr.t)}`) + `<p class="s mut" style="text-align:right;margin-top:-4px">${esc(noms[pr.nom] || pr.nom)}</p>` : ""}
  ${E ? vSante() : ""}<h2>Problèmes techniques</h2>${alertes.map(a).join("") || `<p class="empty">Aucun problème signalé.</p>`}
  ${ib() ? `<h2>Tout arrêter</h2><p class="mut">Sur le serveur : <b>docker compose stop robots</b>. Les positions déjà ouvertes restent chez IBKR jusqu'à ce que tu les vendes.</p>` : `<h2>Notifications</h2>${vPush()}
  <h2>Tout arrêter</h2><p class="mut">Sur GitHub, touche « … » puis « Disable workflow ». Les positions déjà ouvertes restent sur Alpaca jusqu'à ce que tu les vendes.</p>
  <a class="act x" href="https://github.com/${DEPOT}/actions/workflows/robots.yml" target="_blank" rel="noopener">Ouvrir l'arrêt sur GitHub</a>`}`;
}
const VUES = { compte: vCompte, regime: vRegime, strategies: vStrategies, ordres: vOrdres, alertes: vAlertes };
const route = () => { const r = location.hash.slice(1).split("/"); return VUES[r[0]] ? r : ["compte"] };
function dessiner(haut) {
  const [r, sous] = route(), [n, t] = sante(); $("dot").className = "dot " + n; $("stamp").textContent = E ? `${t} · ${heure(E.maj)}` : t; const o = alertes.filter(a => a.open).length; $("badge").textContent = o || "";
  document.querySelectorAll("nav a").forEach(a => a.getAttribute("href") === "#" + r ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  document.querySelectorAll("[data-src]").forEach(b => b.setAttribute("aria-pressed", b.dataset.src === src));
  if (ch) { ch.el.remove() } $("view").innerHTML = ib() && !E ? vAttente() : E || r === "alertes" ? VUES[r]() : `<p class="empty">${err ? esc(err) : "Lecture du compte…"}</p>`;
  if (r === "compte" && E) courbe(); if (haut) { const c = sous && $("s-" + sous); c ? c.scrollIntoView() : scrollTo(0, 0); if (c) scrollBy(0, -60) }
}

// ---------- courbe
function courbe() {
  const slot = $("chart"); if (!ch) {
    const el = document.createElement("div"); el.id = "cbox"; const chart = createChart(el, { autoSize: true, layout: { background: { color: "transparent" }, textColor: css("--mut"), fontSize: 11, attributionLogo: true, fontFamily: "-apple-system,Inter,sans-serif" }, grid: { vertLines: { visible: false }, horzLines: { color: css("--line") } },
      rightPriceScale: { borderVisible: false, scaleMargins: { top: .1, bottom: .08 } }, timeScale: { borderVisible: false, fixLeftEdge: true, fixRightEdge: true }, crosshair: { mode: CrosshairMode.Magnet, horzLine: { visible: false, labelVisible: false } }, handleScroll: false, handleScale: false, localization: { locale: "fr-FR", priceFormatter: v => nf(v, 0) } });
    const spy = chart.addSeries(LineSeries, { color: css("--mut"), lineWidth: 1, lastValueVisible: false, priceLineVisible: false }), moi = chart.addSeries(AreaSeries, { lineColor: css("--acc"), topColor: css("--acc") + "40", bottomColor: css("--acc") + "00", lineWidth: 2, priceLineVisible: false });
    ch = { el, chart, moi, spy, base: 1 }; chart.subscribeCrosshairMove(p => lire(p.time ? p.seriesData.get(moi)?.value : null, p.time, p.seriesData?.get(spy)?.value));
  }
  slot.prepend(ch.el); let a, b = [];
  if (plage === "1J") { const dec = new Date().getTimezoneOffset() * 60; a = E.intra.map(([t, v]) => ({ time: t - dec, value: v })) }
  else {
    const l = serie(), n = { "1S": 7, "1M": 31, "3M": 92 }[plage], de = n ? new Date(Date.now() - n * 864e5).toISOString().slice(0, 10) : ""; let k = l.filter(x => x[0] >= de); if (k.length < 2) k = l.slice(-2);
    a = k.map(([time, value]) => ({ time, value })); const s = E.spy.filter(x => x[0] >= k[0]?.[0]); if (s.length > 1) b = s.map(([time, v]) => ({ time, value: v / s[0][1] * k[0][1] }));
  }
  ch.chart.applyOptions({ timeScale: { timeVisible: plage === "1J" } }); ch.moi.setData(a); ch.spy.setData(b); ch.chart.timeScale().fitContent(); ch.base = plage === "1J" ? E.compte.veille : a[0]?.value || 1; ch.vide = a.length < 2; lire();
}
function lire(v, t, s) {
  const e = $("cread"); if (!e || !ch) return; if (ch.vide) { e.textContent = "Pas encore de courbe sur cette période."; return }
  const x = v ?? E.compte.capital, q = !t ? "" : typeof t === "string" ? jourC(t) : new Date((t + new Date().getTimezoneOffset() * 60) * 1e3).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  e.innerHTML = `<i class="key"></i>Toi <b class="${cl(x - ch.base)}">${pc(x / ch.base - 1)}</b>${plage === "1J" ? "" : ` &nbsp; <i class="key b"></i>S&amp;P 500${s ? ` <b>${pc(s / ch.base - 1)}</b>` : ""}`}${q ? ` &nbsp; ${q}, ${usd(x)}` : ""}`;
}

// ---------- lecture des données
async function charger() {
  if (occupe) return; occupe = true; const de = src;
  if (ib()) await chargerIbkr(); else try {
    let r = await fetch(`${BRUT}?t=${Math.floor(Date.now() / 6e4)}`, { cache: "no-store" }).catch(() => null);
    if (!r?.ok) r = await fetch(`${API}/contents/etat.json?ref=donnees`, { headers: { Accept: "application/vnd.github.raw" }, cache: "no-store" });
    if (!r.ok) throw 0; const e = await r.json(); if (e.v !== 1) throw 0; if (!D.alpaca || e.maj >= D.alpaca.maj) { D.alpaca = e; store.set("etat", e) } err = "";
  } catch { err = "Données indisponibles. Vérifie ta connexion." }
  try {
    if (Date.now() - store.get("alT", 0) > 24e4 || robot === null) {   // GitHub limite les lectures : une fois toutes les 4 minutes
      const [i, w] = await Promise.all([fetch(`${API}/issues?state=all&per_page=30&creator=github-actions%5Bbot%5D`), fetch(`${API}/actions/workflows/robots.yml/runs?per_page=5&status=in_progress`)]);
      if (i.ok) { ALA = (await i.json()).filter(x => x.user?.login === "github-actions[bot]" && x.title.startsWith("Alerte robots")).slice(0, 15).map(x => ({ t: x.created_at, open: x.state === "open", url: x.html_url, txt: (x.body || "").split("\n")[0].replace(/^- /, "").replace(/^\d\d\/\d\d \d\d:\d\d NY, (Lanceur|ZoneBot|SoirBot|Protection|Tresor|BaseBot) : /, "").slice(0, 220) })); store.set("alertes", ALA) }
      if (w.ok) { robot = (await w.json()).total_count > 0; store.set("alT", Date.now()) }
    }
  } catch {}
  E = D[src]; voirAlertes(); occupe = false; dessiner(); if (de !== src) charger();
}
async function chargerIbkr() {   // le serveur écrit dans un « gist » public du propriétaire du dépôt ; on le retrouve par son nom de fichier
  const nom = "robots-ibkr.json", moi = DEPOT.split("/")[0];
  try {
    if (!gist) {
      if (Date.now() - store.get("giT", 0) < 12e4) return; store.set("giT", Date.now());
      const r = await fetch(`https://api.github.com/users/${moi}/gists?per_page=100`, { cache: "no-store" }); if (!r.ok) throw 0;
      gist = (await r.json()).find(g => g.files[nom])?.id || ""; if (!gist) { err = ""; return } store.set("gist", gist);
    }
    const r = await fetch(`https://gist.githubusercontent.com/${moi}/${gist}/raw/${nom}?t=${Math.floor(Date.now() / 6e4)}`, { cache: "no-store" }); if (r.status === 404) { gist = ""; store.set("gist", "") } if (!r.ok) throw 0;
    const e = await r.json(); if (e.v !== 1 || e.courtier !== "ibkr") throw 0; if (!D.ibkr || e.maj >= D.ibkr.maj) { D.ibkr = e; store.set("etatIbkr", e) } err = "";
  } catch { err = "Données indisponibles. Vérifie ta connexion." }
}

// ---------- notifications : l'app chiffre son abonnement pour la clé d'envoi des robots et le remet par une demande GitHub (seul le propriétaire du dépôt est accepté)
let push = { peut: "serviceWorker" in navigator && "PushManager" in window && "Notification" in window, on: false, lien: "", err: "", occ: false }, tm = 0;
const b64 = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0)), ub64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const genres = () => ({ mois: true, ordres: false, ...store.get("genres", {}) });
function vPush() {
  const g = genres(), bloc = push.on || !!push.lien, sw = (k, t, d, v, dis) => `<button class="sw" role="switch" aria-checked="${v}" data-g="${k}" ${dis ? "disabled" : ""}><span><b>${t}</b><span class="s mut" style="display:block">${d}</span></span><i></i></button>`;
  if (!push.peut) return `<p class="mut">${/iPhone|iPad/.test(navigator.userAgent) ? "Ajoute d'abord l'app à l'écran d'accueil : Partager, puis « Sur l'écran d'accueil ». Ouvre-la ensuite depuis son icône." : "Ce navigateur ne reçoit pas les notifications."}</p>`;
  return `${sw("bugs", "Problèmes", "Dès qu'un robot a un souci", true, true)}${sw("mois", "Perf du mois", "Une fois par mois", g.mois, bloc)}${sw("ordres", "Chaque ordre", "Achats et ventes, au moment où ils passent", g.ordres, bloc)}
  ${push.on ? `<p class="up"><b>Notifications actives sur cet iPhone.</b></p><button class="act q" id="pstop">Modifier ou couper</button>` : push.lien ? `<p>Dernière étape : touche le bouton, puis « Create » sur GitHub. ${store.get("pEnv", 0) ? "J'attends la confirmation, quelques minutes au plus." : ""}</p><a class="act" id="penv" href="${esc(push.lien)}" target="_blank" rel="noopener">Enregistrer sur GitHub</a><button class="act q" id="pstop">Annuler</button>` : `<button class="act" id="pgo" ${push.occ ? "disabled" : ""}>Activer les notifications</button>`}${push.err ? `<p class="dn" role="alert">${esc(push.err)}</p>` : ""}`;
}
async function sceller(texte, cle) {   // ECDH P-256, HKDF, AES-GCM : clé éphémère (65 octets), iv (12), chiffré
  const C = crypto.subtle, e = await C.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]), pub = new Uint8Array(await C.exportKey("raw", e.publicKey));
  const bits = await C.deriveBits({ name: "ECDH", public: await C.importKey("raw", b64(cle), { name: "ECDH", namedCurve: "P-256" }, false, []) }, e.privateKey, 256);
  const k = await C.deriveKey({ name: "HKDF", hash: "SHA-256", salt: pub, info: new TextEncoder().encode("us-trading-bot abonnement v1") }, await C.importKey("raw", bits, "HKDF", false, ["deriveKey"]), { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12)), ct = new Uint8Array(await C.encrypt({ name: "AES-GCM", iv }, k, new TextEncoder().encode(texte))), o = new Uint8Array(77 + ct.length); o.set(pub); o.set(iv, 65); o.set(ct, 77); return ub64(o);
}
const titreP = () => "Abonnement notifications " + store.get("pId", "");
async function lienP(sub) {
  const j = sub.toJSON(), g = genres(), sig = j.endpoint + JSON.stringify(g), id = [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(sig)))].slice(0, 4).map(x => x.toString(16).padStart(2, "0")).join("");
  if (store.get("pId", "") !== id) { store.set("pId", id); store.set("pEnv", 0); store.set("pOk", 0) }
  const corps = "Abonnement chiffré de l'app « Mes robots ». Touche « Create » sans rien modifier.\n\n" + await sceller(JSON.stringify({ endpoint: j.endpoint, keys: j.keys, genres: ["bugs", ...Object.keys(g).filter(k => g[k])] }), D.alpaca.push);
  return `https://github.com/${DEPOT}/issues/new?title=${encodeURIComponent(titreP())}&body=${encodeURIComponent(corps)}`;
}
async function initP() {
  if (!push.peut) return; try {
    const reg = await navigator.serviceWorker.register("sw.js"); let s = await reg.pushManager.getSubscription(); const k = s?.options?.applicationServerKey;
    if (s && D.alpaca?.push && k && ub64(k) !== D.alpaca.push) { await s.unsubscribe(); s = null; store.set("pOk", 0); push.err = "La clé d'envoi a changé : réactive les notifications." }
    push.lien = s && D.alpaca?.push ? await lienP(s) : ""; push.on = !!s && store.get("pOk", 0) > 0; suivreP();
  } catch {} if (route()[0] === "alertes") dessiner();
}
async function activerP() {
  push.err = ""; push.occ = true; dessiner();
  try {
    if (!D.alpaca?.push) throw "Les robots n'ont pas encore publié leur clé. Réessaie dans quelques minutes.";
    if (await Notification.requestPermission() !== "granted") throw "Notifications refusées. Autorise-les dans Réglages > Notifications > Mes robots.";
    const reg = await navigator.serviceWorker.ready, s = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(D.alpaca.push) }); push.lien = await lienP(s);
  } catch (e) { push.err = typeof e === "string" ? e : "L'activation a échoué. Réessaie." }
  push.occ = false; dessiner();
}
async function couperP() { try { const s = await (await navigator.serviceWorker.ready).pushManager.getSubscription(); await s?.unsubscribe() } catch {} store.set("pOk", 0); store.set("pEnv", 0); store.set("pId", ""); push.on = false; push.lien = ""; push.err = ""; dessiner() }
async function suivreP(n = 0) {   // les robots ferment la demande une fois l'appareil enregistré
  clearTimeout(tm); if (push.on || !push.lien || !store.get("pEnv", 0)) return;
  try {
    const r = await fetch(`${API}/issues?state=all&per_page=30`, { cache: "no-store" }), i = r.ok && (await r.json()).find(x => x.title === titreP());
    if (i?.state === "closed") { if (i.state_reason === "not_planned") { store.set("pEnv", 0); push.err = "L'enregistrement a échoué. Réessaie." } else { store.set("pOk", Date.now()); push.on = true; push.err = "" } if (route()[0] === "alertes") dessiner(); return }
  } catch {} if (n < 20 && !document.hidden) tm = setTimeout(() => suivreP(n + 1), 3e4);
}

// ---------- gestes
document.addEventListener("click", e => {
  const b = e.target.closest("button,a"); if (!b) return;
  if (b.id === "refresh") { store.set("alT", 0); $("stamp").textContent = "Lecture…"; charger() }
  else if (b.dataset.src) { if (b.dataset.src !== src) { choisir(b.dataset.src); dessiner(true) } }
  else if (b.dataset.plage) { plage = b.dataset.plage; store.set("plage", plage); document.querySelectorAll("[data-plage]").forEach(x => x.setAttribute("aria-pressed", x.dataset.plage === plage)); courbe() }
  else if (b.dataset.f) { filtre = b.dataset.f; dessiner() }
  else if (b.dataset.g && b.dataset.g !== "bugs") { const g = genres(); g[b.dataset.g] = !g[b.dataset.g]; store.set("genres", g); dessiner() }
  else if (b.id === "pgo") activerP(); else if (b.id === "pstop") couperP();
  else if (b.id === "penv") { store.set("pEnv", Date.now()); setTimeout(() => { dessiner(); suivreP() }, 500) }
});
addEventListener("hashchange", () => dessiner(true));
document.addEventListener("visibilitychange", () => { if (!document.hidden) { charger(); suivreP() } });
setInterval(() => { if (!document.hidden) charger() }, 6e4);
voirAlertes(); dessiner(); charger().then(initP);
