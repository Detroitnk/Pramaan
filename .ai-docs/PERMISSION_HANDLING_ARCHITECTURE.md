# NTFS Permission Handling Design

*This is a focused design document under the master [EVIDENCE_ACQUISITION_ARCHITECTURE.md](EVIDENCE_ACQUISITION_ARCHITECTURE.md).*

## 1. Core Philosophy
A forensic tool must observe, never modify. PRAMAAN strictly adheres to the following principles regarding Windows Security:
- **No modification of permissions:** Never take ownership, modify ACLs, or rewrite metadata.
- **Trap at the I/O Boundary:** Never use TOCTOU (Time-of-Check to Time-of-Use) functions like `os.access()`. Always detect permissions exactly when acquiring the handle:
  ```python
  try:
      with open(file, "rb") as f:
          # acquire
  except PermissionError:
      # handle access denied
  ```

## 2. Unacquired State Handling (Access Denied)
When the Acquisition Layer encounters a `PermissionError`, it records the file's status as `ACCESS_DENIED` and passes it down the pipeline. The file will not have a hash, but its discovery and failure reason are explicitly tracked in the Manifest.

**Manifest Example:**
```json
{
    "path": "C:\\Users\\Target\\protected_file.dat",
    "status": "ACCESS_DENIED",
    "hashes": {}
}
```

## 3. User Experience (UX) & Elevation Strategy
PRAMAAN guides non-technical Investigating Officers (IOs) automatically without interrupting long-running acquisitions.

### Uninterrupted Acquisition
If a scan running in Standard Mode encounters a `PermissionError`, it **does not** pause immediately. Pausing a multi-hour scan on the first protected file is unacceptable UX and severely degrades forensic throughput.

Instead, PRAMAAN aggregates permission failures quietly in the background while continuing the scan:
*Status indicator:* "Protected files encountered: X ... Continue scanning..."

### Post-Scan or Threshold Dialog
Once the scan completes (or a configurable threshold is reached), PRAMAAN displays an aggregated warning:
> **"Some files require Administrator permission. Restart PRAMAAN now?"**
> `[Yes]` `[Continue without Administrator]`

If the user clicks **Yes**, PRAMAAN automatically saves the exact session state, relaunches the process elevated via UAC, and resumes the scan natively for the unacquired files.

## 4. Transparent Reporting
Reports explicitly document the limits of the acquisition (which files could not be read, and why) so the record is complete and court-ready. PRAMAAN performs logical acquisition through the Windows file system; it does not claim physical, write-blocked, or VSS acquisition.

**Example Report Output:**
- **Files Discovered:** 11
- **Files Acquired:** 10
- **Files Hashed:** 10
- **Access Denied:** 1
- **Locked:** 0
- **Missing:** 0

**Detailed Evidence Log:**
- **Evidence 1-10:** SHA256 hashes generated successfully.
- **Evidence 11:** 
  - **Status:** ACCESS_DENIED
  - **Reason:** Windows Security prevented acquisition.
  - **Recommendation:** Acquire using Administrator privileges or VSS.
