# R14 Electron / Resin3 Host, Command Bridge & Windows packaging candidate

This is an additive engineering candidate; physical Windows host acceptance remains OPEN.

## Preserved authority
Original `RadioStreamer.py`, 3DX 1.3.0 legacy snapshot, Resin3 FFmpeg/mixer/decoder, existing Tk event loop, all settings, crossfade, routing, monitor and Shoutcast/Icecast pipeline remain intact. R13 read-only status contract is extended, not replaced. Original `build/build.ps1` and Inno setup remain untouched.

## Host / command entry
The original Python GUI is the only audio process owner. Normally `STREAMTRANSCODER_REMOTE_CONTROL` is absent, so commands are disabled.
When the packaged Electron app explicitly launches the existing 3DX runtime after a native confirmation, it sets `STREAMTRANSCODER_REMOTE_CONTROL=1` for that child process only. The GUI generates a session HMAC key in its existing user-data directory (same-user permission boundary), writes the sanitized status every second with `control_enabled`, and polls a single atomic local command inbox inside its Tk event pump. The key is never transmitted to renderer, copied to logs or included in status. 
Electron main process accepts three fixed actions only: `go_live`, `off_air`, `skip`. Requests are signed with HMAC-SHA256, PID-bound, nonce-bound and expire in 5s. No renderer-provided file path, shell or settings arguments. New requests never overwrite pending commands. Python validates signature and replay before invoking **existing** GUI methods. `go_live` and `off_air` require another human confirmation in the original GUI. The existing `start()` validations apply. `skip` only works for an active playlist broadcaster.
This is same-user local process isolation, not a network security boundary or protection from malware under the same Windows account. Validate its behavior on a real Windows host before considering it production safe.

## Packaging R14
Run `powershell -NoProfile -ExecutionPolicy Bypass -File build/R14_BUILD_WINDOWS.ps1 -Action all` from the existing project folder, after explicitly installing Python, Node, npm, PyInstaller requirements and Electron dependencies.
The script invokes the **original** PyInstaller 3DX builder with user consent and then `electron-builder` with `electron-ui/builder-r14.json` using NSIS and Portable targets. The R14 Windows bundle includes the original 3DX one-folder engine and its packaged FFmpeg/yt-dlp/license files via `extraResources`. Existing R13 UI-only packaging remains available separately and unchanged.
Original 3DX GUI opens as a separate desktop window when explicitly launched. This is **not** a single-window fully native Electron migration. No real EXE or Setup is claimed until Windows build and artifact readback.

## Real Windows host gates
1. Artifact SHA-256, license and FFmpeg path readback; execute bundled original runtime self-test.
2. Launch Electron and original 3DX GUI; verify fresh snapshot and PID/session match with no secrets exposed.
3. Prove missing/stale sessions reject all commands; rejected/tampered/replayed commands never operate.
4. With a permitted **local test stream** only, validate GO LIVE confirmation, OFF AIR confirmation, SKIP crossfade, encoder/socket persistence, and routing feedback guard.
5. Verify hardware WASAPI IMMDevice hotplug, physical output, VB-CABLE loop prevention, monitoring isolation, Shoutcast/Icecast external provider only with explicit permission.
6. Reboot/cold start, install path selection, portable isolation, uninstall, and runtime rollback/recovery.
The included `scripts/R14_WINDOWS_HOST_ACCEPTANCE.ps1` performs only safe file/status inventory; it does not certify these interactive gates.

## R14.1 delivery correction — 2026-12-13

Active build requirements include the existing monitor requirements, and the active PyInstaller build no longer excludes NumPy. Frozen runtime self-test checks sounddevice/PortAudio library and NumPy availability without opening a physical monitor. Historical legacy files remain unchanged.
The R14 wrapper rejects pre-existing EXEs/checksum files rather than deleting them, requires each requested non-empty versioned artifact, and hashes only those artifacts. Explicit `-ApproveOriginalBuild` permits an isolated noninteractive build; the normal confirmation remains the default. No physical Windows/provider acceptance is inferred from this change.
