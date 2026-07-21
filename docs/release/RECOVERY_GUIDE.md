# Release Recovery Guide

Releasing software is complex, and mistakes will inevitably happen. This document serves as your emergency handbook for recovering from common release engineering disasters.

---

## 1. I accidentally published a broken release (Critical Bug)

**Scenario**: You published `v1.0.1`, users started downloading it, and you just realized it crashes on startup.

**Recovery Steps**:
1. Go to your GitHub repository immediately.
2. Click **Releases** on the right sidebar.
3. Click the **Edit** (pencil icon) next to the broken release.
4. Check the box labeled **Set as a pre-release**.
   - *Why?* This immediately removes it from the `/releases/latest` API endpoint. Your in-app updater will instantly stop serving this broken version to users.
5. In the Release Notes, add a huge warning at the top: `⚠️ DO NOT DOWNLOAD - CRITICAL BUG FOUND`.
6. Click **Update Release**.
7. Fix the bug in your code.
8. Start the release process over entirely with a **new version number** (e.g., `1.0.2`). Never reuse the broken version number.

---

## 2. I tagged the wrong commit / I need to delete a tag

**Scenario**: You created tag `v1.0.1`, pushed it, and immediately realized you forgot to commit a file.

**Recovery Steps**:
If nobody has downloaded the release yet, you can delete the tag locally and remotely.

1. Delete the tag on GitHub (Remote):
   ```bash
   git push --delete origin v1.0.1
   ```
2. Delete the tag on your computer (Local):
   ```bash
   git tag -d v1.0.1
   ```
3. Add your missing file, make your new commit, and recreate the tag normally.

---

## 3. I committed a generated file by mistake (e.g., dist folder or _version.py)

**Scenario**: You typed `git add .` and accidentally committed the massive `dist/` folder or auto-generated cache files.

**Recovery Steps (If you HAVEN'T pushed to GitHub yet)**:
1. Undo your last commit but keep your file changes:
   ```bash
   git reset --soft HEAD~1
   ```
2. Unstage the accidental files:
   ```bash
   git restore --staged dist/
   ```
3. Commit again properly.

**Recovery Steps (If you ALREADY pushed to GitHub)**:
1. Stop Git from tracking the file/folder:
   ```bash
   git rm -r --cached dist/
   ```
2. Make sure it is listed in `.gitignore`.
3. Commit the removal and push:
   ```bash
   git commit -m "fix: remove accidentally committed build folder"
   git push origin main
   ```

---

## 4. My release failed—what do I do? (Build/Installer failure)

**Scenario**: You ran `python build/build.py --target all` and it crashed or the Installer doesn't work.

**Recovery Steps**:
1. Do **not** tag or publish anything.
2. The `dist/` folder is disposable. Delete the entire `dist/` folder to ensure no broken artifacts are lingering.
3. Read the terminal output to find the error (missing dependency, syntax error, missing NSIS plugin).
4. Fix the code.
5. Rerun the build command.

---

## 5. I pushed to the wrong branch

**Scenario**: You were working on a highly experimental feature, committed it, and accidentally typed `git push origin main` instead of pushing to your feature branch.

**Recovery Steps**:
1. Open your terminal.
2. Revert the last commit on `main` by creating a new "undo" commit:
   ```bash
   git revert HEAD
   ```
3. Push the fix:
   ```bash
   git push origin main
   ```
4. Now you can check out your feature branch and continue working safely.
