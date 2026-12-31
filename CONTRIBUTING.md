# Contributing to AIKA Protocol Atlas

Thank you for your interest in contributing. This repository is a static,
evidence-based protocol atlas. Please keep it clean, legal and reproducible.

## Rules

1. **Never commit game assets or proprietary binaries.** Do not add client
   executables, decompiled source, key tables, textures, meshes, dumps or other
   copyrighted game data to commits, tests, issues or pull requests.
2. **No local machine paths.** Use placeholders such as `path/to/AIKA.c` or
   `<client>/...` in documentation and commands.
3. **English everywhere.** Keep code, comments, CLI output, errors, tests,
   documentation and generated Markdown in English.
4. **No C source or executable payloads in the repository.** Packet pages are
   data-driven text and tables. They must not render C code blocks.
5. **Evidence over names.** Separate client evidence, reference-server
   hypotheses and derived values. Do not present a `T*Packet` name as proven.
6. **Keep generated files in sync.** Edit data and generators, then run the
   build. Do not hand-edit generated Markdown.
7. **Stay in scope.** Do not contribute protection bypasses, anti-cheat bypasses,
   cheats, bots, cracks or client modifications.

## Checks

The project requires Python 3.11 or newer and has no third-party dependencies.

```powershell
python tools\atlas.py build
python tools\atlas.py verify
python -m unittest discover -s tests -v
```

Tests must not require game files, a local client installation or network
access. They operate on committed JSON snapshots and generated text.

## Pull requests

- Explain what evidence changed or what generator/data bug was fixed.
- Keep unrelated refactors out of the change.
- If you add a packet layout, update `data/formats.json` (or the relevant
  reference extraction) and cite the evidence.
- Report the exact commands you ran and their result.
