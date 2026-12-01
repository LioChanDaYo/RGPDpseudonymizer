"""Story 18.1: the child driver of ``tests/unit/test_cli_output_to_file_windows.py``.

Written by the BMAD dev agent (Claude). It runs the real ``gdpr-pseudo``
entry, ``gdpr_pseudonymizer.cli.main.cli_main``, in a process of its own, as
the installed launcher does, so that the test can send its standard output
and error to files or pipes as a user's ``>`` or script does. pytest does not
collect it (no ``test_`` prefix), and it imports nothing of pytest.

Only detection and the review's keys are replaced, from environment
variables the test sets:

- ``CHILD_NAMES``: a JSON list of ``[name, type]``. The detector finds every
  occurrence of each name. It is set at module level, so that the spawned
  workers of ``batch --workers 2`` (which re-import this file as
  ``__mp_main__``) get it too. No spaCy model.
- ``readchar.readkey`` answers a space (confirm), up to a cap that raises
  ``KeyboardInterrupt``: the real review needs a console.
- ``CHILD_UTF8_STREAM=1``: stdout and stderr are switched to UTF-8 before the
  entry runs, standing in for a console window (a UTF-8 stream).
- ``CHILD_META``: a file; one JSON line is appended before the entry runs
  (``phase`` start) and one after it (``phase`` end), with the encodings of
  both streams and whether each is still the process's original object.

The command line is this process's ``sys.argv[1:]``.
"""

from __future__ import annotations

import json
import os
import sys

import readchar

from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity

KEY_CAP = 400


class StandInDetector:
    """Finds every occurrence of each (name, type), and drops an occurrence
    that lies inside a longer one it found (Story 10.18's ``FakeDetector``)."""

    def __init__(self, names: list[tuple[str, str]]) -> None:
        self.names = names

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for name, entity_type in self.names:
            start = text.find(name)
            while start != -1:
                found.append(
                    DetectedEntity(
                        text=name,
                        entity_type=entity_type,
                        start_pos=start,
                        end_pos=start + len(name),
                        confidence=0.9,
                        source="spacy",
                    )
                )
                start = text.find(name, start + 1)
        return [
            entity
            for entity in found
            if not any(
                other.start_pos <= entity.start_pos
                and entity.end_pos <= other.end_pos
                and other.end_pos - other.start_pos > entity.end_pos - entity.start_pos
                for other in found
            )
        ]


_names = os.environ.get("CHILD_NAMES")
if _names:
    _DETECTOR = StandInDetector([(n, t) for n, t in json.loads(_names)])
    DocumentProcessor._get_detector = (  # type: ignore[assignment,method-assign]
        lambda self: _DETECTOR  # type: ignore[assignment,return-value]
    )

_keys_read = [0]


def _space() -> str:
    _keys_read[0] += 1
    if _keys_read[0] > KEY_CAP:
        raise KeyboardInterrupt("the review asked for more keys than the cap")
    return " "


readchar.readkey = _space


def _meta(phase: str) -> None:
    path = os.environ.get("CHILD_META")
    if not path:
        return
    import gdpr_pseudonymizer

    line = {
        "phase": phase,
        "argv": sys.argv[1:3],
        "stdout_enc": getattr(sys.stdout, "encoding", None),
        "stderr_enc": getattr(sys.stderr, "encoding", None),
        "stdout_is_original": sys.stdout is sys.__stdout__,
        "stderr_is_original": sys.stderr is sys.__stderr__,
        "pkg": gdpr_pseudonymizer.__file__,
    }
    with open(path, "a", encoding="utf-8") as meta:
        meta.write(json.dumps(line) + "\n")


if __name__ == "__main__":
    if os.environ.get("CHILD_UTF8_STREAM") == "1":
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)  # type: ignore[union-attr]
    _meta("start")
    try:
        from gdpr_pseudonymizer.cli.main import cli_main

        cli_main()
    finally:
        _meta("end")
