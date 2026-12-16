"""Optional multilingual semantic embeddings (default: paraphrase-multilingual-mpnet-base-v2, as in the reference project).

Used by the Legal Assistant for hybrid retrieval when `sentence-transformers` is installed (pip install sentence-transformers).
If it is missing or the model cannot be loaded (e.g. offline), everything falls back to the built-in lexical retrieval,
so the app never breaks. Vectors are cached on disk per text so documents are embedded only once.
"""
import hashlib
import logging
import os
import pickle

from ..config import DATA_DIR

log = logging.getLogger("signsure.embed")
MODEL_NAME = os.getenv("EMBED_MODEL", "paraphrase-multilingual-mpnet-base-v2")
ENABLED = os.getenv("EMBEDDINGS", "auto").lower()  # auto | on | off
_model, _tried = None, False
_cache, _cache_loaded = {}, False
_CACHE_FILE = DATA_DIR / "index" / "embeddings.pkl"


def model():
    global _model, _tried
    if _tried or ENABLED == "off":
        return _model
    _tried = True
    try:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(MODEL_NAME)
        log.info("semantic embeddings enabled: %s", MODEL_NAME)
    except Exception as ex:
        log.warning("semantic embeddings unavailable (%s); using lexical retrieval only", type(ex).__name__)
    return _model


def available() -> bool:
    return model() is not None


def _load():
    global _cache, _cache_loaded
    if not _cache_loaded:
        _cache_loaded = True
        try:
            _cache = pickle.loads(_CACHE_FILE.read_bytes())
        except Exception:
            _cache = {}


def encode(texts):
    """Returns an (n, d) L2-normalised numpy array, or None if embeddings are unavailable."""
    import numpy as np

    m = model()
    if m is None:
        return None
    _load()
    keys = [hashlib.sha1((MODEL_NAME + t).encode("utf-8")).hexdigest() for t in texts]
    todo = [i for i, k in enumerate(keys) if k not in _cache]
    if todo:
        vecs = m.encode([texts[i] for i in todo], normalize_embeddings=True, batch_size=32, show_progress_bar=False)
        for i, v in zip(todo, vecs):
            _cache[keys[i]] = v.astype("float32")
        try:
            _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            _CACHE_FILE.write_bytes(pickle.dumps(_cache))
        except Exception:
            pass
    return np.vstack([_cache[k] for k in keys])
