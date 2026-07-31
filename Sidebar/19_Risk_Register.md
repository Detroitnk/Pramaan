# 19 Risk Register
- **UI Risk:** Layout jitter during width animation. Fix: Set `minimumWidth` and `maximumWidth` simultaneously.
- **Performance Risk:** QStackedWidget repaints visible children during resize. Fix: Keep animation fast.
- **State Risk:** Conflicting nested active states. Fix: Recursive active selection logic.
- **Rollback:** Fully revertible presentation-layer changes.
