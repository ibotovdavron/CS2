"""Demo faylni qabul qilish: hajm chegarasi, turini mazmunidan aniqlash, arxivdan oqim bilan chiqarish."""
import bz2
import hashlib
import os
import pathlib
import zlib

import zstandard

from .config import settings
from .db import uid
from .tahlil.oqish import DemoXato

BLOK = 1 << 20


def papka() -> pathlib.Path:
    p = pathlib.Path(settings.data_dir) / "demos"
    p.mkdir(parents=True, exist_ok=True)
    return p


def ochir(path: str | None):
    if path:
        pathlib.Path(path).unlink(missing_ok=True)


class Ochgich:
    """Arxivni oqim bilan ochadi. Har safar cheklangan bo'lak beradi, ketma-ket ulangan oqimlarni ham o'qiydi."""

    TURLAR = ((b"BZh", bz2.BZ2Decompressor), (b"\x1f\x8b", lambda: zlib.decompressobj(31)), (b"\x28\xb5\x2f\xfd", lambda: zstandard.ZstdDecompressor().decompressobj()))
    XATO = (OSError, EOFError, zlib.error, zstandard.ZstdError)

    def __init__(self, yangi):
        self.yangi, self.d = yangi, yangi()

    @classmethod
    def tanla(cls, bosh: bytes):
        return next((cls(f) for sig, f in cls.TURLAR if bosh.startswith(sig)), None)

    def _bir(self, b: bytes):
        d = self.d
        if isinstance(d, bz2.BZ2Decompressor):
            yield d.decompress(b, BLOK)
            while not d.eof and not d.needs_input:
                yield d.decompress(b"", BLOK)
        elif isinstance(d, type(zlib.decompressobj())):
            while b and not d.eof:
                yield d.decompress(b, BLOK)
                b = d.unconsumed_tail
        else:
            yield d.decompress(b)

    def och(self, b: bytes):
        for i in range(0, len(b), 4096):
            q = b[i:i + 4096]
            while q:
                if self.d.eof:
                    self.d = self.yangi()
                yield from (x for x in self._bir(q) if x)
                q = self.d.unused_data if self.d.eof else b""

    @property
    def tugadi(self):
        return self.d.eof


def saqla(oqim) -> tuple[str, str, int]:
    """(yo'l, sha256, hajm). Xato bo'lsa yarim fayl qolmaydi."""
    path = papka() / f"{uid()}.dem"
    h, kirdi, chiqdi, d, birinchi = hashlib.sha256(), 0, 0, None, True
    try:
        with open(path, "wb") as f:
            while b := oqim.read(BLOK):
                kirdi += len(b)
                if kirdi > settings.max_upload_mb << 20:
                    raise DemoXato("too_big")
                if d is None and birinchi:
                    d = Ochgich.tanla(b)
                try:
                    for x in d.och(b) if d else (b,):
                        if birinchi and x:
                            if x[:8] == b"HL2DEMO\x00":
                                raise DemoXato("csgo")
                            if x[:8] != b"PBDEMS2\x00":
                                raise DemoXato("not_demo")
                            birinchi = False
                        chiqdi += len(x)
                        if chiqdi > settings.max_demo_mb << 20:
                            raise DemoXato("too_big")
                        h.update(x)
                        f.write(x)
                except Ochgich.XATO as e:
                    if not d:
                        raise  # diskka yozish xatosi
                    raise DemoXato("broken") from e
        if birinchi:
            raise DemoXato("not_demo")
        if d and not d.tugadi:
            raise DemoXato("broken")
        os.chmod(path, 0o600)
        return str(path), h.hexdigest(), chiqdi
    except BaseException:
        path.unlink(missing_ok=True)
        raise
