# 666StreamTranscoder v3.0

**RESIN 3 · Universal Stream / Relay Engine**  
**Repository path:** `PROJECTS/666StreamTranscoder/`  
**Runtime base:** 3DX Radio Streamer 1.3.0 — preserved and extended additively.

## Preservation

The complete 3DX Radio Streamer 1.3.0 source is retained in the active project and in `legacy/3dx-radio-streamer-1.3.0/`. The original source snapshot remains untouched. Existing queue, media resolver, FFmpeg decode/encode path, Shoutcast v1/v2 and Icecast output, built-in server, Cloudflare tunnel, UPnP, WASAPI capture, app capture, input devices, microphone ducking, metadata, Last.fm, wizard, settings, tests and build scripts are retained.

## v3.0 additions in this source revision

- Automatic crossfade for finite queue tracks, configurable from 3 to 15 seconds (default 8 seconds).
- Skip requests the same crossfade into the prepared next queue source.
- The transition is mixed in the existing PCM mixer. The persistent MP3 encoder and output socket are not restarted.
- Finite-source decode buffering supports the configured transition window; live sources retain their short buffer to avoid adding latency.
- Direct HTTP(S) internet-radio relay input uses the existing FFmpeg decode and output pipeline.
- Local monitor Play/Stop and volume are independent of the outgoing relay. Stopping local monitoring does not disconnect the radio server.
- Visible SOURCE / MONITOR / ENCODER / SERVER / RELAY / ERROR indicators.
- Resin 3 separates runtime boundaries into InputRouter, RelayController, EncoderEngine and OutputEngine while delegating FFmpeg, capture and protocol primitives to 3DX.
- Independent stream gain (0–200%) is applied after the monitor tap; local monitor gain (0–100%) remains independent.
- Input and output peak meters report dBFS separately; the existing EBU R128 loudness monitor remains available for silence detection.
- Reconnect uses bounded exponential backoff (base delay from the existing setting, cap 60 seconds; max retries 0 still means unlimited).
- Local monitor output-device selection includes physical outputs and VB-CABLE endpoints exposed by PortAudio.
- Resin 3 adapters under `radiostreamer/resin3/` include input routing, relay health/watch, encoder lifecycle, output routing, signal gain/metering, status bus and local monitor.

## R06 runtime boundary and routing safety

- Added eight adapter-oriented runtime acceptance tests for input, decoder/capture delegation, persistent encoder, protocol output, relay recovery, and independent monitor/stream audio.
- Added two route-safety tests for VB-CABLE output-to-input loop prevention and physical-monitor routing.
- Monitor startup now rejects VB-CABLE feedback when the broadcast input captures CABLE Output and the local monitor targets CABLE Input; this protection does not disconnect the broadcaster.
- Validation is local to monitor startup and does not change existing stream or virtual audio device settings.
- These are source-level changes and acceptance tests, **not** evidence of a completed native Windows or live Shoutcast/Icecast run.

## R11 native Windows Core Audio endpoint identities

- Additive Windows Core Audio COM adapter reads `IMMDevice::GetId` and
  friendly name for active render endpoints. The stable `IMM:` identity
  survives PortAudio/PyAudioWPatch index reorder when the mapping to the
  native sound device is unique.
- Existing legacy `PA:`/`WASAPI:` selections remain supported.
  Ambiguous native mappings fail rather than silently rerouting.
- Read-only Windows hardware inventory and manual device/hotplug,
  VB-CABLE, provider and installer acceptance procedure are in
  `docs/R11_WINDOWS_HARDWARE_ACCEPTANCE.md`.
- CI includes mocked identity tests plus native COM enumeration on a Windows
  GitHub runner. **A CI VM cannot certify physical audio hardware.**

```powershell
python scripts/windows_hardware_probe.py --json
```

## R10 device-identity and failure routing

- Monitor output choices now show the PortAudio enumeration index, host API and
  exact device name. On opening, all three are checked again. A stale selection
  fails visibly instead of silently sending audio to a different output.
- Existing legacy plain monitor names are preserved if unambiguous. Duplicate
  names are rejected until an indexed device is selected.
- WASAPI loopback choices similarly show `WASAPI:<index> | <name>`. Existing
  unique legacy settings continue to work; duplicate or missing explicit
  endpoints are rejected rather than falling back to the default.
- The VB-CABLE feedback guard distinguishes standard, A, B, C and D cable
  instances. The same cable feeding itself is blocked; two different cables
  are not treated as the same device.
- Real local socket disconnect/reconnect tests supplement the existing mocked
  relay failure tests without contacting external radio providers.

Device indices are validated at runtime and are **not persistent Windows
IMMDevice endpoint IDs**. A fully persistent endpoint-ID routing implementation
and device hotplug acceptance require Windows host verification.

```powershell
python -m unittest discover -s tests -p 'test_device_routing.py' -v
```

## R09 FFmpeg process and pipe lifecycle repair

The original PCMSource and the Resin 3 EncoderEngine now explicitly release
FFmpeg stdin/stdout/stderr after process shutdown and bounded reader-thread joins.
Repeated PCMSource.close calls are harmless. Process/pipe cleanup is separate
from the normal playback/crossfade path: no new encoder or stream reconnection.

Five targeted process/pipe regression tests are included:

```powershell
python -m unittest discover -s tests -p 'test_pipe_lifecycle.py' -v
```

The result is only marked accepted after GitHub Actions passes and its logs
are checked for ResourceWarning. Hardware-specific testing remains separate.

## R08 isolated end-to-end audio gate

The R08 synthetic end-to-end test generates local tone WAV files, runs the real existing FFmpeg encoder and local HTTP radio server, and verifies **automatic crossfade** and **Skip crossfade** while retaining the same encoder process and HTTP listener. It decodes the received MP3 back to audible PCM.

The isolated CI test binds only to `127.0.0.1`, uses no public broadcaster, secrets, driver, or hardware. Run with:

```powershell
python -m unittest discover -s tests -p 'test_e2e_synthetic.py' -v
```

This is an executable acceptance test, not a declaration that it passed; inspect the matching GitHub Actions run. Windows WASAPI, virtual cable device identity and real Shoutcast/Icecast remain separate acceptance gates.

## Optional local monitor

The monitor uses `sounddevice` and `numpy`. Install them only if local playback is needed:

```powershell
python -m pip install -r requirements-monitor.txt
```

No audio driver is installed automatically. Existing VB-CABLE/physical device setup remains under the user's control.

## Start on Windows

1. Install Python 3.10+ (Python 3.11/3.12 recommended).
2. Install FFmpeg and ensure `libmp3lame` is available.
3. Install base dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Start:

   ```powershell
   python 666StreamTranscoder.py
   ```

   Or run `Start-666StreamTranscoder.bat`.

## Build Windows portable / installer

```powershell
powershell -ExecutionPolicy Bypass -File build\\build.ps1
```

Inno Setup 6 is required for the installer stage. Windows packaging and physical audio-device acceptance must be performed on a Windows host.

## Test commands

```powershell
python scripts/run_resin3_acceptance.py
```

The targeted headless acceptance command avoids original 3DX hardware scripts that are unsafe for `unittest discover`. See `docs/R07_ACCEPTANCE.md` and the repo-scoped CI workflow for execution evidence. Windows WASAPI and external provider acceptance remain separate. Native Windows GUI, WASAPI, physical monitor output, portable build, installer and real user-owned radio-provider acceptance remain open.

## Configuration and secrets

Existing 3DX settings remain compatible. Crossfade, stream gain, monitor gain/device and relay settings are stored in the current application settings. Stream passwords stay in local user settings and must never be committed.

## Licensing

The preserved 3DX source baseline retains its original MIT license and third-party notices. Resin 3 adapter code delegates to existing 3DX primitives; it does not replace or erase their attribution.


## R19 asynchronous audio lifecycle

- Broadcast-output detach and complete audio-source shutdown are dispatched to the existing background-worker boundary; the Tk event loop receives completion through the existing event queue.
- Shutdown now covers both legacy broadcaster instances and R18 continuity-source instances. Source and monitor cleanup outcomes are tracked independently so a successful resource release is not repeated when the other resource fails.
- Failed cleanup keeps the remaining resource reference and a retryable lifecycle context. New start/attach operations remain fenced until the pending cleanup has completed.
- The existing PCM engine, playlist, crossfade mixer, output protocol, monitor implementation and Electron IPC contracts are retained.
- Isolated regression evidence: 4/4 output-detach method harness checks and 5/5 universal source/monitor-stop checks passed in Python 3.13.5 using real Python threads and controlled resource doubles. These are method-level tests, not a full Tk GUI or audio-hardware acceptance.
- R18 Electron renderer concurrency evidence remains separate: 7/7 JavaScript assertions passed with controlled DOM/IPC doubles; packaged Electron host acceptance remains open.
- Windows device identity/hotplug, physical WASAPI/VB-CABLE routing, real Shoutcast/Icecast provider acceptance, local Windows portable/installer build and full native GUI acceptance remain open. Production remains HOLD.
- Reproduce the committed method-level tests from the project root with `python tests/r19_isolated/test_gui_cleanup.py` and `python tests/r19_isolated/test_universal_stop.py` after installing the project's Python runtime. The recorded chat-run evidence used extracted production method bodies and controlled doubles; the committed fixture files have not yet been invoked as repository commands.


- R19 retry control: the main control retries unresolved cleanup instead of deadlocking behind the start guard; start/attach remains blocked until all retained resources are released. Close now checks retained monitor cleanup as well as broadcaster shutdown.
