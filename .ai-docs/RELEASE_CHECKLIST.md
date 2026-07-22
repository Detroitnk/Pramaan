# Release Checklist
**Version:** 1.1.0

Before cutting a new release tag, ensure the following steps are completed.

## 1. Code Quality & Formatting
- [ ] Run `black .` for formatting.
- [ ] Run `flake8` and ensure zero critical violations.
- [ ] Verify `mypy` type hinting passes on the `app/` directory.

## 2. Milestone 7 Performance Validation (Required post-M7)
- [ ] Run automated benchmark suite across all Datasets.
- [ ] Verify 100k file load Peak RAM is < 300MB.
- [ ] Verify UI FPS maintains > 30fps during full hash saturation.
- [ ] Verify thread pool handles cancellation without orphaned background processes.

## 3. Core Functionality Testing
- [ ] Complete a clean installation (or run from clean build).
- [ ] Verify `Scan` works on a folder with hidden files and symlinks.
- [ ] Verify `Export` successfully generates JSON and CSV manifests.
- [ ] Verify `Verify` correctly flags modified files based on exported manifests.
- [ ] Verify `Settings` persist across application restarts.
- [ ] Verify `Theme` swap works in real-time.

## 4. Build Process
- [ ] Update version strings in `pyproject.toml` and `app/__init__.py`.
- [ ] Execute `build.bat` (or equivalent PyInstaller build script).
- [ ] Test the generated executable (`dist/FolderHash.exe`) independently of the Python runtime.
- [ ] Generate standard installer (e.g., InnoSetup).

## 5. Documentation
- [ ] Update `CHANGELOG.md` with milestone features and bug fixes.
- [ ] Update `ROADMAP.md` to reflect completed items.
- [ ] Ensure `.ai-docs/` reflects the current, post-release architectural state.
