# Invalid MTP attempt

The previous oMLX process renamed itself to `omlx-server`, so the old stop script did not terminate it. The replacement server failed to bind port 8000, but the old readiness check accepted the previous listener. This attempt measured the baseline server despite MTP-enabled settings on disk. It was stopped before completion and must not be used as MTP performance evidence. Lifecycle checks were corrected before the replacement run.
