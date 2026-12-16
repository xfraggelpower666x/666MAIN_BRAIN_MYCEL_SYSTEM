# R19 Integration Handoff

- Project: 666StreamTranscoder v3.0 / Resin 3
- Repository: `xfraggelpower666x/666MAIN_BRAIN_MYCEL_SYSTEM`
- Working branch: `feature/666streamtranscoder-r19-ui-lifecycle-20261216`
- Verified pre-documentation HEAD: `5e159ae07d859ec29945293d2edb7987eb10bbe0`
- Pre-change backups:
  - `backup/666streamtranscoder-r19-ui-lifecycle-prechange-20261216`
  - `backup/666streamtranscoder-r19-source-stop-prechange-20261216`
  - `backup/666streamtranscoder-r19-universal-stop-prechange-20261216`

## Integrated source changes

- `radiostreamer/gui.py`: broadcast detach remains asynchronous; all broadcaster shutdown paths now use the same asynchronous source/monitor cleanup lifecycle.
- Source and monitor cleanup are tracked independently. Successful cleanup is not repeated if the other resource fails.
- Failed resources retain references and a retry context. New start/attach operations are fenced while cleanup remains unresolved.
- Existing PCM/playlist/crossfade/encoder/protocol implementations and the Electron IPC contract were not intentionally changed.
- `electron-ui/renderer.js`: prior R18 status-sequence and pending-command guards remain in the branch.

## Executed method-level regression

- R19 broadcast detach: 4/4 PASS, Python 3.13.5, inline extracted-method harness, 0.027 s.
- R19 universal source/monitor stop: 5/5 PASS, Python 3.13.5, inline extracted-method harness, 0.043 s.
- R18 renderer concurrency: 7/7 JavaScript assertions PASS with controlled DOM/IPC doubles on its recorded candidate.
- Test fixture files and JSON evidence are stored under `tests/r19_isolated/` and `EVIDENCE/`. The two Python fixture files have not yet been invoked as repository commands; the recorded results came from inline harness execution of the extracted production methods.

## Open host acceptance

- Full native Tk GUI start/stop and close/retry behavior.
- Actual PCM worker shutdown against real FFmpeg/capture devices.
- Physical WASAPI and VB-CABLE routing / hotplug.
- Real Shoutcast/Icecast provider attach/detach and network loss.
- Electron packaged-host acceptance.
- Local Windows portable and installer build; no cloud EXE builds.

## Guardrails

SOURCE FIRST; LOCAL BUILD; no Cloud EXE builds; `PROJECTS/666BUILD_CONTROL` unchanged; ZERO-ZERO-ZERO; Production HOLD. No current-pointer or production promotion is performed by this handoff.


## Retry-control correction

- A follow-up review found that the first retry guard also blocked the user's next STOP action after a partial cleanup failure. The main control now routes a retained cleanup context back to STOP, while start/attach remains fenced. Window close also refuses to proceed while a monitor-only cleanup remains.
- Targeted retry-control regression: 3/3 PASS in Python 3.13.5 using real worker threads and controlled resource doubles. The committed fixture is retained for reproduction; the observed run used an inline harness of the extracted methods.
- Backup: `backup/666streamtranscoder-r19-retry-control-prechange-20261216`.
