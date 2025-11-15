#!/usr/bin/env python3
"""
Validate that scripts have correct shebangs for cross-platform compatibility.
"""
import sys
from pathlib import Path

SCRIPTS_TO_CHECK = [
    "scripts/build_exe.py",
    "scripts/build_protected.py",
    "scripts/build_simple.py",
    "scripts/test_application.py"
]

def validate_shebangs():
    """Ensure all scripts use cross-platform shebangs."""
    errors = []
    for script_path in SCRIPTS_TO_CHECK:
        path = Path(script_path)
        if not path.exists():
            continue
        
        content = path.read_text(encoding='utf-8', errors='ignore')
        if not content.startswith("#!/usr/bin/env python3"):
            errors.append(f"{script_path} has incorrect shebang")
    
    if errors:
        print("Shebang validation failed:")
        print("\n".join(errors))
        print("\nFix: Change shebang to '#!/usr/bin/env python3'")
        sys.exit(1)
    
    print("All scripts have cross-platform shebangs")
    sys.exit(0)

if __name__ == "__main__":
    validate_shebangs()

