# España por la mañana

Сайт [espana.kristinaperes.es](https://espana.kristinaperes.es/): одна статичная страница `index.html` на GitHub Pages.

## Блок «Música» в разделе El mundo en español

Над каталогом из 300 источников показываются 1–3 релиза с Bandcamp, выбранных вручную. Записи лежат в [`data/music-embeds.json`](data/music-embeds.json), код блока в [`js/music-embeds.js`](js/music-embeds.js). Для нового релиза код менять не нужно: достаточно добавить или заменить запись в JSON.

### Как добавить релиз

1. Откройте страницу альбома или трека на Bandcamp и нажмите **Share / Embed** под обложкой.
2. Выберите **Embed this album** (или встраивание трека, если оно есть). В коде плеера скопируйте только значение `src="…"`. Это и есть `embedUrl`.
3. Скопируйте адрес самой страницы релиза из адресной строки. Это `sourceUrl`.
4. Добавьте запись в `data/music-embeds.json`: исполнитель, название и короткая подводка по-испански.

Пример заполненной записи:

```json
[
  {
    "id": "califato-companera-del-alma",
    "artist": "Califato ¾",
    "title": "COMPAÑERA DEL ALMA",
    "captionEs": "Electrónica de raíz andaluza desde Sevilla. Pulsa y escucha el disco entero aquí mismo.",
    "embedUrl": "https://bandcamp.com/EmbeddedPlayer/album=3325617581/size=large/bgcol=ffffff/linkcol=0687f5/tracklist=false/artwork=small/transparent=true/",
    "sourceUrl": "https://califato34.bandcamp.com/album/compa-era-del-alma"
  }
]
```

| Поле | Что писать |
|---|---|
| `id` | Короткий латинский идентификатор: строчные буквы, цифры и дефис. Должен быть уникальным. |
| `artist` | Имя исполнителя. |
| `title` | Название альбома или трека. |
| `captionEs` | Своя подводка по-испански, 1–2 предложения. |
| `embedUrl` | `src` из официального кода плеера Bandcamp. |
| `sourceUrl` | Ссылка на страницу этого релиза на Bandcamp. |

### Правила, которые проверяет код

* `embedUrl`: только `https://`, хост ровно `bandcamp.com`, путь начинается с `/EmbeddedPlayer/`, внутри есть числовой `album=` или `track=`. Плеер собирается заново только из известных параметров (`album`, `track`, `size`, `bgcol`, `linkcol`, `transparent`); всё остальное, например `autoplay`, отбрасывается. Произвольный HTML не вставляется.
* `sourceUrl`: только `https://` на `bandcamp.com` или его поддомене (`имя.bandcamp.com`).
* Если `embedUrl` невалидный, карточка показывается без кнопки, с текстом «El reproductor no está disponible aquí» и ссылкой «Abrir en Bandcamp».
* Если невалидный `sourceUrl`, `id`, `artist` или `title`, запись не показывается. Если файл не загрузился или в нём нет ни одной годной записи, блок просто скрыт, а каталог работает как обычно.
* Показываются максимум 3 первые годные записи.

### Как работает карточка

* Исполнитель, название, подводка, кнопка «Escuchar aquí» и всегда видимая ссылка «Abrir en Bandcamp».
* До нажатия страница не обращается к Bandcamp. Плеер (iframe) создаётся по нажатию, без автопроигрывания: звук включает сам пользователь. Повторное нажатие («Ocultar reproductor») убирает плеер и останавливает звук.
* Плеер растягивается на ширину карточки и не вылезает за неё на телефоне. У iframe есть понятный `title`, кнопка работает с клавиатуры (Tab, Enter, пробел).
* Если автор отключил встраивание или Bandcamp недоступен, ошибку покажет сам плеер, а ссылка на источник остаётся рядом. Код не пытается следить за воспроизведением внутри чужого iframe.
* Аудио, обложки и фото не копируются и не загружаются отдельно.

### Проверка

```sh
node --test tests/music-embeds.test.js
```

Для локального просмотра запустите `python3 -m http.server` в корне репозитория и откройте `http://localhost:8000/` (при открытии файла напрямую через `file://` браузер не загрузит JSON, и блок будет скрыт).
