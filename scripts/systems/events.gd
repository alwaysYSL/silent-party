extends Node
## Event bus global (autoload "Events").
## Sistem gameplay tidak saling memanggil langsung; mereka emit/subscribe di sini.

# --- kill & mayat ---
signal kill_committed(victim: Node, cause: String, pos: Vector2, witnessed: bool)
signal body_discovered(body: Node, by: Node)
signal body_hidden(body: Node)

# --- AI & polisi ---
signal noise(pos: Vector2, radius: float, amount: float, kind: String)
signal report_filed(pos: Vector2, saw_player: bool)
signal alert_changed(level: int)
signal police_dispatched(eta: float)
signal police_arrived()
signal chase_changed(active: bool)

# --- pemain ---
signal player_caught(reason: String)
signal context_changed(label_key: String, enabled: bool, progress: float)
signal stamina_changed(value: float)

# --- trap ---
signal trap_triggered(trap: Node, pos: Vector2)
signal multikill(count: int, pos: Vector2)

# --- skor & UI ---
signal score_changed(points: int)
signal kills_changed(kills: int, total: int)
signal popup(text: String, pos: Vector2, color: Color)
signal feed(text: String)
signal level_completed()
signal screen_shake(strength: float, duration: float)
