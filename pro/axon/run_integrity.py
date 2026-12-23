"""Lightweight file checks shared by the desktop and inference APIs."""
import hashlib
import json
import os
from pathlib import Path
import tempfile


def validate_label(label):
    if (not isinstance(label, str) or not label.strip() or label in ('.', '..')
            or any(c in label for c in '/\\:\x00')):
        raise ValueError('La etiqueta debe ser un nombre local sin ruta.')


def manifest_digest(doc):
    # JSON roundtrip normalizes the runner's tuples and Path values.
    data = {k: v for k, v in doc.items() if k != 'manifest_sha256'}
    payload = json.dumps(data, sort_keys=True, default=str, allow_nan=False)
    return hashlib.sha256(payload.encode('utf8')).hexdigest()


def verify_manifest(doc):
    if 'manifest_sha256' in doc and doc['manifest_sha256'] != manifest_digest(doc):
        raise ValueError('La huella del registro de ejecución no coincide.')


def save_manifest(path, doc):
    """Replace only after the new JSON is complete. A digest detects accidental edits."""
    path = Path(path)
    data = dict(doc, manifest_sha256=manifest_digest(doc))
    payload = json.dumps(data, indent=2, default=str, allow_nan=False)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w',
                                         encoding='utf8', prefix='.run-', suffix='.tmp') as f:
            tmp = Path(f.name)
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
