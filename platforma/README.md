# CS2 ANALYTICS UZ

CS2 demo tahlil platformasi. Repo ildizidagi Lahza sayti alohida ishlaydi, bu papka unga tegmaydi.

> To'xtatilgan: server uchun mablag' yo'q, ish bepul Lahza saytida davom etadi.

## Tuzilishi

| Qism | Vazifasi |
|---|---|
| `backend/app/tahlil` | Demo o'qish, statistika, momentlar. Alohida jarayonda, vaqt va xotira chegarasi bilan ishlaydi |
| `backend/app/ishchi.py` | Fon ishchisi. Navbat Postgres ichida, shuning uchun Celery o'rnatilmagan: server o'chib yonsa ham ish yo'qolmaydi |
| `backend/app/kirish.py`, `matchlar.py` | Kirish va match API |
| `web` | Next.js, TypeScript, Tailwind |
| `docker-compose.yml`, `Caddyfile` | Postgres, Redis, API, ishchi, web, HTTPS |

## Serverga qo'yish

Ubuntu server (kamida 2 yadro, 8 GB xotira, chunki tahlilga 6 GB gacha ruxsat berilgan) va unga yo'naltirilgan domen kerak.

```
git clone -b claude/friendly-tesla-ruzpud https://github.com/ibotovdavron/CS2 && cd CS2/platforma
cp .env.example .env && nano .env
docker compose up -d --build
```

Baza zaxirasi: `docker compose exec -T db pg_dump -U cs2 cs2 | gzip > zaxira.sql.gz`. Avtomatik zaxira hali yo'q.

## Sinovlar

```
cd backend && pip install -r requirements.txt -r requirements-dev.txt
TEST_DATABASE_URL=postgresql+psycopg://.../cs2_test TEST_REDIS_URL=redis://... DEMO=oyin.dem PYTHONPATH=. pytest
cd web && KALIT=<seans> DEMO=oyin.dem node e2e.mjs <manzil> <papka>
```

## Bosqichlar

| # | Bosqich | Holati |
|---|---|---|
| 1 | Audit va arxitektura | Tayyor |
| 2 | Kirish va profil | Steam va email tayyor. FACEIT, Google, Premier reytingi yo'q |
| 3 | Match import | Yo'q |
| 4 | Demo yuklash va parser | Tayyor |
| 5 | Statistika | Tayyor, 4 tasi "Ma'lumot mavjud emas" |
| 6 | Match sahifasi | Tayyor |
| 7 | 2D replay | Yo'q (Lahza da bor, ko'chiriladi) |
| 8 | Momentlarni topish | Tayyor, demo eventlaridan (AI ishlatilmaydi) |
| 9-16 | Video, montaj, rekordlar, taqqoslash, Discover, Telegram, coin, admin, monitoring | Yo'q |

Tillar: o'zbekcha, ruscha, inglizcha. Hisoblash usuli izohlari hozircha faqat o'zbekcha. Qozoqcha va ukraincha yo'q.

## Cheklovlar

- **HLTV 2.1:** formulasi ochiq emas, shuning uchun ko'rsatilmaydi. `Rating` ochiq regressiya formulasi bilan hisoblanadi.
- **Reaction Time, Time to Damage, Accuracy When Spotted:** raqib qachon ko'ringanini bilish kerak. Hozircha hisoblanmaydi.
- **Demodan haqiqiy MP4:** demo ichida video yo'q. CS2 o'rnatilgan, videokartali alohida mashina va Steam akkaunt kerak.
- **Steam matchlari:** foydalanuvchi autentifikatsiya kodi va share code beradi, demoni topishga alohida bot akkaunt kerak.
- **FACEIT:** rasmiy API kaliti va OAuth ilovasi kerak.
