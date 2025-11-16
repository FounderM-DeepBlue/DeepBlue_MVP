# Release Process Documentation

This document describes the automated release process for StockAnalyzer.

## Overview

The release process is fully automated through GitHub Actions workflows. Releases are triggered by creating version tags following semantic versioning (vMAJOR.MINOR.PATCH).

## Release Workflow

### 1. Version Bumping

Before creating a release, bump the version using the automated script:

```bash
# Patch version (bug fixes)
python scripts/bump_version.py patch

# Minor version (new features, backward compatible)
python scripts/bump_version.py minor

# Major version (breaking changes)
python scripts/bump_version.py major
```

This script will:
- Update version in `pyproject.toml`
- Update version in `src/__init__.py`
- Update version in `src/config/settings.py`
- Generate changelog entries from commit messages
- Create a git commit with the version bump

### 2. Creating a Release Tag

After bumping the version, create and push a release tag:

```bash
# Get the new version from pyproject.toml or src/__init__.py
VERSION=$(python -c "from src import __version__; print(__version__)")

# Create and push the tag
git tag v$VERSION
git push origin v$VERSION
```

### 3. Automated Release Pipeline

When a version tag is pushed, the `.github/workflows/release.yml` workflow automatically:

1. **Pre-release Checks:**
   - Validates version consistency across all files
   - Runs full test suite with 80%+ coverage requirement
   - Performs security scan with pip-audit
   - Validates architecture compliance

2. **Build Process:**
   - Builds Windows executable using PyInstaller
   - Generates SHA256 checksum
   - Optionally signs executable (if certificates are configured)
   - Runs smoke tests on the executable

3. **Release Creation:**
   - Extracts release notes from CHANGELOG.md
   - Creates GitHub release with artifacts:
     - Executable file
     - Checksum file
     - Coverage report
     - Release notes

4. **Rollback Tag:**
   - Creates a rollback tag pointing to the previous version
   - Enables quick rollback if issues are discovered

## Manual Release (Emergency)

For emergency releases when CI is unavailable:

```bash
# Build manually
python scripts/build_protected.py --production --version 1.1.1

# Verify build
dist/StockAnalyzer.exe --version

# Create release manually on GitHub
gh release create v1.1.1 \
  dist/StockAnalyzer.exe \
  dist/checksum.txt \
  --notes "Emergency release"
```

## Rollback Process

If a release has critical issues, rollback using:

```bash
# List available rollback points
python scripts/rollback.py list

# Rollback to a specific version
python scripts/rollback.py rollback --version 1.0.0
```

This creates:
- A rollback branch from the target version
- An emergency release tag
- Instructions for completing the rollback

## Version Management

Versions are stored in three locations (must stay in sync):
1. `pyproject.toml` - `version = "X.Y.Z"`
2. `src/__init__.py` - `__version__ = "X.Y.Z"`
3. `src/config/settings.py` - `APP_VERSION = "X.Y.Z"`

The `bump-my-version` tool automatically updates all three locations.

## Changelog Generation

The changelog is automatically generated from commit messages:
- `feat:` commits → Features section
- `fix:` commits → Bug Fixes section
- `deps:` commits → Dependencies section

## Release Checklist

Before creating a release:

- [ ] All tests pass locally
- [ ] Architecture validation passes
- [ ] Security scan shows no HIGH/CRITICAL vulnerabilities
- [ ] Version bumped using `bump_version.py`
- [ ] CHANGELOG.md reviewed and updated
- [ ] Release notes prepared
- [ ] Tag created and pushed

## Post-Release

After a release:

- [ ] Monitor application logs for errors
- [ ] Verify executable runs correctly on clean systems
- [ ] Update documentation if needed
- [ ] Announce release to users

## Troubleshooting

### Build Fails

1. Check CI logs for specific errors
2. Verify all dependencies are installed
3. Ensure PyInstaller is up to date
4. Check Windows build environment

### Version Mismatch

If version validation fails:
1. Ensure all three version locations match
2. Re-run `bump_version.py` if needed
3. Check for uncommitted changes

### Security Scan Fails

1. Review vulnerability report
2. Update affected dependencies
3. Re-run security scan
4. Document any accepted risks

## Best Practices

1. **Always test locally** before creating a release tag
2. **Use semantic versioning** consistently
3. **Write clear commit messages** for automatic changelog generation
4. **Review security reports** before releasing
5. **Keep rollback capability** in mind for critical releases
6. **Document breaking changes** in release notes
