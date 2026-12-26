# Resuming work
1. The lock is the folder `.lock/` with a file `heartbeat`. If `.lock/heartbeat` was modified less than 40 minutes ago, another session is working: stop. If older, check `git log -3`, recently changed files and running Blender processes; if nothing is active, take over.
2. Take the lock: `mkdir -p .lock && date > .lock/heartbeat`. Touch it whenever a piece finishes. Remove `.lock` when stopping.
3. Look at `git status` first. Keep and check unfinished work from the last run rather than discarding it.
4. Continue from **Next** in `docs/PROGRESS.md`. The master alone commits and pushes; workers only write their own files.
5. Before each push: the app builds (once it exists), and there are no secrets, personal data, local paths or copied media in the diff.
6. Stop heavy work if free disk is under 8 GB. Run one Blender at a time.
7. Commit identity is already set in this clone. Do not change it.
