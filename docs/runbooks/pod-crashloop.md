# PodCrashLooping

## Check
- `kubectl -n shop logs <pod> --previous`
- `kubectl -n shop describe pod <pod>`: OOMKilled? Probe failures? ImagePullBackOff (bad tag in git)?

## Fix
- Bad image or tag: revert the commit in `gitops/values/`
- OOMKilled: raise `resources.limits.memory` in the values file, then commit
