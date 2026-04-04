"""Minimal i18n support. Supported languages: 'en', 'ru'."""
from __future__ import annotations

_lang: str = "en"

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # Language selection (always bilingual — shown before lang is chosen)
        "select_lang": "Select language / Выберите язык:",
        "lang_en": "  [1] English",
        "lang_ru": "  [2] Русский",
        "lang_choice": "  Choice [1]: ",

        # Mode selection
        "select_mode": "Select mode:",
        "mode_split": "  [1] Split Voicelines",
        "mode_va_mapping": "  [2] VA Mapping",
        "choice_prompt": "  Choice [1]: ",
        "enter_1_or_2": "  Enter 1 or 2.",

        # VA Mapping sub-menu
        "va_mapping_header": "VA Mapping:",
        "va_map_files": "  [1] Map files",
        "va_export_files": "  [2] Export files",

        # File / folder pickers
        "working_dir": "Working directory: {path}",
        "available_files": "  Available files:",
        "pick_file_prompt": "  Pick a file [1]: ",
        "available_folders": "  Available output folders:",
        "pick_folder_prompt": "  Pick a folder [1]: ",
        "available_states": "  Available mapping states:",
        "pick_state_prompt": "  Pick [1]: ",
        "enter_num": "  Enter a number between 1 and {n}.",
        "using_file": "  Found: {name}",
        "using_dir": "  Using: {name}/",
        "using_state": "  Using: {name}",
        "no_audio_files": "No audio files found in {path}",
        "no_output_folder": "Error: output/ folder not found inside {path}",
        "no_subfolders": "No subfolders found in {path}",
        "no_state_files": "No mapping state files found in {path}",
        "no_wav_files": "No WAV files found in {path}",
        "error_dir_not_found": "Error: directory not found: {path}",
        "error_input_missing": "Error: input/ folder not found inside {path}",

        # Split mode startup
        "loading_file": "Loading {name} …",
        "duration": "  Duration: {dur:.1f}s",
        "detecting_phrases": "Detecting phrases …",
        "found_phrases": "  Found {n} phrases",
        "loading_audio": "Loading audio into memory …",
        "loading_whisper": "Loading Whisper model '{model}' …",
        "whisper_ready": "  Whisper ready.",
        "whisper_not_installed": "  openai-whisper not installed — transcription disabled.",
        "whisper_load_failed": "  Whisper failed to load ({e}) — transcription disabled.",

        # Split mode resume
        "resuming_from": "Resuming from {name} …",
        "phrases_total": "  {total} phrases total, {done} done, {pending} pending",
        "resuming_at_phrase": "  Resuming at phrase {idx}",
        "last_saved": "  Last saved: {time}",

        # VA Mapping startup
        "found_wav": "  Found {n} WAV files",
        "parsing_tree": "Parsing reaction tree …",
        "files_total_pending": "  {total} files total, {pending} pending",
        "resuming_at_file": "  Resuming at file {idx}",

        # VA Mapping export
        "exported_n_files": "  Exported {n} files to mappings/sounds/",
        "no_mappings": "  No mappings recorded yet.",
        "warning_source": "  Warning: source not found: {path}",

        # editor.py display
        "playing": " ▶ PLAYING",
        "phrase_header": "  Phrase {idx} / {total}  [{status}]{play}",
        "start_label": "  Start : {time}{marker}",
        "end_label": "  End   : {time}{marker}  (dur: {dur:.3f}s)",
        "text_label": "  Text  : {text}",
        "file_label": "  File  : {filename}",
        "transcribing": "… transcribing …",
        "transcription_empty": "(empty)",
        "help_playback": "  [SPACE] Play/stop   [E] Export   [S] Skip   [P/N] Prev/Next",
        "help_playback_replace": "  [SPACE] Play/stop   [E] Replace   [S] Skip   [P/N] Prev/Next",
        "help_boundary": "  [↑ ↓] Toggle start/end boundary",
        "help_adjust": "  [← →] ±100ms   [, .] ±10ms",
        "help_misc": "  [R] Reset bounds   [T] Re-transcribe   [J] Jump   [Q] Quit",
        "transcribing_msg": "  Transcribing… (this may take a few seconds)",
        "whisper_unavailable": "  Whisper not available.",
        "filename_prompt": "  Filename: ",
        "exported_msg": "\n  Exported: {path}",
        "jump_prompt": "  Jump to (HH:MM:SS or MM:SS): ",
        "invalid_time": "  Invalid format. Use MM:SS or HH:MM:SS.",
        "state_saved": "\n  State saved. Bye.",

        # va_mapping_editor.py display
        "file_header": "  File {idx} / {total}  [{status}]",
        "map_help_play": "  [SPACE] Play/stop",
        "map_help_controls": "  [C] Create folder   [E] Map to selected   [S] Skip   [Q] Quit",
        "map_help_nav": "  [↑ ↓] Navigate tree   [→] Expand   [←] Collapse",
        "cannot_map_group": "\n  Cannot map to a group — navigate to a subfolder first.",
        "source_not_found": "\n  Source file not found: {path}",
        "new_folder_prompt": "  New folder name: ",

        # Status display values
        "status_pending": "pending",
        "status_exported": "exported",
        "status_skipped": "skipped",
        "status_mapped": "mapped",
    },
    "ru": {
        # Language selection
        "select_lang": "Select language / Выберите язык:",
        "lang_en": "  [1] English",
        "lang_ru": "  [2] Русский",
        "lang_choice": "  Выбор [1]: ",

        # Mode selection
        "select_mode": "Выберите режим:",
        "mode_split": "  [1] Разбить дорожку",
        "mode_va_mapping": "  [2] Маппинг VA",
        "choice_prompt": "  Выбор [1]: ",
        "enter_1_or_2": "  Введите 1 или 2.",

        # VA Mapping sub-menu
        "va_mapping_header": "Маппинг VA:",
        "va_map_files": "  [1] Маппинг файлов",
        "va_export_files": "  [2] Экспортировать файлы",

        # File / folder pickers
        "working_dir": "Рабочий каталог: {path}",
        "available_files": "  Доступные файлы:",
        "pick_file_prompt": "  Выберите файл [1]: ",
        "available_folders": "  Доступные папки вывода:",
        "pick_folder_prompt": "  Выберите папку [1]: ",
        "available_states": "  Доступные состояния маппинга:",
        "pick_state_prompt": "  Выбор [1]: ",
        "enter_num": "  Введите число от 1 до {n}.",
        "using_file": "  Найден: {name}",
        "using_dir": "  Используется: {name}/",
        "using_state": "  Используется: {name}",
        "no_audio_files": "Аудиофайлы не найдены в {path}",
        "no_output_folder": "Ошибка: папка output/ не найдена в {path}",
        "no_subfolders": "Подпапки не найдены в {path}",
        "no_state_files": "Файлы состояния маппинга не найдены в {path}",
        "no_wav_files": "WAV-файлы не найдены в {path}",
        "error_dir_not_found": "Ошибка: каталог не найден: {path}",
        "error_input_missing": "Ошибка: папка input/ не найдена в {path}",

        # Split mode startup
        "loading_file": "Загрузка {name} …",
        "duration": "  Длительность: {dur:.1f}с",
        "detecting_phrases": "Обнаружение фраз …",
        "found_phrases": "  Найдено {n} фраз",
        "loading_audio": "Загрузка аудио в память …",
        "loading_whisper": "Загрузка модели Whisper «{model}» …",
        "whisper_ready": "  Whisper готов.",
        "whisper_not_installed": "  openai-whisper не установлен — транскрипция отключена.",
        "whisper_load_failed": "  Не удалось загрузить Whisper ({e}) — транскрипция отключена.",

        # Split mode resume
        "resuming_from": "Продолжение с {name} …",
        "phrases_total": "  Фраз: {total}, готово: {done}, ожидает: {pending}",
        "resuming_at_phrase": "  Продолжение с фразы {idx}",
        "last_saved": "  Последнее сохранение: {time}",

        # VA Mapping startup
        "found_wav": "  Найдено {n} WAV-файлов",
        "parsing_tree": "Разбор дерева реакций …",
        "files_total_pending": "  Файлов: {total}, ожидает: {pending}",
        "resuming_at_file": "  Продолжение с файла {idx}",

        # VA Mapping export
        "exported_n_files": "  Экспортировано {n} файлов в mappings/sounds/",
        "no_mappings": "  Маппинги ещё не записаны.",
        "warning_source": "  Предупреждение: источник не найден: {path}",

        # editor.py display
        "playing": " ▶ ВОСПРОИЗВОДИТСЯ",
        "phrase_header": "  Фраза {idx} / {total}  [{status}]{play}",
        "start_label": "  Начало: {time}{marker}",
        "end_label": "  Конец : {time}{marker}  (дл: {dur:.3f}с)",
        "text_label": "  Текст : {text}",
        "file_label": "  Файл  : {filename}",
        "transcribing": "… транскрибируется …",
        "transcription_empty": "(пусто)",
        "help_playback": "  [SPACE] Воспр./стоп   [E] Экспорт   [S] Пропуск   [P/N] Назад/Дальше",
        "help_playback_replace": "  [SPACE] Воспр./стоп   [E] Заменить   [S] Пропуск   [P/N] Назад/Дальше",
        "help_boundary": "  [↑ ↓] Переключить начало/конец",
        "help_adjust": "  [← →] ±100мс   [, .] ±10мс",
        "help_misc": "  [R] Сброс   [T] Перетранскрибировать   [J] Перейти   [Q] Выход",
        "transcribing_msg": "  Транскрибирование… (может занять несколько секунд)",
        "whisper_unavailable": "  Whisper недоступен.",
        "filename_prompt": "  Имя файла: ",
        "exported_msg": "\n  Экспортировано: {path}",
        "jump_prompt": "  Перейти к (ЧЧ:ММ:СС или ММ:СС): ",
        "invalid_time": "  Неверный формат. Используйте ММ:СС или ЧЧ:ММ:СС.",
        "state_saved": "\n  Состояние сохранено. Пока.",

        # va_mapping_editor.py display
        "file_header": "  Файл {idx} / {total}  [{status}]",
        "map_help_play": "  [SPACE] Воспр./стоп",
        "map_help_controls": "  [C] Создать папку   [E] Маппинг   [S] Пропуск   [Q] Выход",
        "map_help_nav": "  [↑ ↓] Навигация   [→] Развернуть   [←] Свернуть",
        "cannot_map_group": "\n  Нельзя маппировать в группу — выберите подпапку.",
        "source_not_found": "\n  Исходный файл не найден: {path}",
        "new_folder_prompt": "  Имя новой папки: ",

        # Status display values
        "status_pending": "ожидает",
        "status_exported": "экспортирован",
        "status_skipped": "пропущен",
        "status_mapped": "маппирован",
    },
}


def set_language(lang: str) -> None:
    """Set the active language. Falls back to 'en' for unknown codes."""
    global _lang
    _lang = lang if lang in _STRINGS else "en"


def t(key: str, **kwargs: object) -> str:
    """Return the translated string for *key*, formatted with *kwargs*."""
    text = _STRINGS.get(_lang, _STRINGS["en"]).get(key) or _STRINGS["en"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def t_status(status: str) -> str:
    """Translate an internal status string ('pending', 'mapped', …) for display."""
    return _STRINGS.get(_lang, _STRINGS["en"]).get(f"status_{status}", status)
