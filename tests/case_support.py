"""Isolation for table-driven mutations sharing one disposable repository fixture.

Snapshots belong only to temporary roots, never the real campaign checkout.
Changes, deletions and new files are rolled back after every subcase, including
failed assertions. Scalar/container fixture attributes are also restored.
"""
from contextlib import contextmanager
import copy
import os
import stat
from pathlib import Path
import tempfile


def tree_state(root):
    """Walk once, recording symlinks without descending through them."""
    entries = {}
    pending = [root]
    while pending:
        directory = pending.pop()
        with os.scandir(directory) as children:
            for child in children:
                path = Path(child.path)
                metadata = child.stat(follow_symlinks=False)
                mode = metadata.st_mode
                if stat.S_ISDIR(mode):
                    pending.append(path)
                entries[path] = (mode, metadata.st_dev, metadata.st_ino, metadata.st_size,
                                 metadata.st_mtime_ns, metadata.st_ctime_ns)
    return entries


@contextmanager
def isolated_case(case):
    root = getattr(case, "root", None)
    before = None
    if isinstance(root, Path):
        checkout = Path(__file__).resolve().parents[1]
        temporary = Path(tempfile.gettempdir()).resolve()
        root = root.resolve()
        if root == checkout or root == temporary or not root.is_relative_to(temporary):
            raise ValueError("subcase isolation requires a disposable temporary root")
        before = tree_state(root)
        # Reuse original bytes between table rows only when the file identity and
        # both timestamps agree. Mutation cases always receive their own rollback.
        cached = getattr(case, "_fixture_contents", {})
        originals = {}
        for path, fingerprint in before.items():
            mode = fingerprint[0]
            if stat.S_ISREG(mode):
                entry = cached.get(path)
                if entry is None or entry[0] != fingerprint:
                    entry = fingerprint, path.read_bytes()
                originals[path] = entry
            elif stat.S_ISLNK(mode):
                originals[path] = fingerprint, path.readlink()
        case._fixture_contents = originals
    attributes={k:copy.deepcopy(v) for k,v in vars(case).items()
                if not k.startswith('_') and isinstance(v,(dict,list,set,str,int,float,bool,type(None)))}
    original_keys=set(vars(case))
    try:
        yield
    finally:
        if before is not None:
            after = tree_state(root)
            for path in sorted(after, key=lambda p: len(p.parts), reverse=True):
                mode = after[path][0]
                if path not in before or stat.S_IFMT(mode) != stat.S_IFMT(before[path][0]):
                    if stat.S_ISDIR(mode):
                        path.rmdir()
                    else:
                        path.unlink()
            for path, fingerprint in before.items():
                if after.get(path) == fingerprint:
                    continue
                mode = fingerprint[0]
                if stat.S_ISDIR(mode):
                    path.mkdir(exist_ok=True)
                elif stat.S_ISLNK(mode):
                    if path.is_symlink():
                        path.unlink()
                    path.symlink_to(originals[path][1])
                else:
                    path.write_bytes(originals[path][1])
        for k,v in attributes.items():setattr(case,k,v)
        for k in set(vars(case))-original_keys:
            if not k.startswith('_'):delattr(case,k)


_METADATA = {}


def validate_scope(root, *subsystems):
    """Unit boundary for JSON-only mutations, not a replacement for integration.

    Metadata is read fresh; identical frontmatter reuses its production-validated
    parse. Index/schema/metadata mutations must keep using validate(root).
    """
    import importlib
    import json
    from scripts.validate import frontmatter, require, repository_file, unique_json, ValidationError
    records={}
    for entry in json.loads((root/'index.json').read_text())['entries']:
        path=root/entry['path'];text=path.read_text();parts=text.split('---',2)
        header=parts[1] if len(parts)==3 and text.startswith('---\n') else text
        if header not in _METADATA:_METADATA[header]=frontmatter(path)
        records[entry['id']]=copy.deepcopy(_METADATA[header])
    functions={'magic_combat':'validate_magic_combat','travel':'validate_geography','settlements':'validate_settlements',
               'settlement_expansion':'validate_settlement_expansion','justice':'validate_justice',
               'guilds':'validate_guilds','guild_underworld':'validate_guild_underworld',
               'governments':'validate_governments','dungeon_designs':'validate_dungeon_designs',
               'economy':'validate_economy','autonomy':'validate_autonomy','quest_framework':'validate_quest_framework'}
    try:
        for subsystem in subsystems:
            fn=getattr(importlib.import_module('scripts.'+subsystem),functions[subsystem])
            fn(root,records,require,repository_file,unique_json)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
