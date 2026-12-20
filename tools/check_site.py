import sys

from check.cover import check_cover
from check.description import check_description, find_duplicate_descriptions
from check.files import check_files
from check.ids import check_ids
from check.images import LARGEST_IMAGES_COUNT, check_images, format_image_size
from check.links import check_links
from check.project_files import check_project_files
from check.ssi import check_ssi
from check.title import check_title, find_duplicate_titles
from utils.list_projects import get_page_folders
from utils.page import display_path


def main() -> int:
    page_folders = get_page_folders()
    if not page_folders:
        print("Страницы не найдены.")
        return 1

    print(f"Страниц: {len(page_folders)}")
    total_issues = 0
    duplicate_checks = {
        check_description: ("описание", find_duplicate_descriptions),
        check_title: ("заголовок", find_duplicate_titles),
    }
    for title, check in (
        ("Обложки", check_cover),
        ("Описания", check_description),
        ("Локальные ссылки и ресурсы", check_links),
        ("Пустые project.css и project.js", check_project_files),
        ("SSI-вставки", check_ssi),
        ("Заголовки страниц", check_title),
        ("Повторяющиеся id", check_ids),
    ):
        print(f"\n{title}")
        issue_count = 0
        reported = set()
        for folder in page_folders:
            issues = check(folder)
            if isinstance(issues, str):
                issues = [issues]
            page_path = display_path(folder / "index.html")
            for issue in issues or []:
                message = issue if check in (check_links, check_ssi) else f"{page_path}: {issue}"
                if message not in reported:
                    print(f"  {message}")
                    reported.add(message)
                    issue_count += 1
        if check in duplicate_checks:
            label, find_duplicates = duplicate_checks[check]
            duplicates = find_duplicates(page_folders)
            for text, folders in duplicates.items():
                print(f"  Повторяется {label}: {text!r}")
                for folder in folders:
                    print(f"    {display_path(folder / 'index.html')}")
            issue_count += len(duplicates)
        print(f"Замечаний: {issue_count}")
        total_issues += issue_count

    cyrillic_paths = check_files()
    print("\nКириллица в именах")
    for path in cyrillic_paths:
        name = display_path(path)
        suffix = "/" if path.is_dir() else ""
        print(f"  {name}{suffix}")
    print(f"Замечаний: {len(cyrillic_paths)}")
    total_issues += len(cyrillic_paths)

    print("\nИзображения")
    images = check_images()
    print(f"Файлов: {len(images)}, общий вес: {format_image_size(sum(image['size'] for image in images))}")
    problem_images = [image for image in images if image["issues"]]
    image_issues = sum(len(image["issues"]) for image in problem_images)
    print(f"Замечаний: {image_issues}, файлов с замечаниями: {len(problem_images)}")
    total_issues += image_issues
    shown_images = problem_images or images
    if shown_images:
        label = "Самые тяжёлые с замечаниями" if problem_images else "Самые тяжёлые"
        print(f"{label} — первые {min(LARGEST_IMAGES_COUNT, len(shown_images))} из {len(shown_images)}:")
        for image in shown_images[:LARGEST_IMAGES_COUNT]:
            path = display_path(image["path"])
            details = "; ".join(image["issues"])
            print(f"  {format_image_size(image['size']):>10} | {image['dimensions']} | {path}")
            if details:
                print(f"             {details}")

    print(f"\nВсего замечаний: {total_issues}")
    return 1 if total_issues else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"Ошибка проверки: {error}")
        raise SystemExit(1)
