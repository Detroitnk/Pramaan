# PRAMAAN Updater Architecture

This document describes the design and architecture of the upcoming "Check for Updates" feature in PRAMAAN. Because PRAMAAN is a standalone desktop application with no dedicated backend server, it relies entirely on the **GitHub Releases API** to distribute updates globally.

## 1. The Update Flow

When a user clicks "Check for Updates", the application performs the following steps:

```text
App Starts
    │
    ▼
GET /releases/latest
    │
    ▼
Parse JSON Response
    │
    ▼
Compare "tag_name" with current app version
    │
    ▼
(If newer) Extract Setup.exe URL from "assets"
    │
    ▼
Show "Update Available" Dialog
    │
    ▼
Download Installer to %TEMP%
    │
    ▼
Verify SHA-256 Hash
    │
    ▼
Launch Installer and Exit App
```

## 2. API Endpoint

PRAMAAN queries the public GitHub REST API.
**Endpoint**: `GET https://api.github.com/repos/DetroitInk/Pramaan/releases/latest`

*Note: GitHub rate limits unauthenticated API requests to 60 per hour per IP. For a desktop app checking once on startup or manually, this is more than sufficient.*

## 3. JSON Response Example

When the API is called, GitHub returns a JSON payload. The updater only cares about two fields: `tag_name` and `assets`.

```json
{
  "tag_name": "v1.2.0",
  "name": "PRAMAAN 1.2.0",
  "body": "Release notes go here...",
  "assets": [
    {
      "name": "Pramaan-1.2.0-Setup.exe",
      "browser_download_url": "https://github.com/DetroitInk/Pramaan/releases/download/v1.2.0/Pramaan-1.2.0-Setup.exe"
    },
    {
      "name": "SHA256SUMS.txt",
      "browser_download_url": "https://github.com/DetroitInk/Pramaan/releases/download/v1.2.0/SHA256SUMS.txt"
    }
  ]
}
```

## 4. Version Comparison Logic

1. PRAMAAN strips the `v` prefix from the `tag_name` (e.g., `v1.2.0` becomes `1.2.0`).
2. It compares this string against its internal `app._version.__version__`.
3. If the remote version is strictly greater than the local version, an update is available.

## 5. Download & Verification Workflow

To ensure security and prevent corrupted installs:
1. PRAMAAN downloads `SHA256SUMS.txt` into memory.
2. It parses the expected hash for `Pramaan-<version>-Setup.exe`.
3. It downloads the actual `.exe` into the user's `%TEMP%` directory.
4. Once downloaded, it hashes the local file and compares it to the expected hash.
5. If they match, the installer is verified safe.

## 6. Installer Launch Process

Because an installer cannot overwrite an `.exe` that is currently running:
1. PRAMAAN uses `subprocess.Popen` to launch the downloaded installer from `%TEMP%`.
2. PRAMAAN immediately calls `sys.exit(0)` to close itself.
3. The NSIS installer runs, overwrites the files in `C:\Program Files\Pramaan`, and restarts the application when finished.

## 7. Error Handling

The updater must gracefully handle:
- **Offline / No Network**: Fails silently in the background, or shows "Could not connect" if triggered manually.
- **API Unavailable / Rate Limited**: Logs the HTTP error and aborts the check.
- **Corrupted Download**: If the SHA-256 hash fails, PRAMAAN deletes the file from `%TEMP%` and alerts the user that the download was corrupted.

## 8. State Machine

For robust implementation and debugging, the updater should follow this explicit state machine:

```text
Idle
  │
  ▼
Checking
  │
  ▼
Update Available (or Not Available -> Idle)
  │
  ▼
Downloading
  │
  ▼
Verifying
  │
  ▼
Ready to Install
  │
  ▼
Installing
  │
  ▼
Completed (or Failed)
```

## 9. Future Enhancements

Once the basic updater is stable, future versions could support:
- **Background Downloads**: Downloading the `.exe` silently while the user works, and only prompting them to restart once it's ready.
- **Beta Channels**: Allowing users to opt-in to pre-releases by querying `/releases` instead of `/releases/latest` and filtering for `prerelease: true`.
- **Delta Updates**: Downloading only binary patches instead of the full 150MB installer (Highly complex, low priority).
