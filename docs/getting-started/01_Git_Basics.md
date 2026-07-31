# Git and GitHub Basics for PRAMAAN

Welcome! If you've been writing code and are now looking to distribute your software professionally, this guide will teach you the fundamentals of version control (Git) and online collaboration (GitHub). 

We will learn using visual analogies and your actual project, **PRAMAAN**, as the example.

---

## 1. The Big Picture: How Code Becomes a Release

Before typing any commands, you must understand the journey your code takes. 

```text
  Your Computer
        │
        ▼
  Folder (C:\Users\...\folderhash-desktop)
        │
        ▼
  Git Repository (The Hidden Time Machine)
        │
        ▼
  Commit (Saving locally)
        │
        ▼
  GitHub (Uploading source code)
        │
        ▼
  Tag (Placing a bookmark on a version)
        │
        ▼
  Release (The public download webpage)
        │
        ▼
  User Downloads your App
```

### GitHub vs. GitHub Releases
Most beginners think GitHub stores `Installer.exe`. **It doesn't.**
- **GitHub** stores **Source Code** (the raw instructions).
- **GitHub Releases** stores the **Installer.exe** (the final, built product).

---

## 2. Core Concepts (Explained Visually)

### The Repository (The Vault)
A repository is just your project folder, but with a hidden `.git` folder inside it that tracks every change you make. 
- **Locally**: You must be *inside* this folder in your terminal to use Git commands.
- **On GitHub**: This is the remote backup of your source code.

### The Commit (The Local Save)
**Why?** A commit does NOT upload your code. A commit only saves a permanent snapshot to your *local computer's* hard drive.
- Think of it like pressing `Ctrl + S` in a video game. It creates a save file you can always return to.

### Push (The Upload)
**Why?** Once you have made several local Commits, you use `git push` to upload those saves to GitHub.com. 

### The Tag (The Bookmark)
This is often the hardest concept for beginners. 
Imagine a physical notebook:
- Page 1: You wrote the UI.
- Page 2: You fixed a bug.
- Page 3: You added export features.
- Page 4: You finished version 1.10.0.
- Page 5: You started working on version 1.10.0.

If you place a physical bookmark on **Page 4**, that bookmark is a **Tag** (e.g., `v1.10.0`). It simply marks exactly where a specific version was finished in your history.

---

## 3. Look Before You Leap (Crucial Git Habits)

**Never type commands without first checking where you are.**
Every workflow should begin with these three commands to prevent accidental mistakes:

1. **`git status`**
   - *Why?* Tells you exactly what files you have changed and whether you have uncommitted work.
2. **`git branch`**
   - *Why?* Tells you which branch you are on. You don't want to accidentally push unfinished code straight to the `main` branch.
3. **`git remote -v`**
   - *Why?* Tells you which GitHub repository you are connected to (e.g., `DetroitInk/Pramaan`).

---

## 4. Tracked vs. Untracked Files

Not every file in your folder belongs in Git. Git should **only** track source code.

### Files that MUST be committed (Source Code):
- `pyproject.toml`
- `main.py`
- `app/ui/main_window.py`

### Files that MUST NEVER be committed (Generated/Built files):
- `dist/` (Contains your compiled `.exe` and `.zip` files)
- `__pycache__/` (Python's temporary cache)
- `app/_version.py` (Generated dynamically by `build.py`)

### Fixing your Git History
If Git accidentally tracks generated files, run these exact commands in your terminal to stop tracking them (this won't delete them from your PC):
```bash
git rm --cached app/_version.py
git rm --cached build/version_info.txt
```

Then, add this to the bottom of your `.gitignore` file:
```text
app/_version.py
build/version_info.txt
dist/*.zip
dist/*-Setup.exe
dist/SHA256SUMS.txt
```

---

## 5. How to Save Your Work Safely

> [!WARNING]
> **Never use `git add .`**
> Running `git add .` blindly scoops up every file in your folder, including 150MB compiled binaries, ruining your history forever. 

**Always explicitly add the files you actually changed.**

```bash
# 1. See what changed
git status

# 2. Add ONLY the specific files you want to save
git add app/ui/main_window.py
git add pyproject.toml

# 3. Save it locally (Commit)
git commit -m "fix export button alignment"

# 4. Upload to GitHub (Push)
git push origin main
```
