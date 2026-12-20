Инструменты запускаются из любой рабочей директории; корень сайта определяется по расположению файлов.

```powershell
python -m pip install -r tools/requirements.txt
python tools/build_site.py
python tools/check_site.py
python tools/stats_site.py
```

`build_site.py` меняет только `service-pages/all-pages/index.html`, `.htaccess` и бейдж версии в корневом `README.md`.
После успешной сборки добавляет эти три файла и `tools/build_site.py` в staged и выводит сообщение `chore v<версия>`. Коммит не создаётся.

`check_site.py` и `stats_site.py` файлы сайта не изменяют.
