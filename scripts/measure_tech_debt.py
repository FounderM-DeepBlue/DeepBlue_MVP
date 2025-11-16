#!/usr/bin/env python3
"""
Measure technical debt metrics for the codebase.

Generates a tech_debt.json report with:
- TODO/FIXME/HACK comment counts
- Cyclomatic complexity metrics
- Code quality scores
"""
import ast
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def find_todo_comments(src_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    """
    Find all TODO, FIXME, HACK, XXX comments in source files.

    Args:
        src_path: Path to source directory

    Returns:
        Dictionary mapping file paths to list of comment info dicts
    """
    todos = defaultdict(list)
    patterns = {
        "TODO": re.compile(r"#\s*TODO[:\s]*(.+)", re.IGNORECASE),
        "FIXME": re.compile(r"#\s*FIXME[:\s]*(.+)", re.IGNORECASE),
        "HACK": re.compile(r"#\s*HACK[:\s]*(.+)", re.IGNORECASE),
        "XXX": re.compile(r"#\s*XXX[:\s]*(.+)", re.IGNORECASE),
    }

    for py_file in src_path.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
            lines = content.split("\n")

            for line_num, line in enumerate(lines, 1):
                for comment_type, pattern in patterns.items():
                    match = pattern.search(line)
                    if match:
                        todos[str(py_file.relative_to(src_path.parent))].append(
                            {
                                "type": comment_type,
                                "line": line_num,
                                "content": match.group(1).strip(),
                                "full_line": line.strip(),
                            }
                        )
        except Exception as e:
            print(f"Warning: Could not process {py_file}: {e}")

    return dict(todos)


def calculate_complexity_simple(node: ast.AST) -> int:
    """
    Simple cyclomatic complexity calculation.

    Args:
        node: AST node

    Returns:
        Complexity score
    """
    complexity = 1  # Base complexity

    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += len(child.values) - 1

    return complexity


def analyze_complexity(src_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    """
    Analyze cyclomatic complexity of functions.

    Args:
        src_path: Path to source directory

    Returns:
        Dictionary mapping file paths to list of function complexity info
    """
    complexity_data = defaultdict(list)

    for py_file in src_path.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content, filename=str(py_file))

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_complexity = calculate_complexity_simple(node)
                    complexity_data[str(py_file.relative_to(src_path.parent))].append(
                        {
                            "function": node.name,
                            "line": node.lineno,
                            "complexity": func_complexity,
                        }
                    )
        except Exception as e:
            print(f"Warning: Could not analyze {py_file}: {e}")

    return dict(complexity_data)


def count_lines_of_code(src_path: Path) -> Dict[str, int]:
    """
    Count lines of code per file.

    Args:
        src_path: Path to source directory

    Returns:
        Dictionary mapping file paths to line counts
    """
    loc_data = {}

    for py_file in src_path.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
            lines = [
                line
                for line in content.split("\n")
                if line.strip() and not line.strip().startswith("#")
            ]
            loc_data[str(py_file.relative_to(src_path.parent))] = len(lines)
        except Exception as e:
            print(f"Warning: Could not count LOC for {py_file}: {e}")

    return loc_data


def generate_report() -> Dict[str, Any]:
    """
    Generate comprehensive tech debt report.

    Returns:
        Dictionary containing all tech debt metrics
    """
    src_path = Path("src")

    if not src_path.exists():
        print("Error: src/ directory not found")
        sys.exit(1)

    print("Analyzing technical debt...")
    print("  - Finding TODO/FIXME/HACK comments...")
    todos = find_todo_comments(src_path)

    print("  - Calculating cyclomatic complexity...")
    complexity = analyze_complexity(src_path)

    print("  - Counting lines of code...")
    loc_data = count_lines_of_code(src_path)

    # Calculate summary statistics
    total_todos = sum(len(comments) for comments in todos.values())
    todo_by_type = defaultdict(int)
    for comments in todos.values():
        for comment in comments:
            todo_by_type[comment["type"]] += 1

    high_complexity_functions = []
    for file_path, funcs in complexity.items():
        for func in funcs:
            if func["complexity"] > 15:
                high_complexity_functions.append(
                    {
                        "file": file_path,
                        "function": func["function"],
                        "line": func["line"],
                        "complexity": func["complexity"],
                    }
                )

    total_loc = sum(loc_data.values())

    report = {
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_todo_comments": total_todos,
            "todo_by_type": dict(todo_by_type),
            "total_files_analyzed": len(loc_data),
            "total_lines_of_code": total_loc,
            "high_complexity_functions_count": len(high_complexity_functions),
        },
        "todos": todos,
        "complexity": complexity,
        "lines_of_code": loc_data,
        "high_complexity_functions": high_complexity_functions,
    }

    return report


def main() -> int:
    """Main entry point."""
    print("Tech Debt Measurement Tool")
    print("=" * 50)

    report = generate_report()

    # Save report
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    report_file = reports_dir / "tech_debt.json"

    with open(report_file, "w", newline="\n") as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 50)
    print("Tech Debt Report Summary")
    print("=" * 50)
    print(f"Total TODO/FIXME/HACK comments: {report['summary']['total_todo_comments']}")
    print(f"  - TODO: {report['summary']['todo_by_type'].get('TODO', 0)}")
    print(f"  - FIXME: {report['summary']['todo_by_type'].get('FIXME', 0)}")
    print(f"  - HACK: {report['summary']['todo_by_type'].get('HACK', 0)}")
    print(f"  - XXX: {report['summary']['todo_by_type'].get('XXX', 0)}")
    print(f"\nTotal lines of code: {report['summary']['total_lines_of_code']}")
    print(f"Files analyzed: {report['summary']['total_files_analyzed']}")
    print(
        f"High complexity functions (>15 CC): {report['summary']['high_complexity_functions_count']}"
    )

    if report["summary"]["high_complexity_functions_count"] > 0:
        print("\n[WARNING] High complexity functions found:")
        for func in report["high_complexity_functions"][:5]:  # Show top 5
            print(
                f"  - {func['file']}:{func['line']} {func['function']}() (CC: {func['complexity']})"
            )

    print(f"\n[OK] Full report saved to: {report_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
