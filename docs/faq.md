# Frequently Asked Questions

## General

### What is FolderHash Desktop?

FolderHash Desktop is a Windows desktop application for computing cryptographic hashes of every file in a folder. It is designed for digital forensics professionals who need to prove file integrity and maintain chain-of-custody records.

### Is FolderHash free?

Yes. FolderHash Desktop is open source under the MIT License.

### What operating systems are supported?

Windows 10 and later (64-bit) is the primary platform. The application also launches on macOS and Linux for development purposes, though platform-specific features (DPI scaling, taskbar integration) are Windows-only.

## Scanning

### Which hash algorithms are available?

FolderHash supports 14 algorithms across five families:
- **SHA-2:** SHA224, SHA256, SHA384, SHA512
- **SHA-3:** SHA3-224, SHA3-256, SHA3-384, SHA3-512
- **BLAKE2:** BLAKE2b, BLAKE2s
- **Checksums:** CRC32, Adler32
- **Legacy:** MD5, SHA1

### Can I select multiple algorithms for a single scan?

Yes. Select any combination of algorithms from the picker. The results table shows the digest of the first selected algorithm; hover any hash cell to see all computed digests.

### How large a folder can FolderHash handle?

FolderHash uses a virtual table model (only visible rows are rendered) and streaming file hashing (files are never loaded entirely into memory). It has been tested with trees containing tens of thousands of files. Performance depends on disk speed and file sizes.

### Can I cancel a scan?

Yes. Click the **Cancel** button during a scan. Partial results are preserved and displayed in the table.

### Can I pause and resume a scan?

Not in Version 1.1.0. The Pause/Resume buttons are visible but disabled. This feature will arrive in a future version.

## Data and Privacy

### Where is my data stored?

- **Installed mode:** `%APPDATA%\FolderHash\` (configuration, logs, crash reports).
- **Portable mode:** `.\data\` beside the executable.

### Does FolderHash send data over the network?

No. FolderHash is entirely offline. It does not phone home, check for updates automatically, or send telemetry. All processing happens locally.

### Do log files contain file contents?

No. Log files contain only metadata: file paths, sizes, hashes, timestamps, and error messages. File contents are never logged.

## Troubleshooting

### The application does not start

- Verify you have Windows 10 or later (64-bit).
- Check for a crash report in `%APPDATA%\FolderHash\crash\`.
- Try deleting `%APPDATA%\FolderHash\config.json` to reset configuration.

### The scan reports "Cannot scan folder"

- Ensure the folder exists and is accessible.
- Check that you have read permissions on the folder and its contents.
- Network drives and very long paths (>260 characters) are supported but may be slower.

### Export is disabled

Export is an intentional placeholder in Version 1.1.0. It will arrive in a future version using the shared CLI engine exporters (TXT, CSV, JSON, HTML).
