from pathlib import Path


def check_project_files(page_folder: Path) -> list[str]:
    issues = []
    for name in ("project.css", "project.js"):
        path = page_folder / name
        if not path.is_file():
            continue
        try:
            if not path.read_text(encoding="utf-8-sig").strip():
                issues.append(f"пустой {name}")
        except (OSError, UnicodeError) as error:
            issues.append(f"не удалось прочитать {name}: {error}")
    return issues
