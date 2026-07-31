# Duplicate Detection Design

**Audience:** Technical Users
**Last Updated:** v1.0
**Applies To:** PRAMAAN Desktop v1.x
**Estimated Reading Time:** 5 minutes

---

*Documentation* > *[Features](../features/README.md)* > *Duplicate Detection Design*

[← Verification Feature](verification.md) | [Next: Exports Feature →](exports.md)

---

## Exact Match Design
We don't use fuzzy hashing. Duplicates are guaranteed 100% byte-for-byte identical via SHA256 or BLAKE2 collisions.

---

[← Previous (Verification Feature)](verification.md) | [Back to Documentation](../README.md) | [Next (Exports Feature) →](exports.md)
