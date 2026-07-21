# PRAMAAN Release Playbook (SOP)

This document is your definitive Standard Operating Procedure (SOP) for releasing PRAMAAN. Whether you are publishing version `1.0.1`, `1.2.5`, or `5.0.0`, you will follow this exact checklist every single time.

Because the project is still evolving and the release pipeline is custom, **we are using your local PC to build the software.** Prematurely switching to GitHub Actions CI before the product is 100% stable risks spending hours debugging CI failures instead of improving PRAMAAN. 

*Note: Eventually, this flow will become fully automated (Code -> Tag -> GitHub Action -> Build -> Release), but your manual process is the safer choice while PRAMAAN is still evolving.*

---

## 1. PRE-RELEASE CHECKLIST

Before starting the release process, you must ensure the project is in a clean, deployable state. Do not skip this!

- [ ] **Backup project**: Ensure you have a recent backup.
- [ ] **`git status`**: Working tree must be completely clean.
- [ ] **Tests passing**: All automated tests succeed.
- [ ] **No TODO commits**: Ensure you haven't left any half-finished code.
- [ ] **No debug `print()`**: Remove any temporary debugging statements.
- [ ] **No temporary code**: Ensure features are completely implemented or disabled.
- [ ] **Version decided**: Know exactly what version number you are deploying.

---

## 2. Prerequisites

Before starting a release, ensure your local environment is ready:
- **Git** is installed and logged in.
- **Python** is installed and your virtual environment is active.
- **NSIS** is installed (required to compile `Setup.exe`).
- You are on the `main` branch and fully updated:
  ```bash
  git checkout main
  git pull origin main
  ```

---

## 3. Prepare the Version

Tell the application it is now a new version.
1. Open `pyproject.toml`.
2. Find the line: `version = "X.Y.Z"`
3. Change it to your new version (e.g., `version = "1.0.1"`). **Must** be exactly 3 numbers.
4. Save the file.

---

## 4. Test (Build Verification)

Never build a broken app. One working build doesn't guarantee every feature still works.

1. Run automated tests to catch regressions:
   ```bash
   pytest
   ```
2. Run the app locally:
   ```bash
   python main.py
   ```
3. **Manual Verification Checklist**:
   - [ ] Installer installs successfully (after building)
   - [ ] Installer uninstalls cleanly
   - [ ] Export works
   - [ ] Verify works
   - [ ] Scan works
   - [ ] Settings save and persist correctly
   - [ ] PDF export works
   - [ ] DOCX export works

---

## 5. Build

Compile the actual `Installer.exe` and `Portable.zip`.
1. Run the master build script:
   ```bash
   python build/build.py --target all
   ```
2. Wait for it to finish. 
3. **Verify Output**: Open your `dist/` folder. You should see:
   - `Pramaan-<version>-Setup.exe`
   - `Pramaan-portable.zip`
   - `SHA256SUMS.txt` (once generated)

---

## 6. Git (Save and Upload Source)

Save the version bump into the repository history and upload the *source code* (not the installer) to GitHub.

1. Check what changed (Look before you leap!):
   ```bash
   git status
   ```
2. Add the config file:
   ```bash
   git add pyproject.toml
   ```
3. Create the local save (Commit):
   ```bash
   git commit -m "chore(release): bump version to <version>"
   ```
4. Upload the save to GitHub (Push):
   ```bash
   git push origin main
   ```

---

## 7. Tag (The Bookmark)

Mark this exact moment in history as the official release milestone.
1. Create the tag (Always use the `v` prefix):
   ```bash
   git tag v<version>
   ```
2. Push the tag to GitHub:
   ```bash
   git push origin v<version>
   ```

---

## 8. Release (Publishing to Users)

Now you create the webpage where users can download the app you built in Step 5.

1. Open your repository on GitHub.com (`DetroitInk/Pramaan`).
2. Click **Releases** on the right sidebar.
3. Click **Draft a new release**.
4. **Choose a tag**: Select the tag you just pushed.
5. **Release title**: Type `PRAMAAN <version>`
6. **Release Notes**: Use the standard template (see below).
7. **Attach binaries**: Drag and drop the files from your local `dist/` folder into the attachment box:
   - `Pramaan-<version>-Setup.exe`
   - `Pramaan-portable.zip`
   - `SHA256SUMS.txt`
8. Click **Publish release**.

---

## 9. Verification

Confirm the release is live and the updater API works.
1. Open an Incognito browser window.
2. Go to your GitHub repository and verify the Release is visible and files are downloadable.
3. Visit the API Endpoint in your browser:
   `https://api.github.com/repos/DetroitInk/Pramaan/releases/latest`
4. Verify the JSON response contains `"tag_name": "v<version>"`. (This proves the in-app updater will see it).

---

## RELEASE NOTES TEMPLATE

Do not write release notes from scratch. Always use this clean, consistent markdown format:

```markdown
# PRAMAAN 1.0.1

## Added
- [New feature description]

## Improved
- [Improvement description]

## Fixed
- [Bug fix description]

## Known Issues
- [Any remaining bugs the user should know about]

## Upgrade Notes
- [Any manual steps the user needs to take, e.g., resetting config]
```
