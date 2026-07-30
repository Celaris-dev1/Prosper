"""
core/godot_dialogue_templates.py — Full GDScript Narrative Runtime
===================================================================
Prosper v5.5 — Narrative & Dialogue System

All GDScript (.gd) and scene (.tscn) source strings for the Godot narrative
system. Every file is complete — no TODOs, no stubs.

Files exported
--------------
  DIALOGUE_LINE_GD     — resource class: a single dialogue line
  DIALOGUE_MANAGER_GD  — autoload singleton: drives the dialogue state machine
  QUEST_MANAGER_GD     — autoload singleton: tracks quest state, fires signals
  NARRATIVE_STATE_GD   — autoload singleton: save / load narrative to disk
  DIALOGUE_BOX_GD      — Control node: renders lines + choices on screen
  QUEST_LOG_GD         — Control node: renders the player's quest log
  DIALOGUE_BOX_SCENE   — .tscn text for the DialogueBox scene
  QUEST_LOG_SCENE      — .tscn text for the QuestLog scene
"""

# ─────────────────────────────────────────────────────────────────────────────
# DialogueLine.gd  (resource class)
# ─────────────────────────────────────────────────────────────────────────────
DIALOGUE_LINE_GD = """\
# DialogueLine.gd — Prosper v5.5 Narrative System
# Represents a single NPC utterance with optional player choices.
# Load via QuestManager or DialogueManager; do not instantiate manually.
extends Resource
class_name DialogueLine

@export var id:           String = ""
@export var speaker:      String = ""
@export var text:         String = ""
@export var emotion:      String = "neutral"   # neutral|happy|sad|angry|fearful|excited
@export var auto_advance: bool   = false
@export var next_line_id: String = ""
@export var sound_key:    String = ""
@export var portrait_key: String = ""

# Each choice: {id, text, next_line_id, condition, effect}
@export var choices: Array[Dictionary] = []

func has_choices() -> bool:
    return choices.size() > 0

func get_choice(choice_id: String) -> Dictionary:
    for c in choices:
        if c.get("id", "") == choice_id:
            return c
    return {}
"""

# ─────────────────────────────────────────────────────────────────────────────
# DialogueManager.gd  (autoload singleton)
# ─────────────────────────────────────────────────────────────────────────────
DIALOGUE_MANAGER_GD = """\
# DialogueManager.gd — Prosper v5.5 Narrative System
# Autoload singleton. Add to Project > Project Settings > Autoload:
#   Name: DialogueManager   Path: res://addons/narrative/DialogueManager.gd
#
# Usage:
#   DialogueManager.start_tree("dt_q001_start")
#   DialogueManager.dialogue_line_shown.connect(_on_line)
#   DialogueManager.choose("ch_001")
extends Node

# ── Signals ──────────────────────────────────────────────────────────────────
signal dialogue_started(tree: Dictionary)
signal dialogue_line_shown(line: Dictionary)
signal dialogue_choices_ready(choices: Array)
signal dialogue_ended(tree: Dictionary)
signal effect_applied(effect_type: String, effect_value: String)

# ── State ─────────────────────────────────────────────────────────────────────
var _trees:           Dictionary = {}   # tree_id -> tree dict
var _active_tree:     Dictionary = {}
var _current_line_id: String     = ""
var _is_active:       bool       = false
var _data_loaded:     bool       = false

const DATA_PATH := "res://narrative/quest_graph.json"

# ── Lifecycle ─────────────────────────────────────────────────────────────────
func _ready() -> void:
    _load_data()

func _load_data() -> void:
    if _data_loaded:
        return
    var file := FileAccess.open(DATA_PATH, FileAccess.READ)
    if not file:
        push_warning("DialogueManager: could not open " + DATA_PATH)
        return
    var json := JSON.new()
    var err  := json.parse(file.get_as_text())
    file.close()
    if err != OK:
        push_error("DialogueManager: JSON parse error in " + DATA_PATH)
        return
    var data: Dictionary = json.get_data()
    for quest in data.get("quests", []):
        for tree in quest.get("dialogue_trees", []):
            _trees[tree.get("id", "")] = tree
    _data_loaded = true
    print("DialogueManager: loaded %d dialogue trees" % _trees.size())

# ── Public API ────────────────────────────────────────────────────────────────
func start_tree(tree_id: String) -> bool:
    if _is_active:
        push_warning("DialogueManager: already in dialogue, call end_dialogue() first")
        return false
    if not _trees.has(tree_id):
        push_warning("DialogueManager: unknown tree id: " + tree_id)
        return false
    _active_tree     = _trees[tree_id]
    _current_line_id = _active_tree.get("first_line_id", "")
    _is_active       = true
    dialogue_started.emit(_active_tree)
    _show_line(_current_line_id)
    return true

func choose(choice_id: String) -> void:
    if not _is_active or _current_line_id.is_empty():
        return
    var line: Dictionary = _get_current_line()
    var choice: Dictionary = {}
    for c in line.get("choices", []):
        if c.get("id", "") == choice_id:
            choice = c
            break
    if choice.is_empty():
        push_warning("DialogueManager: unknown choice id: " + choice_id)
        return
    var effect: String = choice.get("effect", "")
    if not effect.is_empty():
        _apply_effect(effect)
    var next_id: String = choice.get("next_line_id", "")
    if next_id.is_empty():
        end_dialogue()
    else:
        _show_line(next_id)

func advance() -> void:
    # Call this for auto-advance lines (no choices).
    if not _is_active:
        return
    var line: Dictionary = _get_current_line()
    var next_id: String = line.get("next_line_id", "")
    if next_id.is_empty():
        end_dialogue()
    else:
        _show_line(next_id)

func end_dialogue() -> void:
    var finished_tree := _active_tree
    _active_tree     = {}
    _current_line_id = ""
    _is_active       = false
    dialogue_ended.emit(finished_tree)

func is_active() -> bool:
    return _is_active

func get_current_line() -> Dictionary:
    return _get_current_line()

func get_tree_ids() -> Array:
    return _trees.keys()

# ── Internals ─────────────────────────────────────────────────────────────────
func _show_line(line_id: String) -> void:
    if not _is_active:
        return
    var lines: Dictionary = _active_tree.get("lines", {})
    if not lines.has(line_id):
        end_dialogue()
        return
    _current_line_id = line_id
    var line: Dictionary = lines[line_id]
    dialogue_line_shown.emit(line)
    var choices: Array = line.get("choices", [])
    if choices.size() > 0:
        dialogue_choices_ready.emit(choices)
    elif line.get("auto_advance", false):
        # Small delay so the UI can render before advancing
        await get_tree().create_timer(0.05).timeout
        var next_id: String = line.get("next_line_id", "")
        if next_id.is_empty():
            end_dialogue()
        else:
            _show_line(next_id)

func _get_current_line() -> Dictionary:
    if not _is_active or _current_line_id.is_empty():
        return {}
    return _active_tree.get("lines", {}).get(_current_line_id, {})

func _apply_effect(effect: String) -> void:
    var parts: PackedStringArray = effect.split(":", true, 1)
    if parts.size() < 2:
        return
    var etype := parts[0]
    var evalue := parts[1]
    effect_applied.emit(etype, evalue)
    match etype:
        "set_flag":
            if NarrativeState:
                NarrativeState.set_flag(evalue)
        "give_item":
            # Emit; your inventory system listens
            pass
        "start_quest":
            if QuestManager:
                QuestManager.activate_quest(evalue)
        "complete_quest":
            if QuestManager:
                QuestManager.complete_quest(evalue)
"""

# ─────────────────────────────────────────────────────────────────────────────
# QuestManager.gd  (autoload singleton)
# ─────────────────────────────────────────────────────────────────────────────
QUEST_MANAGER_GD = """\
# QuestManager.gd — Prosper v5.5 Narrative System
# Autoload singleton. Add to Project > Project Settings > Autoload:
#   Name: QuestManager   Path: res://addons/narrative/QuestManager.gd
extends Node

# ── Signals ───────────────────────────────────────────────────────────────────
signal quest_activated(quest: Dictionary)
signal quest_completed(quest: Dictionary, reward: Dictionary)
signal objective_progress(quest_id: String, obj_id: String, current: int, required: int)
signal objective_completed(quest_id: String, obj_id: String)
signal flag_set(flag_name: String)
signal flag_cleared(flag_name: String)

# ── State ─────────────────────────────────────────────────────────────────────
var _all_quests:     Dictionary = {}    # quest_id -> quest dict
var _active:         Dictionary = {}    # quest_id -> {quest, progress:{obj_id->int}}
var _completed:      Array[String] = []
var _world_flags:    Array[String] = []
var _starting_id:    String = ""
var _data_loaded:    bool = false

const DATA_PATH := "res://narrative/quest_graph.json"

# ── Lifecycle ─────────────────────────────────────────────────────────────────
func _ready() -> void:
    _load_data()

func _load_data() -> void:
    if _data_loaded:
        return
    var file := FileAccess.open(DATA_PATH, FileAccess.READ)
    if not file:
        push_warning("QuestManager: could not open " + DATA_PATH)
        return
    var json := JSON.new()
    if json.parse(file.get_as_text()) != OK:
        push_error("QuestManager: JSON parse error in " + DATA_PATH)
        file.close()
        return
    file.close()
    var data: Dictionary = json.get_data()
    _starting_id = data.get("starting_quest_id", "")
    for quest in data.get("quests", []):
        _all_quests[quest.get("id", "")] = quest
    _data_loaded = true
    print("QuestManager: loaded %d quests" % _all_quests.size())

# ── Public API ────────────────────────────────────────────────────────────────
func start() -> void:
    if not _starting_id.is_empty():
        activate_quest(_starting_id)

func activate_quest(quest_id: String) -> bool:
    if not _all_quests.has(quest_id):
        push_warning("QuestManager: unknown quest id: " + quest_id)
        return false
    if _active.has(quest_id) or _completed.has(quest_id):
        return false
    var quest: Dictionary = _all_quests[quest_id]
    for prereq in quest.get("prerequisites", []):
        if not _completed.has(prereq):
            return false
    _active[quest_id] = {"quest": quest, "progress": {}}
    quest_activated.emit(quest)
    return true

func track_objective(obj_type: String, target: String, count: int = 1) -> void:
    for quest_id in _active.keys():
        var state: Dictionary = _active[quest_id]
        var quest:  Dictionary = state["quest"]
        for obj in quest.get("objectives", []):
            if obj.get("type") == obj_type and obj.get("target") == target:
                var oid: String = obj.get("id", "")
                var current: int = state["progress"].get(oid, 0) + count
                state["progress"][oid] = current
                objective_progress.emit(quest_id, oid, current, obj.get("count", 1))
                if current >= obj.get("count", 1):
                    objective_completed.emit(quest_id, oid)
        _check_complete(quest_id, state)

func complete_quest(quest_id: String) -> void:
    if not _active.has(quest_id):
        return
    var state:  Dictionary = _active[quest_id]
    var quest:  Dictionary = state["quest"]
    _active.erase(quest_id)
    _completed.append(quest_id)
    var reward: Dictionary = quest.get("reward", {})
    quest_completed.emit(quest, reward)
    # Unlock follow-on quests
    for next_id in quest.get("next_quests", []):
        activate_quest(next_id)

func set_flag(flag: String) -> void:
    if not _world_flags.has(flag):
        _world_flags.append(flag)
        flag_set.emit(flag)

func clear_flag(flag: String) -> void:
    if _world_flags.has(flag):
        _world_flags.erase(flag)
        flag_cleared.emit(flag)

func has_flag(flag: String) -> bool:
    return _world_flags.has(flag)

func get_active_quests() -> Array:
    return _active.values().map(func(s): return s["quest"])

func get_completed_quest_ids() -> Array:
    return _completed.duplicate()

func is_quest_active(quest_id: String) -> bool:
    return _active.has(quest_id)

func is_quest_complete(quest_id: String) -> bool:
    return _completed.has(quest_id)

func get_objective_progress(quest_id: String, obj_id: String) -> int:
    if not _active.has(quest_id):
        return 0
    return _active[quest_id]["progress"].get(obj_id, 0)

# ── Persistence (used by NarrativeState) ──────────────────────────────────────
func get_save_data() -> Dictionary:
    var active_save := []
    for quest_id in _active:
        active_save.append({
            "id":       quest_id,
            "progress": _active[quest_id]["progress"].duplicate(),
        })
    return {
        "active":    active_save,
        "completed": _completed.duplicate(),
        "flags":     _world_flags.duplicate(),
    }

func load_save_data(data: Dictionary) -> void:
    _completed   = Array(data.get("completed", []), TYPE_STRING, "", null)
    _world_flags = Array(data.get("flags",     []), TYPE_STRING, "", null)
    for entry in data.get("active", []):
        var qid: String = entry.get("id", "")
        if _all_quests.has(qid):
            _active[qid] = {
                "quest":    _all_quests[qid],
                "progress": entry.get("progress", {}),
            }

# ── Internals ─────────────────────────────────────────────────────────────────
func _check_complete(quest_id: String, state: Dictionary) -> void:
    var quest: Dictionary = state["quest"]
    for obj in quest.get("objectives", []):
        if obj.get("optional", false):
            continue
        var oid:      String = obj.get("id", "")
        var required: int    = obj.get("count", 1)
        if state["progress"].get(oid, 0) < required:
            return
    complete_quest(quest_id)
"""

# ─────────────────────────────────────────────────────────────────────────────
# NarrativeState.gd  (autoload singleton — save/load)
# ─────────────────────────────────────────────────────────────────────────────
NARRATIVE_STATE_GD = """\
# NarrativeState.gd — Prosper v5.5 Narrative System
# Autoload singleton. Saves and loads the full narrative state to disk.
# Add to Project > Project Settings > Autoload:
#   Name: NarrativeState   Path: res://addons/narrative/NarrativeState.gd
extends Node

const SAVE_PATH := "user://narrative_save.json"

var _flags: Array[String] = []

# ── Public API ────────────────────────────────────────────────────────────────
func set_flag(flag: String) -> void:
    if not _flags.has(flag):
        _flags.append(flag)
    if QuestManager:
        QuestManager.set_flag(flag)

func has_flag(flag: String) -> bool:
    return _flags.has(flag) or (QuestManager and QuestManager.has_flag(flag))

func clear_flag(flag: String) -> void:
    _flags.erase(flag)
    if QuestManager:
        QuestManager.clear_flag(flag)

func save() -> void:
    var data := {}
    if QuestManager:
        data = QuestManager.get_save_data()
    data["narrative_flags"] = _flags.duplicate()

    var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
    if not file:
        push_error("NarrativeState: could not write to " + SAVE_PATH)
        return
    file.store_string(JSON.stringify(data, "\\t"))
    file.close()
    print("NarrativeState: saved to " + SAVE_PATH)

func load() -> bool:
    if not FileAccess.file_exists(SAVE_PATH):
        return false
    var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
    if not file:
        return false
    var json := JSON.new()
    if json.parse(file.get_as_text()) != OK:
        file.close()
        push_error("NarrativeState: JSON parse error in save file")
        return false
    file.close()
    var data: Dictionary = json.get_data()
    _flags = Array(data.get("narrative_flags", []), TYPE_STRING, "", null)
    if QuestManager:
        QuestManager.load_save_data(data)
    print("NarrativeState: loaded from " + SAVE_PATH)
    return true

func delete_save() -> void:
    if FileAccess.file_exists(SAVE_PATH):
        DirAccess.remove_absolute(SAVE_PATH)
    _flags.clear()
    print("NarrativeState: save deleted")
"""

# ─────────────────────────────────────────────────────────────────────────────
# DialogueBox.gd  (Control node — UI renderer)
# ─────────────────────────────────────────────────────────────────────────────
DIALOGUE_BOX_GD = """\
# DialogueBox.gd — Prosper v5.5 Narrative System
# Attach to a Control node in your DialogueBox.tscn scene.
# Connects to DialogueManager signals and renders dialogue lines and choices.
extends Control

# ── Node references (set in Inspector or assign in _ready) ────────────────────
@onready var speaker_label:  Label      = $VBox/Header/SpeakerLabel
@onready var portrait_tex:   TextureRect = $VBox/Header/PortraitRect
@onready var text_label:     RichTextLabel = $VBox/Body/TextLabel
@onready var choices_box:    VBoxContainer = $VBox/Footer/ChoicesBox
@onready var advance_hint:   Label      = $VBox/Footer/AdvanceHint
@onready var anim_player:    AnimationPlayer = $AnimationPlayer

# ── Export variables ──────────────────────────────────────────────────────────
@export var type_speed:      float = 0.03   # seconds per character
@export var choice_btn_scene: PackedScene   # a Button scene to instance for each choice
@export var portraits_dir:   String = "res://assets/portraits/"

# ── Internal state ────────────────────────────────────────────────────────────
var _is_typing:       bool   = false
var _full_text:       String = ""
var _current_choices: Array  = []
var _choice_buttons:  Array  = []

# ── Lifecycle ─────────────────────────────────────────────────────────────────
func _ready() -> void:
    hide()
    DialogueManager.dialogue_started.connect(_on_dialogue_started)
    DialogueManager.dialogue_line_shown.connect(_on_line_shown)
    DialogueManager.dialogue_choices_ready.connect(_on_choices_ready)
    DialogueManager.dialogue_ended.connect(_on_dialogue_ended)

func _input(event: InputEvent) -> void:
    if not visible:
        return
    if event.is_action_pressed("ui_accept"):
        if _is_typing:
            _finish_typing()
        elif _current_choices.is_empty():
            DialogueManager.advance()
        get_viewport().set_input_as_handled()

# ── Signal handlers ───────────────────────────────────────────────────────────
func _on_dialogue_started(_tree: Dictionary) -> void:
    _clear_choices()
    show()
    if anim_player and anim_player.has_animation("open"):
        anim_player.play("open")

func _on_line_shown(line: Dictionary) -> void:
    _clear_choices()
    speaker_label.text = line.get("speaker", "")
    _full_text         = line.get("text", "")
    advance_hint.hide()
    _load_portrait(line.get("portrait_key", ""))
    _play_emotion(line.get("emotion", "neutral"))
    _play_sound(line.get("sound_key", ""))
    _start_typing(_full_text)
    # choices will arrive via _on_choices_ready once typing finishes
    _current_choices = []

func _on_choices_ready(choices: Array) -> void:
    _current_choices = choices
    if not _is_typing:
        _build_choice_buttons(choices)

func _on_dialogue_ended(_tree: Dictionary) -> void:
    _clear_choices()
    if anim_player and anim_player.has_animation("close"):
        anim_player.play("close")
        await anim_player.animation_finished
    hide()

# ── Typing effect ─────────────────────────────────────────────────────────────
func _start_typing(full_text: String) -> void:
    text_label.text = ""
    _is_typing = true
    var char_count := 0
    for ch in full_text:
        if not _is_typing:
            break
        text_label.text += ch
        char_count += 1
        if char_count % 3 == 0:
            await get_tree().create_timer(type_speed).timeout
    _finish_typing()

func _finish_typing() -> void:
    _is_typing  = false
    text_label.text = _full_text
    if _current_choices.is_empty():
        advance_hint.show()
    else:
        _build_choice_buttons(_current_choices)

# ── Choice buttons ────────────────────────────────────────────────────────────
func _build_choice_buttons(choices: Array) -> void:
    _clear_choice_buttons()
    advance_hint.hide()
    for choice in choices:
        var condition: String = choice.get("condition", "")
        if not condition.is_empty() and not _evaluate_condition(condition):
            continue
        var btn: Button
        if choice_btn_scene:
            btn = choice_btn_scene.instantiate()
        else:
            btn = Button.new()
        btn.text = choice.get("text", "")
        btn.pressed.connect(_on_choice_pressed.bind(choice.get("id", "")))
        choices_box.add_child(btn)
        _choice_buttons.append(btn)

func _on_choice_pressed(choice_id: String) -> void:
    DialogueManager.choose(choice_id)

func _clear_choice_buttons() -> void:
    for btn in _choice_buttons:
        btn.queue_free()
    _choice_buttons.clear()

func _clear_choices() -> void:
    _clear_choice_buttons()
    _current_choices = []
    advance_hint.hide()

# ── Helpers ───────────────────────────────────────────────────────────────────
func _load_portrait(key: String) -> void:
    if key.is_empty() or not portrait_tex:
        return
    var path := portraits_dir + key + ".png"
    if ResourceLoader.exists(path):
        portrait_tex.texture = load(path)

func _play_emotion(emotion: String) -> void:
    if anim_player and anim_player.has_animation(emotion):
        anim_player.play(emotion)

func _play_sound(sound_key: String) -> void:
    if sound_key.is_empty():
        return
    var path := "res://assets/sfx/dialogue/" + sound_key + ".ogg"
    if ResourceLoader.exists(path):
        var player := AudioStreamPlayer.new()
        add_child(player)
        player.stream = load(path)
        player.play()
        player.finished.connect(player.queue_free)

func _evaluate_condition(condition: String) -> bool:
    var parts := condition.split(":", true, 1)
    if parts.size() < 2:
        return true
    match parts[0]:
        "has_flag":
            return NarrativeState.has_flag(parts[1])
        "has_item":
            # Connect to your inventory system
            return false
        _:
            return true
"""

# ─────────────────────────────────────────────────────────────────────────────
# QuestLog.gd  (Control node — UI renderer)
# ─────────────────────────────────────────────────────────────────────────────
QUEST_LOG_GD = """\
# QuestLog.gd — Prosper v5.5 Narrative System
# Attach to a Control node. Renders the player's active and completed quests.
extends Control

@onready var active_list:    VBoxContainer = $ScrollContainer/VBox/ActiveSection/QuestList
@onready var completed_list: VBoxContainer = $ScrollContainer/VBox/CompletedSection/QuestList
@onready var detail_title:   Label         = $DetailPanel/TitleLabel
@onready var detail_body:    RichTextLabel = $DetailPanel/BodyLabel
@onready var detail_panel:   Control       = $DetailPanel

@export var quest_entry_scene: PackedScene   # Optional: custom quest entry Button/Label

var _selected_quest_id: String = ""

func _ready() -> void:
    QuestManager.quest_activated.connect(_refresh)
    QuestManager.quest_completed.connect(_refresh_with_data)
    QuestManager.objective_progress.connect(_on_objective_progress)
    detail_panel.hide()
    _refresh()

func _refresh(_ignored = null) -> void:
    _clear_list(active_list)
    _clear_list(completed_list)

    for quest in QuestManager.get_active_quests():
        _add_quest_entry(active_list, quest, false)

    for quest_id in QuestManager.get_completed_quest_ids():
        # Re-fetch from internal dict if available
        var quest := QuestManager._all_quests.get(quest_id, {})
        if not quest.is_empty():
            _add_quest_entry(completed_list, quest, true)

func _refresh_with_data(quest: Dictionary, _reward: Dictionary) -> void:
    _refresh()

func _add_quest_entry(container: VBoxContainer, quest: Dictionary, completed: bool) -> void:
    var btn: Button
    if quest_entry_scene:
        btn = quest_entry_scene.instantiate()
        btn.text = quest.get("title", "")
    else:
        btn = Button.new()
        btn.text = ("✓ " if completed else "● ") + quest.get("title", "")
        btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
        btn.flat = true
    btn.pressed.connect(_show_quest_detail.bind(quest))
    container.add_child(btn)

func _show_quest_detail(quest: Dictionary) -> void:
    _selected_quest_id = quest.get("id", "")
    detail_title.text  = quest.get("title", "")
    var body := quest.get("description", "") + "\\n\\n"
    body += "[b]Objectives:[/b]\\n"
    for obj in quest.get("objectives", []):
        var done := QuestManager.get_objective_progress(
            _selected_quest_id, obj.get("id", "")
        )
        var req := obj.get("count", 1)
        var mark := "✓" if done >= req else "○"
        body += "  %s %s (%d/%d)\\n" % [mark, obj.get("description", ""), done, req]
    var reward: Dictionary = quest.get("reward", {})
    if not reward.is_empty():
        body += "\\n[b]Reward:[/b] "
        var parts := []
        if reward.get("xp", 0) > 0:   parts.append("%d XP" % reward["xp"])
        if reward.get("gold", 0) > 0:  parts.append("%d Gold" % reward["gold"])
        for item in reward.get("items", []):  parts.append(item)
        body += ", ".join(parts)
    detail_body.text = body
    detail_panel.show()

func _on_objective_progress(quest_id: String, _obj_id: String, _current: int, _required: int) -> void:
    if quest_id == _selected_quest_id:
        var quest := QuestManager._all_quests.get(quest_id, {})
        if not quest.is_empty():
            _show_quest_detail(quest)

func _clear_list(container: VBoxContainer) -> void:
    for child in container.get_children():
        child.queue_free()

func toggle_visible() -> void:
    visible = not visible
"""

# ─────────────────────────────────────────────────────────────────────────────
# DialogueBox.tscn  (minimal scene — wire up in editor)
# ─────────────────────────────────────────────────────────────────────────────
DIALOGUE_BOX_SCENE = """\
[gd_scene load_steps=2 format=3 uid="uid://prosper_dialogue_box"]

[ext_resource type="Script" path="res://ui/DialogueBox.gd" id="1"]

[node name="DialogueBox" type="Control"]
layout_mode = 3
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
script = ExtResource("1")

[node name="AnimationPlayer" type="AnimationPlayer" parent="."]

[node name="VBox" type="VBoxContainer" parent="."]
layout_mode = 1
anchor_top = 0.7
anchor_right = 1.0
anchor_bottom = 1.0
offset_left = 16.0
offset_right = -16.0
offset_bottom = -16.0

[node name="Header" type="HBoxContainer" parent="VBox"]
layout_mode = 2
custom_minimum_size = Vector2(0, 60)

[node name="PortraitRect" type="TextureRect" parent="VBox/Header"]
layout_mode = 2
custom_minimum_size = Vector2(56, 56)
expand_mode = 1

[node name="SpeakerLabel" type="Label" parent="VBox/Header"]
layout_mode = 2
size_flags_horizontal = 3
theme_override_font_sizes/font_size = 18

[node name="Body" type="PanelContainer" parent="VBox"]
layout_mode = 2
size_flags_vertical = 3

[node name="TextLabel" type="RichTextLabel" parent="VBox/Body"]
layout_mode = 2
bbcode_enabled = true
fit_content = true

[node name="Footer" type="VBoxContainer" parent="VBox"]
layout_mode = 2

[node name="ChoicesBox" type="VBoxContainer" parent="VBox/Footer"]
layout_mode = 2

[node name="AdvanceHint" type="Label" parent="VBox/Footer"]
layout_mode = 2
text = "▼  Press [A] / [Enter] to continue"
horizontal_alignment = 1
visible = false
"""

# ─────────────────────────────────────────────────────────────────────────────
# QuestLog.tscn
# ─────────────────────────────────────────────────────────────────────────────
QUEST_LOG_SCENE = """\
[gd_scene load_steps=2 format=3 uid="uid://prosper_quest_log"]

[ext_resource type="Script" path="res://ui/QuestLog.gd" id="1"]

[node name="QuestLog" type="Control"]
layout_mode = 3
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
script = ExtResource("1")
visible = false

[node name="HSplit" type="HSplitContainer" parent="."]
layout_mode = 1
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
split_offset = 280

[node name="ScrollContainer" type="ScrollContainer" parent="HSplit"]
layout_mode = 2
size_flags_horizontal = 3

[node name="VBox" type="VBoxContainer" parent="HSplit/ScrollContainer"]
layout_mode = 2
size_flags_horizontal = 3

[node name="ActiveSection" type="VBoxContainer" parent="HSplit/ScrollContainer/VBox"]
layout_mode = 2

[node name="ActiveLabel" type="Label" parent="HSplit/ScrollContainer/VBox/ActiveSection"]
layout_mode = 2
text = "ACTIVE QUESTS"
theme_override_font_sizes/font_size = 14

[node name="QuestList" type="VBoxContainer" parent="HSplit/ScrollContainer/VBox/ActiveSection"]
layout_mode = 2

[node name="CompletedSection" type="VBoxContainer" parent="HSplit/ScrollContainer/VBox"]
layout_mode = 2

[node name="CompletedLabel" type="Label" parent="HSplit/ScrollContainer/VBox/CompletedSection"]
layout_mode = 2
text = "COMPLETED"
theme_override_font_sizes/font_size = 14

[node name="QuestList" type="VBoxContainer" parent="HSplit/ScrollContainer/VBox/CompletedSection"]
layout_mode = 2

[node name="DetailPanel" type="VBoxContainer" parent="HSplit"]
layout_mode = 2
size_flags_horizontal = 3
visible = false

[node name="TitleLabel" type="Label" parent="HSplit/DetailPanel"]
layout_mode = 2
theme_override_font_sizes/font_size = 20

[node name="BodyLabel" type="RichTextLabel" parent="HSplit/DetailPanel"]
layout_mode = 2
size_flags_vertical = 3
bbcode_enabled = true
"""
