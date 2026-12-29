# Рендер кранов

На сайте используется ролик секции «Услуги»: `public/video/services.mp4` (16:9, компьютер) и `services-tall.mp4` (1:1, телефон и планшет). Остальные наборы — архив (`refs/old-3d`), вместо них фотографии.

```
python3 scripts/render/jobs.py <путь к blender 4.5> <путь к render-assets> <папка для PNG> services services-tall
```

- `services_story.py` — раскадровка: положение крана и камеры по кадрам. Отрезки с текстом услуг — `serviceScenes` в `src/data.js`.
- `services_fx.py` — дверь кабины, линия осмотра, подсветка узлов, дорога. Надписи на кране — в `hero_detail.py`.
- Для ролика нужны только `hi/at-400.glb` и `hdri/goegap.hdr`. Уже готовые PNG пропускаются: после смены раскадровки папку нужно очистить.

Остальные наборы: hero stage service project project2 drive ltm-1060 rt-30 rt-40 at-160 at-400.

Первый экран (`hero`) — 480 кадров: из всех собирается `spin.mp4` для автовращения (сверху цвет, снизу маска прозрачности), каждый пятый сохраняется в WebP для вращения рукой. Дополнительные детали крана для него — в `hero_detail.py`.

Нужны numpy, Pillow, ffmpeg и видеокарта (на RTX 5060 Ti все кадры считаются около получаса).

В `render-assets` (не в git) должны лежать:

- `hi/*.glb` — модели в полной детализации, уже на месте. Собраны из исходников (`CREDITS.md`) скриптами `prepare-*.mjs` с `HI=1`; скриптам нужны `@gltf-transform/core`, `extensions`, `functions`, `meshoptimizer`, `sharp`.
- `hdri/` — с polyhaven.com (CC0), формат .hdr: `abandoned_tank_farm_03` 8k, `photo_studio_loft_hall` 4k, `construction_yard` 4k, `goegap` 4k (первый экран).
- `tex/` — оттуда же, 4k JPG: `gravelly_sand` и `brown_mud_dry`, файлы `<имя>_d.jpg` (diffuse), `_n.jpg` (nor_gl), `_r.jpg` (rough).

Позы, ракурсы и число кадров — в `jobs.py`, материалы и свет — в `scene.py` и `fleet_materials.py`.
