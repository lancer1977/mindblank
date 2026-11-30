---
publish: true
title: "HDHomeRun \"No Video Data\": Too Much Signal, Not Too Little"
mindblank: true
date: 2026-11-29
tags: [how-to, homelab, hdhomerun, antenna, ota-tv]
description: Missing channels and "no video data" on an HDHomeRun with signal strength at 100. The antenna amplifier was overloading the tuner, and unplugging it fixed the signal.
---

# HDHomeRun "No Video Data": Too Much Signal, Not Too Little

## Summary
- **Symptom:** channels missing in the HDHomeRun app, and others failing with "no video data".
- **Cause in this case:** an antenna amplifier overloading the tuner.
- **Fix:** disconnect the amplifier.
- **The trap:** signal *strength* read 100, which looks great. Signal *quality* was the number that mattered.

**Setup:** HDHomeRun FLEX DUO on an antenna (ATSC 1.0), checked from Arch Linux.

## Quick fix
1. Take the amplifier out of the line, so the antenna feeds the HDHomeRun directly.
2. Play a channel that was failing and read the tuner again (below).
3. If channels are still missing, rescan from `http://<tuner-ip>/lineup.html`.

## Read the signal
On Arch, `hdhomerun_config` comes from the AUR package `libhdhomerun-git`.
Start a failing channel on the TV, then:

```sh
hdhomerun_config <tuner-ip> get /tuner0/status
hdhomerun_config <tuner-ip> get /tuner1/status
```

An idle tuner reads all zeros, so check while something is playing. This only
reads status and does not interrupt playback. Take a few readings: the first
one after a tune can show `lock=none snq=0` before it settles.

## Before and after
Same channel, same antenna:

| Reading | Amplifier in | Amplifier out |
| --- | --- | --- |
| `ss` (strength) | 100 | 62 |
| `snq` (signal-to-noise quality) | 47 | 87 |
| `seq` (symbol quality) | 0 | 100 |

## What the pattern means

| `ss` | `snq` | `seq` | Suspect |
| --- | --- | --- | --- |
| Near 100 | Low | Low | Overload: remove or turn down the amplifier, or try an attenuator |
| Low | Low | Low | Weak signal: antenna aim, placement, cable |
| Good | Good | 100 | Reception is fine: look at the network or the app |

These are rules of thumb. We only tested the first row.

## What did not help
1. **Restarting the tuner.** `hdhomerun_config <tuner-ip> set /sys/restart self` was sent, and quality was still about 50 afterwards. It cuts off whoever is watching.
2. **Chasing the network.** `hdhomerun_config discover` said `no devices found` from our PC, but the tuner answered normally by IP. Pass the address: `hdhomerun_config discover <tuner-ip>`.
3. **Suspecting encryption or ATSC 3.0.** `http://<tuner-ip>/lineup.json` showed no DRM flags and ordinary MPEG2/AC3 channels.
