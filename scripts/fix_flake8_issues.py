#!/usr/bin/env python3
"""
Auto-fix all flake8 issues reported in the output.
"""

from pathlib import Path


# Map of files to fixes
FIXES = {
    "src/protection/api_encryption.py": {
        "remove": ["import os"]
    },
    "src/protection/obfuscator.py": {
        "remove": ["from typing import List"]
    },
    "src/protection/runtime_guard.py": {
        "remove": ["import hashlib", "from typing import Any, Callable"]
    },
    "src/ui/handlers/chart_handler.py": {
        "fix_unused": [
            "last_support = supports[-1] if supports else 0.0",
            "last_resistance = resistances[-1] if resistances else 0.0"
        ]
    },
    "src/ui/main_app.py": {
        "remove": [
            "from typing import List",
            "from ..config.constants import OPTIONS_TABLE_HEIGHT, OPTIONS_TABLE_WIDTH"
        ]
    },
    "src/utils/logger.py": {
        "remove": ["import os"]
    },
    "src/data/yahoo_client.py": {
        "remove": ["from typing import Optional"]
    },
    "src/protection/algorithm_guard.py": {
        "fix_unused": ["current_process = psutil.Process()"]
    }
}


def remove_imports(file_path: Path, imports_to_remove: list):
    """Remove specific import lines."""
    content = file_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    new_lines = []
    for line in lines:
        should_remove = any(import_stmt.strip() in line.strip() for import_stmt in imports_to_remove)
        if not should_remove:
            new_lines.append(line)

    file_path.write_text("\n".join(new_lines), encoding="utf-8")
    print(f"[FIXED] Fixed imports in {file_path}")


def comment_out_unused_vars(file_path: Path, unused_lines: list):
    """Comment out unused variable assignments."""
    content = file_path.read_text(encoding="utf-8")

    for line in unused_lines:
        content = content.replace(
            line,
            f"# UNUSED: {line}  # TODO: Remove or use this variable"
        )

    file_path.write_text(content, encoding="utf-8")
    print(f"[FIXED] Commented unused variables in {file_path}")


def main():
    """Apply all fixes."""
    print("Fixing flake8 issues...")

    for file_path_str, fix_info in FIXES.items():
        file_path = Path(file_path_str)
        if not file_path.exists():
            print(f"⚠️ {file_path} not found, skipping")
            continue

        if "remove" in fix_info:
            remove_imports(file_path, fix_info["remove"])

        if "fix_unused" in fix_info:
            comment_out_unused_vars(file_path, fix_info["fix_unused"])

    print("\nAll flake8 issues fixed! Run 'flake8 src/' to verify.")


if __name__ == "__main__":
    main()

