"""Create an offline MV project or install a local Codex skill. Python 3.10+."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0.0"
TEMPLATES = (
    "00-项目状态.md", "01-创意总纲.md", "02-单段脚本.md", "03-全片脚本.md",
    "04-制作规范.md", "05-声音与时间.md", "06-审片与交接.md",
)
GUIDE = "工作流/制作手册.md"
RULES = "工作流/作品规则.md"
MARKER = ".mv-workflow"
FOLDERS = ("段落", "素材", "工程", "审片", "成片")


def check_location(target: Path, install: bool) -> None:
    if target.is_relative_to(ROOT) or ROOT.is_relative_to(target):
        raise ValueError("目标必须与母版或技能安装目录分开。")
    if install:
        if target.exists():
            raise ValueError("已有同名技能，保留原安装。")
        return
    for parent in (target, *target.parents):
        if (parent / MARKER).exists():
            raise ValueError(f"已有作品，请直接接续或另选独立目录 {parent}")
        if (parent / "SKILL.md").is_file() and (parent / RULES).exists():
            raise ValueError("不能在流程母版或技能目录内制作作品。")
        git = parent / ".git"
        if not os.path.lexists(git):
            continue
        if parent != target or not git.is_dir() or git.resolve() != git:
            raise ValueError("请使用独立目录，避免嵌套 Git 仓库或工作树。")
        # Some editors create an empty local Git repository for a new folder.
        for args in (["remote"], ["ls-files"], ["for-each-ref", "--count=1"]):
            result = subprocess.run(
                ["git", "--no-optional-locks", "-C", str(target), *args],
                capture_output=True, check=True,
            )
            if result.stdout.strip():
                raise ValueError("检测到已有版本记录或远程配置，请使用新的独立作品目录。")


def snapshot(install: bool) -> dict[str, bytes]:
    files = {f"模板/{name}": (ROOT / "模板" / name).read_bytes() for name in TEMPLATES}
    files[GUIDE] = (ROOT / GUIDE).read_bytes()
    if install:
        for key in ("SKILL.md", "scripts/new_project.py", RULES):
            files[key] = (ROOT / key).read_bytes()
    else:
        files["AGENTS.md"] = (ROOT / RULES).read_bytes()
        files[".gitignore"] = b"# Local MV production only\n/*\n"
        for name in TEMPLATES:
            if not name.startswith("02-"):
                files[name] = files[f"模板/{name}"]
        files[MARKER] = f"mv-workflow {VERSION}\n".encode()
    return files


def create(location: Path, install: bool = False) -> Path:
    target = location.expanduser().resolve()
    check_location(target, install)
    files = snapshot(install)
    folders = () if install else FOLDERS
    # Refuse conflicts before writing. Do not merge template or production folders.
    for item in sorted({Path(key).parts[0] for key in files} | set(folders)):
        if os.path.lexists(target / item):
            raise ValueError(f"保留现有文件或目录，请换一个空目录 {target / item}")
    target.mkdir(parents=True, exist_ok=not install)
    for directory in folders:
        (target / directory).mkdir()
    for name, content in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(content)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="在本机建立独立 MV 项目或安装流程技能。")
    parser.add_argument("directory", nargs="?", type=Path, help="独立作品目录")
    parser.add_argument("--install-skill", action="store_true", help="安装到本机 Codex 技能目录")
    args = parser.parse_args()
    if args.install_skill == (args.directory is not None):
        parser.error("请提供作品目录，或单独使用 --install-skill。")
    directory = args.directory
    if args.install_skill:
        home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        directory = home / "skills" / "mv-workflow"
    try:
        result = create(directory, args.install_skill)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"初始化未完成 · {error}")
    print(f"MV workflow {VERSION} · {result}")


if __name__ == "__main__":
    main()
