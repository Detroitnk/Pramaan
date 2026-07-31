# Architecture Overview

**Audience:** Developers, Architects
**Last Updated:** v1.0
**Applies To:** PRAMAAN Desktop v1.x
**Estimated Reading Time:** 5 minutes

---

*Documentation* > *[Technical](../technical/README.md)* > *Architecture Overview*

[← Supported Hashes](../features/supported-hashes.md) | [Next: Threading Model →](threading.md)

---

## The 4-Layer Model

```mermaid
flowchart LR
    Platform --> UI
    UI --> Services
    Services --> Engine
```

1. **Platform**: OS integration.
2. **UI**: PySide6.
3. **Services**: Async execution.
4. **Engine**: Core folderhash CLI.

---

[← Previous (Supported Hashes)](../features/supported-hashes.md) | [Back to Documentation](../README.md) | [Next (Threading Model) →](threading.md)
