import subprocess
from datetime import date, datetime

from utils.site import SITE_ROOT


def get_development_duration() -> tuple[date, int]:
    """Return the first commit date and elapsed calendar days."""
    try:
        result = subprocess.run(
            [
                "git", "--no-optional-locks",
                "-c", f"safe.directory={SITE_ROOT.as_posix()}",
                "-C", str(SITE_ROOT),
                "log", "--max-parents=0", "--format=%aI", "HEAD",
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise RuntimeError("не удалось получить дату первого коммита из Git") from error

    try:
        dates = [
            datetime.fromisoformat(line.strip()).astimezone().date()
            for line in result.stdout.splitlines()
            if line.strip()
        ]
    except (OSError, ValueError, OverflowError) as error:
        raise RuntimeError("Git вернул неверную дату коммита") from error
    if not dates:
        raise RuntimeError("в Git нет коммитов")
    first_commit = min(dates)
    days = (date.today() - first_commit).days
    if days < 0:
        raise RuntimeError("дата первого коммита находится в будущем")
    return first_commit, days

