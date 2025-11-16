#!/usr/bin/env python3
"""
Enforce architectural rules, modularity constraints, and prevent circular dependencies.
"""
import ast
import sys
from pathlib import Path
from typing import List, Tuple

import networkx as nx

# Define allowed dependencies between modules
ALLOWED_DEPENDENCIES = {
    "ui": ["utils", "config", "services"],
    "data": ["utils", "config"],
    "protection": ["utils", "config"],
    "services": ["utils", "config", "data"],
    "utils": ["config"],
    "config": [],
}


# Define layer boundaries (lower layers cannot depend on higher layers)
LAYER_ORDER = {
    "config": 0,  # Base configuration
    "utils": 1,  # Shared utilities
    "protection": 2,  # Security layer
    "data": 3,  # Data layer
    "services": 4,  # Business logic
    "ui": 5,  # Presentation layer
}


def get_imports(file_path: Path) -> List[Tuple[str, str]]:
    """Extract imports from a Python file."""
    imports = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(file_path))

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(("import", alias.name))
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append(
                        ("from", f"{module}.{alias.name}" if module else alias.name)
                    )
    except Exception as e:
        print(f"Warning: Could not parse {file_path}: {e}")

    return imports


def build_dependency_graph() -> nx.DiGraph:
    """Build a graph of all imports in the codebase."""
    G = nx.DiGraph()
    src_path = Path("src")

    # Add all modules as nodes
    for module in ALLOWED_DEPENDENCIES.keys():
        G.add_node(module)

    # Add all Python files as nodes
    python_files = list(src_path.rglob("*.py"))
    for py_file in python_files:
        if py_file.name.startswith("test_") or py_file.name.startswith("__"):
            continue
        relative_path = py_file.relative_to(src_path)
        module_path = ".".join(relative_path.with_suffix("").parts)
        G.add_node(module_path)

    # Add edges for imports
    for py_file in python_files:
        if py_file.name.startswith("test_") or py_file.name.startswith("__"):
            continue

        relative_path = py_file.relative_to(src_path)
        source_module = ".".join(relative_path.with_suffix("").parts)

        imports = get_imports(py_file)
        for _, imported_module in imports:
            # Normalize imported module to src path
            if imported_module.startswith("src."):
                imported_module = imported_module[4:]

            # Check if it's an internal module
            module_parts = imported_module.split(".")
            if module_parts[0] in ALLOWED_DEPENDENCIES:
                target_module = ".".join(module_parts)
                G.add_edge(source_module, target_module)

    return G


def detect_circular_dependencies(G: nx.DiGraph) -> List[List[str]]:
    """Detect circular dependencies in the graph."""
    try:
        cycles = list(nx.simple_cycles(G))
        return cycles
    except Exception as e:
        print(f"Error detecting cycles: {e}")
        return []


def validate_layer_boundaries(G: nx.DiGraph) -> List[str]:
    """Check that lower layers don't depend on higher layers."""
    violations = []

    for edge in G.edges():
        source = edge[0].split(".")[0]
        target = edge[1].split(".")[0]

        if source in LAYER_ORDER and target in LAYER_ORDER:
            if LAYER_ORDER[source] < LAYER_ORDER[target]:
                violations.append(
                    f"[ERROR] Layer violation: {source} (layer {LAYER_ORDER[source]}) "
                    f"depends on {target} (layer {LAYER_ORDER[target]})"
                )

    return violations


def validate_module_dependencies() -> bool:
    """Check that no module violates dependency rules."""
    print("Validating architectural dependencies...")
    print("Building dependency graph...")

    G = build_dependency_graph()
    violations = []

    # Check explicit dependency rules
    for module in ALLOWED_DEPENDENCIES.keys():
        module_path = Path("src") / module
        if not module_path.exists():
            continue

        for py_file in module_path.rglob("*.py"):
            if py_file.name.startswith("test_") or py_file.name.startswith("__"):
                continue

            imports = get_imports(py_file)

            for file_name, imported_module in imports:
                # Skip standard library and third-party packages
                if not imported_module.startswith(
                    "src."
                ) and not imported_module.startswith(".."):
                    continue

                # Normalize import
                if imported_module.startswith("src."):
                    imported_module = imported_module[4:]
                elif imported_module.startswith(".."):
                    # Relative import like ..utils or ..config
                    parts = imported_module.split(".")
                    if len(parts) >= 2:
                        imported_module = parts[-1]

                imported_root = imported_module.split(".")[0]

                # Check if import is allowed
                if (
                    imported_root in ALLOWED_DEPENDENCIES
                    and imported_root not in ALLOWED_DEPENDENCIES[module]
                ):
                    violations.append(
                        f"[ERROR] {module}/{py_file.name} imports '{imported_module}' "
                        f"(allowed: {ALLOWED_DEPENDENCIES[module]})"
                    )

    # Detect circular dependencies
    cycles = detect_circular_dependencies(G)
    if cycles:
        for cycle in cycles[:5]:  # Show first 5 cycles
            violations.append(f"[ERROR] Circular dependency: {' -> '.join(cycle)}")

    # Check layer boundaries
    layer_violations = validate_layer_boundaries(G)
    violations.extend(layer_violations)

    # Check for forbidden patterns
    violations.extend(check_forbidden_patterns(G))

    if violations:
        print("\n".join(violations))
        print(
            f"\nGraph stats: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges"
        )
        return False

    print("[OK] All architectural dependencies are valid.")
    print(f"Graph stats: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return True


def check_forbidden_patterns(G: nx.DiGraph) -> List[str]:
    """Check for specific forbidden architectural patterns."""
    violations = []

    # UI should not directly import data modules (except yahoo_client which is an abstraction)
    ui_data_imports = []
    for edge in G.edges():
        if edge[0].startswith("ui") and edge[1].startswith("data"):
            # Allow UI -> data.yahoo_client as it's an abstraction layer
            if "yahoo_client" not in edge[1]:
                ui_data_imports.append(f"{edge[0]} -> {edge[1]}")

    if ui_data_imports:
        violations.append(
            "[ERROR] UI directly depends on data layer (violates separation of concerns)"
        )
        violations.append(
            "   Note: UI -> data.yahoo_client is allowed (abstraction layer)"
        )
        for imp in ui_data_imports[:3]:  # Show first 3
            violations.append(f"   {imp}")

    return violations


def visualize_architecture(G: nx.DiGraph, output_file: str = "architecture.png"):
    """Generate visual representation of architecture."""
    try:
        import matplotlib.pyplot as plt

        plt.figure(figsize=(12, 8))
        pos = nx.spring_layout(G, k=3, iterations=50)

        # Color nodes by layer
        color_map = []
        for node in G:
            layer = node.split(".")[0]
            color_map.append(LAYER_ORDER.get(layer, 0))

        nx.draw(
            G,
            pos,
            node_color=color_map,
            with_labels=True,
            node_size=2000,
            cmap=plt.cm.viridis,
            arrowsize=20,
            font_size=8,
            font_weight="bold",
        )

        plt.title("Dependency Graph")
        plt.savefig(output_file, dpi=300, bbox_inches="tight")
        print(f"Architecture visualization saved to {output_file}")

    except ImportError:
        print("[WARNING] matplotlib not available, skipping visualization")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Validate architecture")
    parser.add_argument(
        "--visualize", action="store_true", help="Generate architecture diagram"
    )
    args = parser.parse_args()

    G = build_dependency_graph()

    if args.visualize:
        visualize_architecture(G)

    if not validate_module_dependencies():
        sys.exit(1)
