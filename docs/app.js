// Suivi des robots sur le compte fictif IBKR. Lecture seule : l'app ne contient aucune clé et ne peut passer aucun ordre.
import { createChart, AreaSeries, LineSeries, CrosshairMode } from "./lightweight-charts.js";

const PROPRIO = "keujaa-png", FICHIER = "robots-ibkr.json";   // le serveur écrit dans un « gist » public du propriétaire ; on le retrouve par son nom de fichier
const $ = i => document.getElementById(i), esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const store = { get(k, d) { try { const v = localStorage.getItem("robots." + k); return v === null ? d : JSON.parse(v) } catch { return d } }, set(k, v) { try { localStorage.setItem("robots." + k, JSON.stringify(v)) } catch {} } };
const S = {
  base: { n: "Dual Momentum", d: "Suit les secteurs les plus forts et la tendance du S&P 500 et du Nasdaq. S'ouvre à 19 autres pays si le reste du monde bat les US sur 3 ans. Change en fin de mois, ou de semaine si la tendance tourne." },
  zone: { n: "Zone de bruit", d: "Parie sur la hausse ou la baisse du Nasdaq avec des contrats à terme (MNQ) quand QQQ sort de son amplitude normale. Contrôle toutes les 30 min, tout est fermé avant la clôture.", ref: "Au test : 44 % de trades gagnants, les gains sont plus gros que les pertes." },
  soir: { n: "Achat du soir", d: "Achète le Nasdaq (contrats MNQ) à la clôture quand QQQ finit près de son plus bas du jour, et le revend à l'ouverture.", ref: "Au test : 57 % de nuits gagnantes, environ 45 nuits par an." },
  protection: { n: "Protection krach", d: "Quand la peur à 1 mois dépasse la peur à 3 mois : 10 % du compte sur VIXY si le S&P 500 est sous sa moyenne 50 jours, 20 % s'il est aussi sous sa moyenne 200 jours.", ref: "Au test : 3 alertes sur 10 gagnantes. C'est une assurance." },
  deux_ans: { n: "Trésor 2 ans", d: "Suit la tendance des obligations américaines à 2 ans, 3 fois le capital, moins quand les taux s'agitent. Achète si elles battent le cash sur 9 et 12 mois, vend si elles font moins bien. Décide une fois par mois." },
  mois: { n: "Fin de mois", d: "Achète les obligations longues des États-Unis, du Canada et de l'Australie les 5 dernières séances du mois, puis les vend à découvert les 5 premières séances du mois suivant." },
  fonds: { n: "Fonds de pension", d: "Devance les gros fonds qui remettent leur portefeuille à 60 % d'actions et 40 % d'obligations : S&P 500 et Bourse de Toronto contre Trésor américain à 10 ans. Recalculé chaque soir." }
};
const NOM = { XLK: "Technologie", XLF: "Finance", XLV: "Santé", XLE: "Énergie", XLI: "Industrie", XLP: "Conso de base", XLU: "Services publics", XLY: "Conso plaisir", XLB: "Matériaux", GLD: "Or", IEF: "Obligations", BIL: "Bons du Trésor", SSO: "S&P 500 x2", QLD: "Nasdaq x2", QQQ: "Nasdaq 100", VIXY: "Peur (VIX)", MNQ: "Nasdaq, futures", MES: "S&P 500, futures", SXM: "Bourse de Toronto", ZT: "Trésor 2 ans", ZN: "Trésor 10 ans", UB: "Trésor 30 ans", MWN: "Trésor 30 ans", CGB: "Canada 10 ans", XT: "Australie 10 ans", EWJ: "Japon", EWG: "Allemagne", EWU: "Royaume-Uni", EWQ: "France", EWH: "Hong Kong", EWA: "Australie", EWC: "Canada", EWW: "Mexique", EWL: "Suisse", EWP: "Espagne", EWI: "Italie", EWN: "Pays-Bas", EWD: "Suède", EWS: "Singapour", EWT: "Taïwan", EWY: "Corée du Sud", EWZ: "Brésil", FXI: "Chine", INDA: "Inde" };
let E = store.get("etatIbkr", null), alertes = [], gist = store.get("gist", ""), err = "", occupe = false, plage = store.get("plage", "Tout"), filtre = "tout", ch = null;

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
const NQ = ["QQQ", "MNQ"];
const voirAlertes = () => alertes = (E?.alertes || []).map(a => ({ ...a, open: Date.now() - Date.parse(a.t) < 864e5 }));
function etatStrat(k) {   // [texte, classe de la pastille]
  const p = E.positions, s = E.signaux, q = p.find(x => NQ.includes(x.s));
  if (k === "base") { const n = p.filter(x => x.qui === "base" && x.s !== "BIL" && x.s !== "IEF").reduce((a, x) => a + x.part, 0); return [n > .01 ? `Investi à ${nf(n * 100, 0)} %` : "À l'abri", n > .01 ? "on" : ""] }
  if (k === "protection") return p.some(x => x.s === "VIXY") ? ["Déclenchée", "w"] : ["En veille", ""];
  if (["deux_ans", "mois", "fonds"].includes(k)) { const x = p.filter(x => x.qui === k), a = x.filter(x => x.s === "MES" || x.s === "SXM").sort((a, b) => Math.abs(b.part) - Math.abs(a.part))[0] || x[0]; return a ? [`${a.q > 0 ? "Acheteur" : "Vendeur"}${k === "fonds" ? " " + (NOM[a.s] || a.s).split(",")[0] : ""}`, "on"] : ["En attente", ""] }
  if (q) { const soir = !E.ouvert || E.ordres.find(o => NQ.includes(o.s) && o.etat === "filled")?.qui === "soir"; if (soir === (k === "soir")) return [q.q > 0 ? "À la hausse" : "À la baisse", "on"] }
  return ["En attente", ""];
}
function regime() { const b = E.regime?.bourse; return !b ? null : b.panique ? "panique" : b.fond }
const RG = { hausse: ["Hausse", "Le S&P 500 et le Nasdaq sont au-dessus de leur tendance de fond."], baisse: ["Baisse", "Le S&P 500 et le Nasdaq sont sous leur tendance de fond."], mitigé: ["Mitigé", "L'un des deux grands indices est en hausse de fond, l'autre en baisse."], panique: ["Panique", "La peur à 1 mois dépasse la peur à 3 mois. Risque de chute brutale."] };
function sante() {   // [niveau, texte]
  const ouvertes = alertes.filter(a => a.open).length;
  if (ouvertes) return ["e", ouvertes > 1 ? `${ouvertes} problèmes en cours` : "Un problème en cours"];
  if (!E) return ["o", err || "Pas encore branché"];
  if (E.ouvert && age() > 40) return ["w", "Données en retard"]; if (age() > 200) return ["w", "Robot silencieux"];
  const h = E.sante;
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
  ${kv("Pouvoir d'achat restant", usd(c.pouvoir))}`;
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
  <h2>Ce que fait le robot</h2>${kv("Exposition à la Bourse", nf(E.regime?.expo ?? 0, 2) + "x")}${kv("Détient", E.positions.filter(p => p.s !== "BIL" && p.s !== "IEF" && (!p.fut || p.s === "MNQ" || p.s === "MES" || p.s === "SXM")).sort((a, b) => Math.abs(b.part) - Math.abs(a.part)).map(p => `${p.q < 0 ? "vendeur " : ""}${esc(NOM[p.s] || p.s)} ${nf(Math.abs(p.part) * 100, 0)} %`).join("<br>") || "rien")}${kv("À l'abri", nf(E.positions.filter(p => p.s === "BIL" || p.s === "IEF").reduce((a, p) => a + p.part, 0) * 100, 0) + " %")}
  <p class="s mut">1x : comme détenir le S&amp;P 500 avec tout le compte.</p>
  ${v ? `<h2>Peur</h2><p class="mut">Alerte quand le VIX passe au-dessus du VIX 3 mois.</p>${jauge(Math.min(v.vix, v.vix3m) * .8, Math.max(v.vix, v.vix3m) * 1.2, [v.vix, "VIX " + nf(v.vix, 1)], [[0, v.vix3m, "color-mix(in srgb,var(--up) 45%,transparent)"], [v.vix3m, 999, "color-mix(in srgb,var(--dn) 55%,transparent)"]], [[v.vix3m, "3 mois " + nf(v.vix3m, 1)]])}` : ""}`;
}
const SIMU = `<p class="note">Simulation 2011-2026 : <b>+50 % par an</b>, perte max <b>13 %</b>. En vrai, compte plutôt 30 à 40 % par an, et une perte qui peut aller vers 25 %.</p>`;
function vAttente() {   // compte IBKR pas encore branché
  return `<h1>Compte IBKR <span class="pill">Argent fictif</span></h1><p class="rg mitigé" style="font-size:26px">Pas encore branché</p><p class="mut">Les robots tournent sur ton serveur. Le compte apparaîtra ici dès que la clé GitHub y sera posée.</p>${SIMU}<h2>Les ${Object.keys(S).length} stratégies</h2>` + Object.keys(S).map(k => `<section class="card"><div class="hd"><h3><i class="key" style="background:var(--c-${k})"></i>${S[k].n}</h3></div><p class="mut s">${S[k].d}</p></section>`).join("");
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
    base: () => { const b = s.base || {}; return (b.tendance || []).map(x => kv(x.s === "SPY" ? "S&amp;P 500, tendance de fond" : "Nasdaq 100, tendance de fond", `${pc(x.ecart, 1)}`, cl(x.ecart))).join("") + ((b.classement || []).length ? `<div class="kv"><span>Secteurs les plus forts</span><b>${b.classement.slice(0, 3).map(x => esc(NOM[x.s] || x.s)).join(", ")}</b></div>` : "") + (b.filtres ? kv("Crédit risqué (HYG)", b.filtres.credit ? "En hausse" : "En baisse, levier réduit", b.filtres.credit ? "up" : "dn") + kv("Pays émergents (VWO)", b.filtres.emergents ? "En hausse" : "En baisse, levier réduit", b.filtres.emergents ? "up" : "dn") : "") + (b.pays ? kv("Autres pays", b.pays.ouvert ? "Ouverts" : "Fermés", b.pays.ouvert ? "up" : "") + kv("Reste du monde sur 3 ans", pc(b.pays.monde, 0)) + kv("S&amp;P 500 sur 3 ans", pc(b.pays.us, 0)) : "") + (b.fin_mois ? kv("Prochaine révision", jourC(b.fin_mois)) : "") },
    zone: () => { const z = s.zone; if (!z) return kv("Dernier contrôle", "pas encore"); const m = (z.haut - z.bas) * .35 || 1; return jauge(z.bas - m, z.haut + m, [z.prix, nf(z.prix, 2)], [[z.bas, z.haut, "#3a545d"]], [[z.bas, nf(z.bas, 0)], [z.haut, nf(z.haut, 0)]]) + `<p class="s mut">QQQ au contrôle de ${heure(z.t)}. Pari sur la hausse au-dessus de la zone grise, sur la baisse en dessous.</p>${z.expo ? kv("Taille visée", nf(z.expo, 2) + "x le capital") : ""}` },
    soir: () => { const x = s.soir; return x ? jauge(0, 1, [x.place, nf(x.place * 100, 0) + " %"], [[0, x.seuil, "color-mix(in srgb,var(--c-soir) 65%,transparent)"]], [[0, "plus bas"], [1, "plus haut"]]) + `<p class="s mut">Place de QQQ dans sa journée. Achat s'il finit dans la partie violette (moins de ${nf(x.seuil * 100, 0)} %).</p>` : "" },
    protection: () => s.vix ? kv("VIX", nf(s.vix.vix, 1)) + kv("VIX 3 mois", nf(s.vix.vix3m, 1)) + kv("Alerte", s.vix.vix <= s.vix.vix3m ? "Non" : s.vix.part === 0 ? "Sans achat, S&amp;P 500 solide" : s.vix.part ? "Oui, " + nf(s.vix.part * 100, 0) + " %" : "Oui", s.vix.vix > s.vix.vix3m && s.vix.part !== 0 ? "warn" : "") : "",
    deux_ans: () => tenus("deux_ans"), fonds: () => tenus("fonds"), mois: () => (s.mois?.achat ? kv("Prochain achat", jourC(s.mois.achat)) : "") + tenus("mois")
  }, tenus = k => E.positions.filter(p => p.qui === k).map(p => kv(`${p.q > 0 ? "Acheteur" : "Vendeur"}, ${esc(NOM[p.s] || p.s)}`, `${nf(Math.abs(p.part) * 100, 0)} % du compte`)).join("");
  return `<h1>Les ${Object.keys(S).length} stratégies</h1>${SIMU}` + Object.keys(S).map(k => { const [t, c] = etatStrat(k), r = st[k]; return `<section class="card" id="s-${k}"><div class="hd"><h3><i class="key" style="background:var(--c-${k})"></i>${S[k].n}</h3><span class="pill ${c}">${t}</span></div>
    <p class="mut s">${S[k].d}</p>${kv("Gain", `${ga(r.gain)} (${pc(r.gain / d0)})`, cl(Math.round(r.gain)))}${k === "base" ? "" : kv("Trades gagnants", r.n ? `${r.ok} sur ${r.n}` : "aucun trade fini")}${courbeTrades(r.t, k)}${detail[k]()}${E.sante?.[k] ? `<div class="kv"><span>Santé</span><b class="${VO[E.sante[k].n][1]}">${feu(E.sante[k])}${VO[E.sante[k].n][0]}</b></div>` : ""}${S[k].ref ? `<p class="s mut">${S[k].ref}</p>` : ""}</section>` }).join("");
}
function vOrdres() {
  const l = E.ordres.filter(o => filtre === "tout" || o.qui === filtre); let j = "", h = "";
  for (const o of l) { const d = jourL(o.t); if (d !== j) h += `<p class="day">${d[0].toUpperCase() + d.slice(1)}</p>`; j = d; const ok = o.etat === "filled", ko = ["rejected", "canceled", "expired"].includes(o.etat);
    h += `<div class="row"><span class="nm"><i class="bar" style="background:var(--c-${o.qui})"></i><span><b>${o.sens > 0 ? "Achat" : "Vente"} ${esc(NOM[o.s] || o.s)}</b><span class="s">${heure(o.t)} · ${S[o.qui].n}</span></span></span><span><b>${ok && o.prix ? usd(o.val ?? o.q * o.prix) : nf(o.q, 0) + (o.fut ? " contrats" : " titres")}</b><span class="s ${ko ? "dn" : ""}">${ok ? o.fut ? `${nf(o.q, 0)} à ${nf(o.prix, 2)}` : `à ${nf(o.prix, 2)} $` : ko ? { rejected: "refusé", canceled: "annulé", expired: "expiré" }[o.etat] : "en attente"}</span></span></div>` }
  return `<h1>Ordres</h1><div class="chips" role="group" aria-label="Stratégie"><button data-f="tout" aria-pressed="${filtre === "tout"}">Tous</button>${Object.keys(S).map(k => `<button data-f="${k}" aria-pressed="${filtre === k}">${S[k].n}</button>`).join("")}</div>${h || `<p class="empty">${filtre === "tout" ? "Aucun ordre pour l’instant." : "Aucun ordre pour cette stratégie."}</p>`}<p class="s mut">Heures de ton téléphone.</p>`;
}
function vAlertes() {
  const [n, t] = sante(), pr = E?.prochain, noms = { zone: "contrôle de la zone de bruit", "zone-fin": "fermeture de la zone de bruit", base: "Dual Momentum", "soir-vente": "revente de l'achat du soir", "soir-achat": "achat du soir", "protection-lecture": "lecture du VIX", protection: "protection krach", taux: "obligations et fonds de pension", australie: "Australie fin de mois" };
  const a = x => `<div class="row"><span><b>${jourL(x.t).replace(/^./, c => c.toUpperCase())}, ${heure(x.t)}</b><span class="s">${esc(x.txt)}</span></span><span class="${x.open ? "dn" : "mut"}">${x.open ? "Récent" : "Ancien"}</span></div>`;
  return `<h1>État des robots</h1><p class="rg ${n === "e" ? "baisse" : n ? "mitigé" : "hausse"}" style="font-size:26px">${esc(t)}</p>
  ${E ? kv("Dernières données", `${jourC(E.maj.slice(0, 10))}, ${heure(E.maj)}`) : ""}${kv("Robot", "Sur ton serveur")}${pr ? kv("Prochain rendez-vous", `${jourC(pr.t.slice(0, 10))}, ${heure(pr.t)}`) + `<p class="s mut" style="text-align:right;margin-top:-4px">${esc(noms[pr.nom] || pr.nom)}</p>` : ""}
  ${E ? vSante() : ""}<h2>Problèmes techniques</h2>${alertes.map(a).join("") || `<p class="empty">Aucun problème signalé.</p>`}
  <h2>Tout arrêter</h2><p class="mut">Sur le serveur, dans robots/ibkr-serveur : <b>docker compose stop robots</b>. Les positions déjà ouvertes restent chez IBKR jusqu'à ce que tu les vendes.</p>`;
}
const VUES = { compte: vCompte, regime: vRegime, strategies: vStrategies, ordres: vOrdres, alertes: vAlertes };
const route = () => { const r = location.hash.slice(1).split("/"); return VUES[r[0]] ? r : ["compte"] };
function dessiner(haut) {
  const [r, sous] = route(), [n, t] = sante(); $("dot").className = "dot " + n; $("stamp").textContent = E ? `${t} · ${heure(E.maj)}` : t; const o = alertes.filter(a => a.open).length; $("badge").textContent = o || "";
  document.querySelectorAll("nav a").forEach(a => a.getAttribute("href") === "#" + r ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (ch) { ch.el.remove() } $("view").innerHTML = E || r === "alertes" ? VUES[r]() : vAttente();
  if (r === "compte" && E) courbe(); if (haut) { const c = sous && $("s-" + sous); c ? c.scrollIntoView() : scrollTo(0, 0); if (c) scrollBy(0, -16 - document.querySelector(".top").offsetHeight) }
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
  ch.chart.applyOptions({ timeScale: { timeVisible: plage === "1J" } }); ch.moi.setData(a); ch.spy.setData(b); ch.chart.timeScale().fitContent(); ch.base = plage === "1J" ? E.compte.veille : a[0]?.value || 1; ch.vide = a.length < 2; slot.hidden = ch.vide; lire();
}
function lire(v, t, s) {
  const e = $("cread"); if (!e || !ch) return; if (ch.vide) { e.textContent = "Pas encore de courbe sur cette période."; return }
  const x = v ?? E.compte.capital, q = !t ? "" : typeof t === "string" ? jourC(t) : new Date((t + new Date().getTimezoneOffset() * 60) * 1e3).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  e.innerHTML = `<i class="key"></i>Toi <b class="${cl(x - ch.base)}">${pc(x / ch.base - 1)}</b>${plage === "1J" ? "" : ` &nbsp; <i class="key b"></i>S&amp;P 500${s ? ` <b>${pc(s / ch.base - 1)}</b>` : ""}`}${q ? ` &nbsp; ${q}, ${usd(x)}` : ""}`;
}

// ---------- lecture des données
async function charger() {
  if (occupe) return; occupe = true; await lireCompte(); voirAlertes(); occupe = false; dessiner();
}
async function lireCompte() {
  try {
    if (!gist) {
      if (Date.now() - store.get("giT", 0) < 12e4) return; store.set("giT", Date.now());   // GitHub limite les lectures
      const r = await fetch(`https://api.github.com/users/${PROPRIO}/gists?per_page=100`, { cache: "no-store" }); if (!r.ok) throw 0;
      gist = (await r.json()).find(g => g.files[FICHIER])?.id || ""; if (!gist) { err = ""; return } store.set("gist", gist);
    }
    const r = await fetch(`https://gist.githubusercontent.com/${PROPRIO}/${gist}/raw/${FICHIER}?t=${Math.floor(Date.now() / 6e4)}`, { cache: "no-store" }); if (r.status === 404) { gist = ""; store.set("gist", "") } if (!r.ok) throw 0;
    const e = await r.json(); if (e.v !== 1 || e.courtier !== "ibkr") throw 0; if (!E || e.maj >= E.maj) { E = e; store.set("etatIbkr", e) } err = "";
  } catch { err = "Données indisponibles. Vérifie ta connexion." }
}

// ---------- gestes
document.addEventListener("click", e => {
  const b = e.target.closest("button,a"); if (!b) return;
  if (b.id === "refresh") { store.set("giT", 0); $("stamp").textContent = "Lecture…"; charger() }
  else if (b.dataset.plage) { plage = b.dataset.plage; store.set("plage", plage); document.querySelectorAll("[data-plage]").forEach(x => x.setAttribute("aria-pressed", x.dataset.plage === plage)); courbe() }
  else if (b.dataset.f) { filtre = b.dataset.f; dessiner() }
});
addEventListener("hashchange", () => dessiner(true));
document.addEventListener("visibilitychange", () => { if (!document.hidden) charger() });
setInterval(() => { if (!document.hidden) charger() }, 6e4);
voirAlertes(); dessiner(); charger();
// restes de l'ancien compte Alpaca et de ses notifications (arrêtés le 2 janv. 2027)
try { ["etat", "alertes", "alT", "src", "genres", "pId", "pEnv", "pOk"].forEach(k => localStorage.removeItem("robots." + k)); navigator.serviceWorker?.getRegistrations().then(l => l.forEach(x => x.unregister())) } catch {}
