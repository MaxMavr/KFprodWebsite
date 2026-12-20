import sys

from stats.development import get_development_duration
from stats.extensions import get_extension_counts
from stats.folders import get_folder_stats, get_page_resource_stats
from stats.pages import get_page_counts
from utils.site import SITE_ROOT


def format_size(size: int) -> str:
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if value < 1024 or unit == "ТБ":
            return f"{value:.2f} {unit}"
        value /= 1024


def main() -> int:
    try:
        first_commit, days = get_development_duration()
        print(f"\nСрок разработки: {days} дн. (первый коммит {first_commit:%d.%m.%Y})")
    except RuntimeError as error:
        print(f"\nСрок разработки: недоступно — {error}")
    extension_counts = get_extension_counts()
    print("\nРасширения файлов")
    for extension, count in extension_counts.items():
        label = extension or "(без расширения)"
        print(f"  {label:<20} {count:>6}")
    print(f"Всего файлов: {sum(extension_counts.values())}")

    page_counts = get_page_counts()
    print("\nСтраницы по разделам")
    for section, count in page_counts.items():
        label = "Главная" if section == "/" else section
        print(f"  {label:<24} {count:>6}")
    print(f"Всего страниц: {sum(page_counts.values())}")

    folder_stats = get_folder_stats()
    print("\nФайлы и вес разделов")
    print(f"  {'Раздел':<24} {'Файлов':>8} {'Вес':>14} {'Недоступно':>10}")
    for section, stats in folder_stats.items():
        label = "Корень" if section == "/" else section
        print(f"  {label:<24} {stats['files']:>8} {format_size(stats['size']):>14} {stats['unavailable']:>10}")
    print(f"Общий вес: {format_size(sum(stats['size'] for stats in folder_stats.values()))}")

    print("\nЛокальные ресурсы страниц (размер на диске, без HTML)")
    print(f"  {'Изобр.':>6} {'CSS':>4} {'JS':>4} {'Вес':>14} {'Недоступно':>10}  Страница")
    for stats in get_page_resource_stats():
        path = stats["path"].relative_to(SITE_ROOT).as_posix()
        print(
            f"  {stats['images']:>6} {stats['css']:>4} {stats['js']:>4} "
            f"{format_size(stats['size']):>14} {stats['unavailable']:>10}  {path}"
        )
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"Ошибка статистики: {error}")
        raise SystemExit(1)
