# LineageOS 24.0 — сборки и ядра

Мини-сайт со сборками LineageOS 24.0 (Sandboxed Google Play — gmscompat) и ядрами (KernelSU-Next + SUSFS + NoMount)
для **Google Pixel 8 (shiba)** и **Xiaomi Pad 5 (nabu)**.

Сайт: https://murikbmx.github.io/LineageOS/

## Полный ченжлог

`changelog.html` читает `changelog.json`. Обновить после новых коммитов:

```sh
python3 scripts/gen-changelog.py /mnt/android/los24 > changelog.json
```

## Как добавить сборку

1. Загрузи zip в [GitHub Releases](https://github.com/murikbmx/LineageOS/releases).
2. Посчитай хеш: `sha256sum lineage-24.0-*.zip`
3. Добавь запись **в начало** массива `builds` нужного устройства в `builds.json`
   (`rom.builds` — прошивка, `kernel.builds` — ядро):

```json
{
  "version": "lineage-24.0-20261203-UNOFFICIAL-nabu",
  "date": "2026-12-03",
  "size": "1.1 GB",
  "url": "https://github.com/murikbmx/LineageOS/releases/download/nabu-20261203/lineage-24.0-20261203-UNOFFICIAL-nabu.zip",
  "sha256": "…",
  "changelog": ["Декабрьский патч безопасности", "Обновлён SUSFS"]
}
```

4. Закоммить и запушь — GitHub Pages обновится сам.

## Локальный просмотр

```sh
python3 -m http.server 8000   # затем открой http://localhost:8000
```

## Включение GitHub Pages

Settings → Pages → Source: *Deploy from a branch* → `main` / `(root)`.

Авторы: murikbmx и Claude.
