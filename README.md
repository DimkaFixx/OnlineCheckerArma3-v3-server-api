# Опрос S1 и S2 через Yandex Cloud Functions

Бот вызывает одну функцию дважды каждые пять минут. Функция проверяет
ключ, запрашивает A2S_PLAYER по UDP и возвращает свежий список игроков.
Расписание остаётся в боте. Триггер, база данных и Docker функции не нужны.

## Рабочая конфигурация

[Функция onlinebot3-players](https://console.yandex.cloud/folders/b1ggu4f677hpnkv1bil0/functions/functions/d4equqc8om0oenjakaiv/overview)
использует Python 3.14 и обработчик `app.handler`. Проверенная версия — `d4evqp9orldnb688pqoa`.
Ссылка для бота и проверенные порты Steam Query для переменных окружения функции

```dotenv
PLAYERS_API_URL=https://functions.yandexcloud.net/d4equqc8om0oenjakaiv
S1_PORT=2303
S2_PORT=2403
```

URL нужен только боту. На игровых портах 2302 и 2402 запросы A2S истекали по тайм-ауту.
Старую версию с этими портами не используйте. После обновления версии URL остаётся прежним.

## Сборка

Выполните из каталога OnlineBot3ServerAPI. В корень ZIP попадут обработчик
и [список зависимостей для Яндекса](https://yandex.cloud/ru/docs/functions/lang/python/dependencies).
Ключ и адреса в архив не входят.

```bash
python3 - <<'PY'
from zipfile import ZipFile, ZIP_DEFLATED
with ZipFile('/tmp/onlinebot3-players.zip', 'w', ZIP_DEFLATED) as archive:
    archive.write('app.py')
    archive.writestr('requirements.txt', 'python-a2s==1.4.2\n')
PY
```

## Развёртывание

1. В [консоли Яндекса](https://console.yandex.cloud/) выберите каталог
   с активным платёжным аккаунтом. Откройте Cloud Functions → Функции →
   Создать функцию. Имя — `onlinebot3-players`. Для обновления существующей
   функции создайте новую версию в её редакторе.
2. Выберите Python 3.14 и загрузку ZIP-архива. Загрузите
   `/tmp/onlinebot3-players.zip`. Точка входа — `app.handler`,
   память — 128 МБ, тайм-аут — 12 секунд. Оставьте сеть по умолчанию.
3. В переменные окружения версии скопируйте только пять значений из
   локального файла `../onlineBot3/.env`.

   | Переменные | Назначение |
   | --- | --- |
   | S1_IP, S1_PORT | Адрес и UDP-порт A2S первого сервера |
   | S2_IP, S2_PORT | Адрес и UDP-порт A2S второго сервера |
   | PLAYERS_API_KEY | Общий секрет бота и функции |

4. Сохраните версию и дождитесь завершения сборки. Для прямого HTTPS-вызова
   ботом включите «Публичная функция». Ключ проверяется внутри обработчика.
   Даже вызовы с неверным ключом запускают функцию и могут расходовать
   [бесплатный объём](https://yandex.cloud/ru/docs/functions/pricing).
   Настройте уведомление о расходах. Уведомление не ограничивает списания.
5. Скопируйте ссылку вызова из обзора функции в `PLAYERS_API_URL` файла
   `../onlineBot3/.env`. Формат — `https://functions.yandexcloud.net/<ID>`.
   Бот сам добавит параметр server. Никогда не передавайте ключ в URL.

## Проверка

Из каталога onlineBot3 с установленными зависимостями выполните

```bash
python3 - <<'PY'
from dotenv import dotenv_values
from players_api import PlayersAPI, PlayersAPIError
env = dotenv_values(".env")
api = PlayersAPI(env["PLAYERS_API_URL"], env["PLAYERS_API_KEY"])
for server in ("s1", "s2"):
    try:
        print(server, len(api.get_players(server)), "игроков")
    except PlayersAPIError as error:
        print(server, error)
PY
```

Успешный [GET-запрос](https://yandex.cloud/ru/docs/functions/concepts/function-invoke)
с `?server=s1` и заголовком `X-API-Key` возвращает, например,

```json
{"server":"s1","players":[{"name":"[327] 12 Fox","duration":123.5}]}
```

Длительность указана в секундах. Пустой список с кодом 200 допустим.
При 401 сверьте ключ, при 403 проверьте публичный доступ, при 500 проверьте
настройки версии. При 502 или 504 проверьте доступность игрового сервера,
UDP-порт A2S и фильтрацию трафика из облака. После проверки запустите
`docker compose up -d --build` из каталога бота.
