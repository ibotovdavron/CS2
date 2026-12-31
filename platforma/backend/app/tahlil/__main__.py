"""Alohida jarayon: python -m app.tahlil <demo.dem> <natija.json>. Buzuq fayl asosiy xizmatni yiqitmaydi."""
import json
import sys

from .hisob import hisobla
from .oqish import DemoXato, oqi

try:
    natija = {"ok": hisobla(oqi(sys.argv[1]))}
except DemoXato as e:
    natija = {"xato": e.kod, "tafsil": e.tafsil}
with open(sys.argv[2], "w") as f:
    json.dump(natija, f, ensure_ascii=False)
