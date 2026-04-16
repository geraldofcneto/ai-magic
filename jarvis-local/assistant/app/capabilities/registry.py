from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional


@dataclass(frozen=True)
class CapabilitySpec:
    name: str
    description: str
    # Simple schema used for validation (types as strings).
    # Example: {"content": "str", "title": "str?"}
    schema: Dict[str, str]


CapabilityFn = Callable[[str, Dict[str, Any]], Any]


def _is_valid_type(value: Any, type_name: str) -> bool:
    if type_name == "str":
        return isinstance(value, str)
    if type_name == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "bool":
        return isinstance(value, bool)
    return False


def validate_args(schema: Dict[str, str], args: Dict[str, Any]) -> Optional[str]:
    for key, type_decl in schema.items():
        optional = type_decl.endswith("?")
        base_type = type_decl[:-1] if optional else type_decl

        if key not in args or args[key] is None:
            if optional:
                continue
            return f"missing required arg: {key}"

        if not _is_valid_type(args[key], base_type):
            return f"invalid type for {key}: expected {base_type}"
    return None


def get_capabilities() -> List[CapabilitySpec]:
    from .notes import notes_create, notes_list, NOTES_CREATE_SPEC, NOTES_LIST_SPEC
    from .system_info import system_info, SYSTEM_INFO_SPEC
    from .voice import VOICE_SPEAK_SPEC, VOICE_TRANSCRIBE_SPEC, voice_speak, voice_transcribe

    # Import side-effect free: only specs.
    _ = (notes_create, notes_list, system_info, voice_speak, voice_transcribe)
    return [NOTES_CREATE_SPEC, NOTES_LIST_SPEC, SYSTEM_INFO_SPEC, VOICE_TRANSCRIBE_SPEC, VOICE_SPEAK_SPEC]


def execute_capability(sqlite_path: str, name: str, args: Dict[str, Any]) -> Any:
    name = (name or "").strip()
    if name == "notes.create":
        from .notes import NOTES_CREATE_SPEC, notes_create

        err = validate_args(NOTES_CREATE_SPEC.schema, args)
        if err:
            raise ValueError(err)
        return notes_create(sqlite_path, args)

    if name == "notes.list":
        from .notes import NOTES_LIST_SPEC, notes_list

        err = validate_args(NOTES_LIST_SPEC.schema, args)
        if err:
            raise ValueError(err)
        return notes_list(sqlite_path, args)

    if name == "system.info":
        from .system_info import SYSTEM_INFO_SPEC, system_info

        err = validate_args(SYSTEM_INFO_SPEC.schema, args)
        if err:
            raise ValueError(err)
        return system_info(sqlite_path, args)

    if name == "voice.transcribe":
        from .voice import VOICE_TRANSCRIBE_SPEC, voice_transcribe

        err = validate_args(VOICE_TRANSCRIBE_SPEC.schema, args)
        if err:
            raise ValueError(err)
        return voice_transcribe(sqlite_path, args)

    if name == "voice.speak":
        from .voice import VOICE_SPEAK_SPEC, voice_speak

        err = validate_args(VOICE_SPEAK_SPEC.schema, args)
        if err:
            raise ValueError(err)
        return voice_speak(sqlite_path, args)

    raise ValueError(f"unknown capability: {name}")

