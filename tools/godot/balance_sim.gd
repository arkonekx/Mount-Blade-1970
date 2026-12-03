extends SceneTree
## Symulator setek bitew — narzędzie do balansu, nie test.
##
## Uruchomienie:
##   godot --headless --path . -s res://tools/godot/balance_sim.gd -- 200
##
## Argument to liczba bitew na wariant (domyślnie 120). Wynik: `docs/balans.md`
## z tabelami oraz `docs/balans.json` z surowymi liczbami.
##
## Czego pilnujemy:
##   - czasu bitwy (czy starcia nie ciągną się do limitu 600 s),
##   - wyniku (wygrana/porażka/remis) — czy strona gracza nie jest z góry skazana,
##   - strat obu stron (czy walka jest krwawa, czy „nie trafiają w nic”),
##   - amunicji (czy piechota nie staje bez naboi w połowie bitwy),
##   - tempa: ile HP ubywa na sekundę.

const BattleSim = preload("res://scripts/battle/battle_sim.gd")
const UnitsData = preload("res://scripts/logic/units_data.gd")
const Difficulty = preload("res://scripts/logic/difficulty.gd")

const DT := 0.1          # krok symulacji
const MAX_STEPS := 7000  # 700 s przy DT — bezpieczny zapas nad MAX_TIME
const OUT_MD := "res://docs/balans.md"
const OUT_JSON := "res://docs/balans.json"

## Składy armii: od małej potyczki do dużego starcia.
const ARMIES := {
	"mała": [
		["us_inf_m16", "us_inf_m16", "us_inf_m60"],
		["su_inf_ak", "su_inf_ak", "su_inf_rpk"],
	],
	"średnia": [
		["us_inf_m16", "us_inf_m16", "us_inf_m60", "us_inf_law", "us_mech_m113", "us_arm_m60a1"],
		["su_inf_ak", "su_inf_ak", "su_inf_rpk", "su_inf_rpg", "su_mech_bmp1", "su_arm_t62"],
	],
	"duża": [
		["us_inf_m16", "us_inf_m16", "us_inf_m16", "us_inf_m60", "us_inf_law",
			"us_mech_m113", "us_mech_m113", "us_arm_m60a1", "us_arm_m60a1"],
		["su_inf_ak", "su_inf_ak", "su_inf_ak", "su_inf_rpk", "su_inf_rpg",
			"su_mech_bmp1", "su_mech_bmp1", "su_arm_t62", "su_arm_t62"],
	],
	"czołgi": [
		["us_arm_m60a1", "us_arm_m60a1", "us_mech_m113"],
		["su_arm_t62", "su_arm_t62", "su_mech_bmp1"],
	],
}

var _runs: Array = []
var stalemate_info: Array = []


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var per_variant: int = int(args[0]) if args.size() > 0 else 120
	print("== symulacja balansu: %d bitew na wariant ==" % per_variant)


	var quick := args.size() > 1 and str(args[1]) == "quick"
	for army_name in ARMIES:
		var terrains: Array = ["plains"] if quick else ["plains", "las", "miasto"]
		var skills: Array = [3] if quick else [2, 3, 4]
		for terrain in terrains:
			for skill in skills:
				_run_variant(str(army_name), terrain, skill, per_variant)

	_write_reports()
	quit(0)


## Jedna partia: `count` bitew o tych samych warunkach, różne ziarna.
func _run_variant(army_name: String, terrain: String, skill: int, count: int) -> void:
	var army: Array = ARMIES[army_name]
	var friends: Array = _to_units(army[0], "us")
	var enemies: Array = _to_units(army[1], "su")
	var wins := 0
	var losses := 0
	var draws := 0
	var times: Array = []
	var our_losses: Array = []
	var their_losses: Array = []
	var our_ammo_end: Array = []
	var shots := 0
	var hits := 0
	var kills := 0
	var shots_needed: Array = []

	for i in count:
		var sim = BattleSim.new(
			friends.duplicate(true),
			enemies.duplicate(true),
			{"skill": skill, "personality": ["aggressive", "cautious", "opportunist", "defender"][i % 4]},
			terrain,
			1000 + i * 37 + skill * 11,
			terrain == "noc"
		)
		var steps := 0
		var local_shots := 0
		var local_hits := 0
		var local_kills := 0
		var seen_events := 0
		var ammo_before: int = _army_ammo(sim, true)
		while sim.result == "" and steps < MAX_STEPS:
			# Gracz-bot: bez tego gracz stoi w miejscu, nie strzela i ginie
			# zawsze — mierzylibyśmy bezczynność, nie balans.
			if _player_alive(sim):
				# Bot nie „kręci się” jak człowiek przy myszy: ustawiamy mu
				# yaw wprost na cel, a potem tylko ruch. Wcześniej obrót przez
				# player_input wyprowadzał go na krawędź mapy (yaw≈90° →
				# idzie w +z zamiast w +x) i bitwa kończyła się remisem.
				var pu: Dictionary = _player_unit(sim)
				var tgt: Dictionary = sim._nearest_enemy(pu)
				if not tgt.is_empty():
					# Konwencja symulacji: yaw=0 patrzy w +x, x += cos(yaw),
					# z += sin(yaw). Dlatego kąt to atan2(dz, dx), NIE
					# atan2(dx, dz) — tamten dawał 90° przy wrogu na wschodzie,
					# bot szedł bokiem i wypadał za zachodnią krawędź mapy.
					pu["yaw"] = atan2(float(tgt["z"]) - float(pu["z"]),
						float(tgt["x"]) - float(pu["x"]))
					sim.yaw = float(pu["yaw"])
				sim.player_input(DT, _bot_forward(sim), 0.0)
				if steps % 3 == 0 and _aimed(sim):
					sim.player_fire()
			sim.update(DT)
			for event in sim.consume_events():
				var kind := str(event.get("kind", ""))
				if kind == "shot":
					local_shots += 1
				elif kind == "hit":
					local_hits += 1
					if bool(event.get("killed", false)):
						local_kills += 1
			steps += 1
		# domknięcie: wynik mógł się ustalić, zanim pętla się skończyła
		var res: String = sim.result if sim.result != "" else "stalemate"
		if res == "stalemate":
			var p: Dictionary = _player_unit(sim)
			var tgt: Dictionary = sim._nearest_enemy(p) if not p.is_empty() else {}
			var d := -1.0
			if not tgt.is_empty():
				d = sim._distance(p, tgt)
			var weapon: String = "-"
			if not tgt.is_empty():
				var w: Dictionary = sim._best_weapon(p, tgt)
				weapon = str(w.get("id", "BRAK"))
			stalemate_info.append("i=%d pers=%s: dystans gracz→wróg %.0f m, broń %s, amunicja %d"
				% [i, ["wróg agresywny","wróg ostrożny","wróg okazjonista","wróg obrońca"][i % 4],
				   d, weapon, _army_ammo(sim, true)])
		match res:
			"win": wins += 1
			"loss": losses += 1
			_: draws += 1
		times.append(sim.time)
		var alive_f := 0
		var alive_e := 0
		for unit in sim.units:
			if bool(unit["alive"]):
				if bool(unit["side"]): alive_f += 1
				else: alive_e += 1
		our_losses.append(friends.size() - alive_f)
		their_losses.append(enemies.size() - alive_e)
		our_ammo_end.append(_army_ammo(sim, true) * 100.0 / maxi(1, ammo_before))
		shots += local_shots
		hits += local_hits
		kills += local_kills
		if local_hits > 0:
			shots_needed.append(float(local_shots) / float(maxi(1, local_hits)))

	_runs.append({
		"armia": army_name, "teren": terrain, "umiejętność": skill,
		"bitwy": count, "wygrane": wins, "przegrane": losses, "remisy": draws,
		"czas_średni": _mean(times), "czas_max": _max(times),
		"straty_nasze": _mean(our_losses), "straty_wroga": _mean(their_losses),
		"amunicja_koniec": _mean(our_ammo_end),
		"strzały": shots, "trafienia": hits, "zniszczenia": kills,
		"na_trafienie": _mean(shots_needed),
	})
	print("  %-9s %-7s skill %d  W%d P%d R%d  czas %.0fs  strzały %d"
		% [army_name, terrain, skill, wins, losses, draws, _mean(times), shots])


## --- gracz-bot ---------------------------------------------------------------

## Bot strzela z dystansu, na jakim bronie faktycznie dosięgają:
## karabin 300 m, km 600, armata 900. Zatrzymanie na 150 m marnowało zasięg
## i w lesie (gdzie zasięg spada) kończyło się remisem — nikt nie mógł trafić.
const BOT_RANGE := 260.0
const BOT_KEEP := 40.0


func _player_unit(sim) -> Dictionary:
	for unit in sim.units:
		if bool(unit["is_player"]):
			return unit
	return {}


func _player_alive(sim) -> bool:
	var p: Dictionary = _player_unit(sim)
	return not p.is_empty() and bool(p["alive"])


## Bot idzie w stronę najbliższego wroga, aż wejdzie w zasięg.
func _bot_forward(sim) -> float:
	var p: Dictionary = _player_unit(sim)
	if p.is_empty():
		return 0.0
	var d: float = sim.distance_to_nearest_enemy()
	if d < 0.0:
		return 0.0
	if d > BOT_RANGE:
		return 1.0
	if d < BOT_KEEP:
		return -1.0
	return 0.0


## Bot obraca się w stronę wroga. W grze robi to mysz — tu wystarczy znak
## różnicy kątów, bo symulacja i tak nie wymaga precyzji.
func _bot_turn(sim) -> float:
	var p: Dictionary = _player_unit(sim)
	if p.is_empty():
		return 0.0
	var target: Dictionary = sim._nearest_enemy(p)
	if target.is_empty():
		return 0.0
	var dx: float = float(target["x"]) - float(p["x"])
	var dz: float = float(target["z"]) - float(p["z"])
	var want: float = atan2(dx, dz)
	var have: float = float(p["yaw"]) if p.has("yaw") else 0.0
	var diff: float = wrapf(want - have, -PI, PI)
	# player_input mnoży przez PLAYER_TURN_SPEED × dt (~0,22 rad/krok),
	# więc „turn” w skali -1..1 to pełna prędkość. Przy dużym błędzie
	# bot kręcił się w kółko i nigdy nie wycelował — stąd remisy.
	return clampf(diff / 0.22, -1.0, 1.0)


## Czy cel jest w stożku ~35° przed graczem (wtedy strzał ma sens).
func _aimed(sim) -> bool:
	var p: Dictionary = _player_unit(sim)
	if p.is_empty():
		return false
	var target: Dictionary = sim._nearest_enemy(p)
	if target.is_empty():
		return false
	var dx: float = float(target["x"]) - float(p["x"])
	var dz: float = float(target["z"]) - float(p["z"])
	var want: float = atan2(dz, dx)
	var have: float = float(p.get("yaw", 0.0))
	return absf(wrapf(want - have, -PI, PI)) < 0.6


func _to_units(ids: Array, side: String) -> Array:
	var out: Array = []
	for id in ids:
		out.append({"def_id": str(id), "cls": UnitsData.cls_of(str(id)), "side": side})
	return out


func _army_ammo(sim, friend_side: bool) -> int:
	var total := 0
	for unit in sim.units:
		if bool(unit["side"]) != friend_side:
			continue
		if not bool(unit["alive"]):
			continue
		for weapon_id in unit["mag"]:
			var entry: Dictionary = unit["mag"][weapon_id]
			total += int(entry["loaded"]) + int(entry["reserve"])
	return total


func _count_alive(sim, friend_side: bool) -> int:
	var n := 0
	for unit in sim.units:
		if bool(unit["side"]) == friend_side and bool(unit["alive"]):
			n += 1
	return n


func _mean(values: Array) -> float:
	if values.is_empty():
		return 0.0
	var s := 0.0
	for v in values:
		s += float(v)
	return s / values.size()


func _max(values: Array) -> float:
	var m := 0.0
	for v in values:
		m = maxf(m, float(v))
	return m


func _write_reports() -> void:
	var md := PackedStringArray()
	md.append("# Balans — wyniki symulacji")
	md.append("")
	md.append("Wygenerowane przez `tools/godot/balance_sim.gd`. Każdy wiersz to seria")
	md.append("bitew o identycznych warunkach, różniących się tylko ziarnem losowania.")
	md.append("")
	md.append("Uruchomienie ponownie:")
	md.append("")
	md.append("```bash")
	md.append("godot --headless --path . -s res://tools/godot/balance_sim.gd -- 200")
	md.append("```")
	md.append("")
	md.append("## Co mierzymy")
	md.append("")
	md.append("| Kolumna | Znaczenie |")
	md.append("|---|---|")
	md.append("| W / P / R | wygrane / przegrane / remisy strony gracza |")
	md.append("| czas | średni czas bitwy w sekundach |")
	md.append("| straty | średnia liczba straconych jednostek (nasze / wroga) |")
	md.append("| amunicja | ile procent amunicji zostało na koniec bitwy |")
	md.append("| strzały→trafienie | ile strzałów średnio przypada na jedno trafienie |")
	md.append("")

	md.append("## Zbiorczo")
	md.append("")
	md.append("| Armia | Teren | Skill | W | P | R | Czas | Nasze straty | Straty wroga | Amunicja | Strzały/traf. |")
	md.append("|---|---|---|---|---|---|---|---|---|---|---|")
	var total_w := 0
	var total_l := 0
	var total_d := 0
	for r in _runs:
		total_w += int(r["wygrane"])
		total_l += int(r["przegrane"])
		total_d += int(r["remisy"])
		md.append("| %s | %s | %d | %d | %d | %d | %.0f s | %.1f | %.1f | %.0f%% | %.1f |"
			% [r["armia"], r["teren"], r["umiejętność"], r["wygrane"], r["przegrane"],
			   r["remisy"], r["czas_średni"], r["straty_nasze"], r["straty_wroga"],
			   r["amunicja_koniec"], r["na_trafienie"]])
	md.append("")
	md.append("**Razem: %d wygranych, %d przegranych, %d remisów (%.0f%% zwycięstw).**"
		% [total_w, total_l, total_d, 100.0 * total_w / maxi(1, total_w + total_l + total_d)])
	md.append("")

	# sekcje z wnioskami
	md.append("## Wnioski")
	md.append("")
	md.append(_conclusions(total_w, total_l, total_d))
	md.append("")

	# szczegółowo: rozbicie po terenie i umiejętności
	md.append("## Rozbicie po terenie")
	md.append("")
	md.append("| Teren | Wygrane | Przegrane | Czas |")
	md.append("|---|---|---|---|")
	for terrain in ["plains", "las", "miasto"]:
		var w := 0
		var l := 0
		var t := 0.0
		var n := 0
		for r in _runs:
			if str(r["teren"]) != terrain:
				continue
			w += int(r["wygrane"])
			l += int(r["przegrane"])
			t += float(r["czas_średni"]) * int(r["bitwy"])
			n += int(r["bitwy"])
		md.append("| %s | %d | %d | %.0f s |" % [terrain, w, l, t / maxi(1, n)])
	md.append("")
	md.append("## Rozbicie po umiejętności wroga")
	md.append("")
	md.append("| Skill | Wygrane | Przegrane |")
	md.append("|---|---|---|")
	for skill in [2, 3, 4]:
		var w := 0
		var l := 0
		for r in _runs:
			if int(r["umiejętność"]) != skill:
				continue
			w += int(r["wygrane"])
			l += int(r["przegrane"])
		md.append("| %d | %d | %d |" % [skill, w, l])

	var f := FileAccess.open(OUT_MD, FileAccess.WRITE)
	if f:
		f.store_string("\n".join(md))
		f.close()
	var j := FileAccess.open(OUT_JSON, FileAccess.WRITE)
	if j:
		j.store_string(JSON.stringify(_runs, "  "))
		j.close()
	if not stalemate_info.is_empty():
		print("\nRemisy — dlaczego:")
		for line in stalemate_info:
			print("  " + str(line))
	print("zapisano %s i %s" % [OUT_MD, OUT_JSON])


func _conclusions(w: int, l: int, d: int) -> String:
	var out := PackedStringArray()
	var total := maxi(1, w + l + d)
	var win_rate := 100.0 * w / total
	if win_rate < 35.0:
		out.append("- Strona gracza przegrywa za często (%.0f%% zwycięstw)." % win_rate)
	elif win_rate > 70.0:
		out.append("- Strona gracza wygrywa za łatwo (%.0f%% zwycięstw)." % win_rate)
	else:
		out.append("- Bilans zwycięstw jest sensowny: %.0f%%." % win_rate)

	var slow := 0
	for r in _runs:
		if float(r["czas_średni"]) > 420.0:
			slow += 1
	out.append("- Bitwy dłuższe niż 7 minut: %d z %d wariantów." % [slow, _runs.size()])

	var starved := 0
	for r in _runs:
		if float(r["amunicja_koniec"]) < 15.0:
			starved += 1
	out.append("- Warianty kończące się niemal bez amunicji (<15%%): %d z %d."
		% [starved, _runs.size()])

	var bloody := 0
	for r in _runs:
		if float(r["straty_wroga"]) < 0.8 * float(r["straty_nasze"]):
			bloody += 1
	if bloody > _runs.size() / 2:
		out.append("- Wróg ponosi wyraźnie mniejsze straty niż my — przewaga ognia po jego stronie.")
	elif bloody < _runs.size() / 4:
		out.append("- Wróg ponosi większe straty niż my — nasza strona ma przewagę ognia.")
	return "\n".join(out)
