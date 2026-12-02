# LineageOS 24.0 — сборки и ядра

Мини-сайт со сборками LineageOS 24.0 (Sandboxed Google Play — gmscompat) и ядрами (KernelSU-Next + SUSFS + NoMount)
для **Google Pixel 8 (shiba)** и **Xiaomi Pad 5 (nabu)**.

Сайт: https://murikbmx.github.io/LineageOS/

## Выпуск новой сборки

Собери прошивки как обычно (`build_signed_ota_<device>.sh` в los24), затем:

```sh
scripts/release.py 20261215            # проверка: какие файлы найдены, ничего не меняет
scripts/release.py 20261215 --apply    # релиз + сайт + ченжлог + push
```

Скрипт берёт `out/dist_signed/<dev>/lineage-24.0-<дата>-<dev>-signed.zip` и `Image/<dev>/*.img`,
создаёт релиз `<дата>`, загружает zip и образы fastboot, добавляет сборку в начало списка на сайте
и пересобирает полный ченжлог. Список изменений сборки — коммиты с даты прошлой сборки.
Он на английском, при желании переведи строки `changelog` в `builds.json` и запушь.

Параметры:
- `--devices nabu` — только одно устройство;
- `--kernel shiba=/путь/zum-...zip` — опубликовать ещё и ядро AnyKernel3;
- `--version 25.0` — для новой версии LineageOS (имя zip). Заголовки «LineageOS 24.0» на сайте тогда поменяй в `index.html` и `builds.json`;
- `--changelog-only --apply` — только обновить полный ченжлог (после новых коммитов, без сборки).

Ссылки на модули root (KernelSU-Next, SUSFS, NoMount) — поле `kernel.modules` устройства в `builds.json`.

## Полный ченжлог

`changelog.html` читает `changelog.json`. Обновить после новых коммитов:

```sh
python3 scripts/gen-changelog.py /mnt/android/los24 > changelog.json
```

## Как добавить сборку вручную

Добавь запись в начало `rom.builds` (или `kernel.builds`) устройства в `builds.json` с полями `version`, `date`, `size`, `url`, `sha256`, `changelog`.

## Локальный просмотр

```sh
python3 -m http.server 8000   # затем открой http://localhost:8000
```

## Включение GitHub Pages

Settings → Pages → Source: *Deploy from a branch* → `main` / `(root)`.

Авторы: murikbmx и Claude.
