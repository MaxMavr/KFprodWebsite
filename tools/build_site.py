import subprocess
import sys
from datetime import datetime

from build.all_pages import generate_all_pages
from build.htaccess import generate_htaccess
from build.readme import generate_readme
from utils.list_projects import get_page_folders
from utils.site import SITE_ROOT


VERSION = "1.4.0"
VERSION_NAME = "Бета «Шустрая»"


def main() -> int:
    try:
        page_folders = get_page_folders()
        if not page_folders:
            raise ValueError("Страницы не найдены.")
        built_at = datetime.now().astimezone()
        # Prepare all three results before changing any files.
        results = {
            SITE_ROOT / "service-pages/all-pages/index.html": generate_all_pages(
                page_folders, VERSION, VERSION_NAME, built_at
            ),
            SITE_ROOT / ".htaccess": generate_htaccess(page_folders, built_at),
            SITE_ROOT / "README.md": generate_readme(VERSION),
        }
        for path, content in results.items():
            data = content.encode("utf-8")
            name = path.relative_to(SITE_ROOT).as_posix()
            if path.is_file() and path.read_bytes() == data:
                print(f"Без изменений: {name}")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(f"Обновлён: {name}")
    except (OSError, ValueError) as error:
        print(f"Ошибка сборки: {error}")
        return 1

    filenames = [path.relative_to(SITE_ROOT).as_posix() for path in results]
    filenames.append("tools/build_site.py")
    try:
        subprocess.run(
            [
                "git", "-c", f"safe.directory={SITE_ROOT.as_posix()}",
                "-C", str(SITE_ROOT), "add", "--", *filenames,
            ],
            check=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.CalledProcessError) as error:
        details = str(error)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            details = error.stderr.strip()
        print(f"Не удалось добавить файлы в staged: {details}")
        return 1

    print(f"Добавлены в staged: {', '.join(filenames)}")
    print(f"\nchore v{VERSION}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
