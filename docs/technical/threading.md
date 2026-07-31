# Threading Model

**Audience:** Developers
**Last Updated:** v1.0
**Applies To:** PRAMAAN Desktop v1.x
**Estimated Reading Time:** 5 minutes

---

*Documentation* > *[Technical](../technical/README.md)* > *Threading Model*

[← Architecture Overview](technical/architecture.md) | [Next: Configuration System →](configuration.md)

---

## Background Workers
UI runs on MainThread. Scanning runs on `QThreadPool` via `QRunnable` to prevent UI freezing. Signals marshal data back.

---

[← Previous (Architecture Overview)](technical/architecture.md) | [Back to Documentation](../README.md) | [Next (Configuration System) →](configuration.md)
