extends SceneTree
## Test dźwięku: komplet plików, poprawność formatu WAV/OGG, działający parser
## i zdarzenia, które symulacja wystawia dla widoku.
##
## Najważniejsze, czego ten test pilnuje: **cicha awaria**. Gdy parser WAV nie
## wczyta pliku, gra działa dalej, tylko bez dźwięku — a tego nie widać ani
## w logu, ani w testach widoków. Tutaj każde zdjęcie jest sprawdzane wprost.

const Audio = preload("res://scripts/logic/audio.gd")
const BattleSim = preload("res://scripts/battle/battle_sim.gd")
const UnitsData = preload("res://scripts/logic/units_data.gd")

var failures: Array = []

## Pliki, bez których bitwa byłaby niema (broń po obu stronach, efekty walki).
const REQUIRED_WEAPONS: Array = [
	"rifle_us", "rifle_su", "hmg_us", "hmg_su",
	"at_us", "at_su", "gun_us", "gun_su",
	"dry_fire", "reload_rifle", "reload_heavy",
	"hit_flesh", "hit_metal", "explosion_big", "explosion_small",
	"steps_ground", "steps_urban",
]
const REQUIRED_ENGINES: Array = [
	"idle_tracked", "move_tracked", "track_clatter",
	"idle_wheeled", "move_wheeled", "gear_shift", "brake",
]
const REQUIRED_AMBIENT: Array = ["forest", "field", "urban", "rain", "night"]
const REQUIRED_UI: Array = ["click", "select", "error", "march", "battle_start", "victory", "defeat"]
const REQUIRED_MUSIC: Array = ["march_base", "march_tension"]


func _initialize() -> void:
	print("== test_audio ==")
	_test_files_exist()
	_test_wav_parse()
	_test_music()
	_test_simulation_events()
	_finish()


func _test_files_exist() -> void:
	var sets := {
		"weapons": [REQUIRED_WEAPONS, ".wav"],
		"engines": [REQUIRED_ENGINES, ".wav"],
		"ambient": [REQUIRED_AMBIENT, ".wav"],
		"ui": [REQUIRED_UI, ".wav"],
		"music": [REQUIRED_MUSIC, ".wav"],
	}
	for folder in sets:
		var keys: Array = sets[folder][0]
		var ext: String = sets[folder][1]
		for key in keys:
			var path := "res://assets/audio/%s/%s%s" % [folder, str(key), ext]
			_check(FileAccess.file_exists(path), "Brak pliku dźwięku %s" % path)
			if FileAccess.file_exists(path):
				var size := FileAccess.get_file_as_bytes(path).size()
				_check(size > 512, "Plik %s jest podejrzanie mały (%d B)" % [path, size])


## Parser WAV musi odczytać każdy efekt: format, częstotliwość i długość danych.
func _test_wav_parse() -> void:
	var loader := Audio.new()
	var checked := 0
	for folder in ["weapons", "engines", "ambient", "ui", "music"]:
		var keys: Array = {
			"weapons": REQUIRED_WEAPONS, "engines": REQUIRED_ENGINES,
			"ambient": REQUIRED_AMBIENT, "ui": REQUIRED_UI, "music": REQUIRED_MUSIC,
		}[folder]
		for key in keys:
			var s: AudioStreamWAV = loader.stream("%s/%s.wav" % [folder, str(key)])
			_check(s != null, "Parser nie wczytał %s/%s.wav" % [folder, str(key)])
			if s == null:
				continue
			checked += 1
			_check(s.mix_rate == 22050, "%s/%s.wav ma %d Hz, a projekt używa 22050"
				% [folder, str(key), s.mix_rate])
			var frames := s.data.size() / 2
			var seconds := float(frames) / float(s.mix_rate)
			_check(seconds > 0.05, "%s/%s.wav ma %.2f s — to nie jest efekt"
				% [folder, str(key), seconds])
			# cisza oznacza, że generator wyprodukował puste dane
			var peak := 0
			for i in range(0, mini(s.data.size(), 20000), 2):
				peak = maxi(peak, absi(s.data.decode_s16(i)))
			_check(peak > 300, "%s/%s.wav jest ciszą (szczyt %d)" % [folder, str(key), peak])
	_check(checked == REQUIRED_WEAPONS.size() + REQUIRED_ENGINES.size()
		+ REQUIRED_AMBIENT.size() + REQUIRED_UI.size() + REQUIRED_MUSIC.size(),
		"Wczytano %d plików WAV, a powinno być wszystkie" % checked)


## Muzyka jest w WAV (nie OGG), bo bez zaimportowanych zasobów Godot nie
## wczytuje Vorbisa w locie — a wtedy w grze zapadała cisza.
func _test_music() -> void:
	for key in REQUIRED_MUSIC:
		var path := "res://assets/audio/music/%s.wav" % str(key)
		var bytes := FileAccess.get_file_as_bytes(path)
		_check(bytes.size() > 400_000, "Muzyka %s jest za krótka (%d B)" % [path, bytes.size()])
		_check(bytes.size() > 12 and bytes.slice(0, 4).get_string_from_ascii() == "RIFF",
			"%s nie jest plikiem RIFF/WAV" % path)


## Symulacja musi wystawiać zdarzenia dla dźwięku — bez tego widok nie ma
## czego odtwarzać i gra milczy mimo poprawnych plików.
func _test_simulation_events() -> void:
	var sim = BattleSim.new(
		[{"def_id": "us_inf_m16", "cls": UnitsData.CLS_INFANTRY}],
		[{"def_id": "su_inf_akm", "cls": UnitsData.CLS_INFANTRY}],
		{"skill": 3, "personality": "cautious"},
		"pole", 1975, false
	)
	_check(sim.consume_events().size() == 0, "Świeża bitwa ma zdarzenia w kolejce")
	# strzał w pustkę też jest strzałem — głos broni musi się rozlec
	var shooter: Dictionary = sim.units[0]
	var target: Dictionary = sim.units[1]
	target["x"] = float(shooter["x"]) + 60.0
	target["z"] = float(shooter["z"])
	# Jednostki mają opóźnienie reakcji (READY_AT); bez przesunięcia czasu
	# _best_weapon zwraca pustkę, bo „broń jeszcze się przeładowuje”.
	sim.time = 5.0
	sim._fire(shooter, target, true)
	var events: Array = sim.consume_events()
	_check(events.size() > 0, "Strzał nie wystawił żadnego zdarzenia dźwiękowego")
	var kinds: Array = []
	for e in events:
		kinds.append(str(e["kind"]))
	_check(kinds.has("shot"), "Brak zdarzenia 'shot' po strzale (jest: %s)" % str(kinds))
	var shot: Dictionary = {}
	for e in events:
		if str(e["kind"]) == "shot":
			shot = e
	_check(str(shot.get("weapon", "")) == "rifle", "Zdarzenie strzału nie niesie broni")
	_check(str(shot.get("side", "")) in ["us", "su"], "Zdarzenie strzału nie niesie strony")
	_check(sim.consume_events().size() == 0, "Kolejka zdarzeń nie wyczyściła się po odbiorze")

	# pusty magazynek ma klikać, a nie milczeć
	# Każda broń jednostki musi być pusta — inaczej _best_weapon przeskoczy
	# na kolejną i wystrzeli, zamiast kliknąć pustym magazynkiem.
	for weapon_id in sim.units[0]["mag"]:
		sim.units[0]["mag"][weapon_id]["loaded"] = 0
		sim.units[0]["mag"][weapon_id]["reserve"] = 0
	sim._fire(sim.units[0], sim.units[1], true)
	var dry: Array = sim.consume_events()
	_check(not dry.is_empty() and str(dry[0]["kind"]) == "dry_fire",
		"Strzał bez amunicji nie wystawił zdarzenia 'dry_fire'")


func _check(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)
		print("  BŁĄD: " + message)


func _finish() -> void:
	if failures.is_empty():
		print("RESULT: PASS")
	else:
		print("RESULT: FAIL (%d błędów)" % failures.size())
		for f in failures:
			print("  - " + str(f))
	quit(0 if failures.is_empty() else 1)
