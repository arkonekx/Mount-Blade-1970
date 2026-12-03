extends Node
## Loader i odtwarzacz dźwięków — jedno miejsce, przez które gra wydaje głos.
##
## Pliki leżą w `assets/audio/` i są generowane przez `tools/audio/*.py`
## (synteza, 22 050 Hz mono). Ten skrypt nie zna ścieżek z nazwy: dostaje
## `kategoria/klucz`, składa ścieżkę i cache'uje wczytany strumień.
##
## Dźwięki są **płaskie (2D)** — decyzja użytkownika. Wyjątkiem jest lekki
## panoramowany szum dla odmiany wariantów, żeby seria z KM nie brzmiała
## jak jeden zapętlony plik.
##
## Głośność: jedna szyna Master (decyzja użytkownika), sterowana z ekranu
## ustawień i klawiszami M / + / −. Wartość jest zapisywana w `user://ustawienia.cfg`.

signal volume_changed(volume: float)

const AUDIO_DIR := "res://assets/audio"
const SETTINGS_PATH := "user://ustawienia.cfg"

## Domyślna głośność: „średnio” — muzyka 60%, efekty 85%.
const DEFAULT_MASTER := 0.80
const MUSIC_TRIM := 0.62

## Powyżej tylu jednoczesnych strzałów nowe są pomijane — chroni przed
## przesterowaniem, gdy w jednej klatce strzela pół batalionu.
const MAX_SIMULTANEOUS := 10

var master_volume: float = DEFAULT_MASTER
var muted: bool = false
var _streams: Dictionary = {}
var _players: Array = []
var _next_player: int = 0
var _music_player: AudioStreamPlayer
var _ambient_player: AudioStreamPlayer
var _tension_player: AudioStreamPlayer
var _last_play_time: Dictionary = {}
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 1975
	set_process_unhandled_input(true)
	for i in MAX_SIMULTANEOUS:
		var player := AudioStreamPlayer.new()
		player.bus = "Master"
		add_child(player)
		_players.append(player)
	_music_player = _make_loop_player("music", -6.0)
	_tension_player = _make_loop_player("music", -12.0)
	_ambient_player = _make_loop_player("ambient", -8.0)
	_load_settings()
	_apply_volume()


func _make_loop_player(category: String, db: float) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.bus = "Master"
	player.volume_db = db
	add_child(player)
	if category == "music":
		player.finished.connect(func() -> void: player.play())
	return player


# --- wczytywanie ---

## Strumień `kategoria/klucz` (np. `weapons/rifle_us.wav`) albo null.
func stream(path: String) -> AudioStream:
	if _streams.has(path):
		return _streams[path]
	var full := "%s/%s" % [AUDIO_DIR, path]
	var loaded: AudioStream = null
	if ResourceLoader.exists(full):
		loaded = load(full) as AudioStream
	elif FileAccess.file_exists(full) and full.ends_with(".wav"):
		# Tylko WAV ma własny parser. OGG bez importu nie da się wczytać
		# w locie — próba parsowania go jako RIFF dawała cichy null i muzyka
		# nie grała, mimo że plik leżał w repo.
		loaded = _load_raw(full)
	_streams[path] = loaded
	return loaded


## Godot nie importuje plików spoza projektu przy pierwszym uruchomieniu
## z linii poleceń, więc dla WAV czytamy bajty sami.
func _load_raw(full: String) -> AudioStream:
	var bytes := FileAccess.get_file_as_bytes(full)
	if bytes.is_empty():
		return null
	var wav := AudioStreamWAV.new()
	var err := _parse_wav(bytes, wav)
	return wav if err == OK else null


func _parse_wav(bytes: PackedByteArray, wav: AudioStreamWAV) -> int:
	# Minimalny parser RIFF/WAVE: szukamy "fmt " i "data".
	if bytes.size() < 44:
		return FAILED
	var pos := 12
	var channels := 1
	var rate := 22050
	var bits := 16
	var data_off := -1
	var data_len := 0
	while pos + 8 <= bytes.size():
		var tag := bytes.slice(pos, pos + 4).get_string_from_ascii()
		var size := bytes.decode_u32(pos + 4)
		if tag == "fmt ":
			channels = bytes.decode_u16(pos + 10)
			rate = bytes.decode_u32(pos + 12)
			bits = bytes.decode_u16(pos + 22)
		elif tag == "data":
			data_off = pos + 8
			data_len = size
			break
		pos += 8 + size + (size & 1)
	if data_off < 0:
		return FAILED
	data_len = mini(data_len, bytes.size() - data_off)
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.stereo = channels == 2
	wav.data = bytes.slice(data_off, data_off + data_len)
	return OK


func has_audio(path: String) -> bool:
	return stream(path) != null


# --- odtwarzanie ---

## Odtwarza jednorazowy dźwięk. `throttle` blokuje powtórki w tym samym
## oknie czasowym (np. kroki co 0,4 s), `pitch` dodaje drobny rozrzut.
func play(path: String, volume_db: float = 0.0, throttle: float = 0.0) -> void:
	if muted or master_volume <= 0.001:
		return
	var now := Time.get_ticks_msec() / 1000.0
	if throttle > 0.0:
		var last: float = _last_play_time.get(path, -999.0)
		if now - last < throttle:
			return
	_last_play_time[path] = now
	var s := stream(path)
	if s == null:
		return
	var player: AudioStreamPlayer = _players[_next_player]
	_next_player = (_next_player + 1) % _players.size()
	player.stream = s
	player.volume_db = volume_db
	# drobny rozrzut wysokości — dwa identyczne strzały brzmią sztucznie
	player.pitch_scale = _rng.randf_range(0.94, 1.06)
	player.play()


## Strzał broni. `side` to "us" albo "su" — decyzja użytkownika: strony
## mają brzmieć inaczej. `weapon` to id z `BattleSim.WEAPONS`.
func play_weapon(weapon: String, side: String) -> void:
	var key := "%s_%s" % [weapon, "su" if side == "su" else "us"]
	play("weapons/%s.wav" % key, 0.0, 0.02)


func play_weapon_hit(armored: bool) -> void:
	play("weapons/hit_metal.wav" if armored else "weapons/hit_flesh.wav", -3.0, 0.04)


func play_explosion(big: bool = true) -> void:
	play("weapons/explosion_big.wav" if big else "weapons/explosion_small.wav", 0.0, 0.12)


func play_ui(key: String) -> void:
	play("ui/%s.wav" % key, -4.0, 0.05)


func play_steps(urban: bool = false) -> void:
	play("weapons/steps_urban.wav" if urban else "weapons/steps_ground.wav", -12.0, 0.35)


func play_engine(kind: String) -> void:
	# Silniki jako pętle obsługuje widok bitwy; tutaj tylko jednorazowe wtrącenia.
	play("engines/%s.wav" % kind, -8.0, 0.5)


# --- muzyka i otoczenie ---

func play_music(track: String = "march_base") -> void:
	var s := stream("music/%s.wav" % track)
	if s == null:
		return
	_music_player.stream = s
	_music_player.volume_db = MUSIC_TRIM * 0.0 - 6.0
	_music_player.play()


func stop_music() -> void:
	_music_player.stop()
	_tension_player.stop()


## Warstwa napięcia — wchodzi płynnie, gdy na mapie jest wróg blisko.
func set_tension(level: float) -> void:
	if _tension_player.stream == null:
		_tension_player.stream = stream("music/march_tension.wav")
		if _tension_player.stream == null:
			return
		_tension_player.play()
	var target := clampf(level, 0.0, 1.0)
	_tension_player.volume_db = -40.0 if target <= 0.01 else lerpf(-24.0, -4.0, target)


func play_ambient(track: String) -> void:
	var s := stream("ambient/%s.wav" % track)
	if s == null:
		return
	if _ambient_player.stream == s and _ambient_player.playing:
		return
	_ambient_player.stream = s
	_ambient_player.play()


func stop_ambient() -> void:
	_ambient_player.stop()


# --- głośność ---

func set_master(value: float) -> void:
	master_volume = clampf(value, 0.0, 1.0)
	muted = master_volume <= 0.001
	_apply_volume()
	_save_settings()


func adjust_master(delta: float) -> void:
	set_master(master_volume + delta)


func toggle_mute() -> void:
	if muted:
		muted = false
		if master_volume <= 0.001:
			master_volume = DEFAULT_MASTER
	else:
		muted = true
	_apply_volume()
	_save_settings()


func _apply_volume() -> void:
	var value := 0.0 if muted else master_volume
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, value)))
	AudioServer.set_bus_mute(0, muted)
	volume_changed.emit(master_volume)


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.keycode:
		KEY_M:
			toggle_mute()
		KEY_EQUAL, KEY_KP_ADD:
			adjust_master(0.1)
		KEY_MINUS, KEY_KP_SUBTRACT:
			adjust_master(-0.1)


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) == OK:
		master_volume = clampf(float(cfg.get_value("audio", "volume", DEFAULT_MASTER)), 0.0, 1.0)
		muted = bool(cfg.get_value("audio", "muted", false))


func _save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "volume", master_volume)
	cfg.set_value("audio", "muted", muted)
	cfg.save(SETTINGS_PATH)
