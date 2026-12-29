# Twenty-minute curtailment delay comparison

**Superseded by owner manual control:** at **18:11:07 Adelaide**, output changed
externally from303 to100. The owner confirmed that this was deliberate and
explicitly requested leaving the manual combination active. The adoption
journal is now **external_change_preserved**; the superseded host watchdog
2045725 has been stopped. Its recovery helper now treats release as terminal,
including if the owner later chooses303 again. No old automatic restoration
remains authorized. See the [manual-combination report](MANUAL_CURTAILMENT_COMBINATION_TEST_2026-12-27.md).
Neither long experiment completed an uninterrupted twenty-minute30.3% hold.

**Historical plan and observations:** the owner explicitly asked whether six
minutes was too short. The first planned twenty-minute worker below lost network
at17:50:26 and exited. Its host watchdog restored1100 at**17:51:27**, verified
all guards unchanged and exited0. The owner then reported saving **30.3% at
17:52**, reactivating the same field after restoration. An independent17:56:41
read confirmed raw303, PV4679W, export3982W, healthy state2 and zero faults.

A new observer adopted the owner's existing setting at**18:02:13**, without
an activation write. Directory:
`/config/.saj-h2-backups/adopted-output-20261227T073209Z`.
Host watchdog PID**2045725**, log
`/tmp/adopted-output-20261227T073209Z-watchdog.log`, root session**88446**.
The fixed restoration deadline is **18:13 Adelaide**, at least twenty minutes
after any second of the reported17:52 Save minute. No setpoint is resent and
the clock is not reset by a new activation. The observer's only permitted
physical command is exact restore1100.

Continuous supervised telemetry starts18:02:32; the interval before that is not
a complete telemetry record. Do not claim twenty continuous recorded minutes
from the native Save. Adoption matched the original full guarded baseline
except the intended raw303, exportOff; sample PV4392W, house731W, export3670W,
battery12W, SOC100%, running2, eight fault words zero. The exact Save-second is
unknown; the extra minute in the deadline accounts for this uncertainty.

## Earlier interrupted twenty-minute worker

It started **17:47:10 Adelaide** on27 December2026, originally due18:07:10.
It did not complete the planned hold because network access was lost.

Remote directory:
`/config/.saj-h2-backups/production-long-trial-20261227T071649Z`.
Independent Docker-host watchdog PID **2036318**; terminal log:
`/tmp/production-long-trial-20261227T071649Z-watchdog.log`.

## Fixed scope and interpretation

- Only functional **0x3650**: original **1100 (110%)**, fixed test **303 (30.3%,
  nominal 2,999.7 W)**, exact restoration **1100**. Single-word FC16, no retries
  of uncertain physical writes. The app mapping was confirmed by the owner in
  the earlier [investigation](STANUS_CURTAILMENT_INVESTIGATION_2026-12-27.md).
- No mode, schedule, grid-code, reactive power, AC-coupling, SOC/BMS or battery
  charging limit change. Export limitation remains Off throughout.
- Current preflight: healthy running state 2, eight fault words zero, SOC100%,
  PV **5,177 W**, house **843 W**, grid **−4,344 W**, battery **13 W**.
- A maximum twenty-minute observation, with the full target held once, no
  repeated setpoint or counter resetting. Shorter on faults/non-running state,
  sampled import energy 0.03 kWh, significant battery activity or outside edits.
- No early end just because afternoon PV drops ten percent. A delayed response
  can happen after the earlier six-minute window; a natural sunlight decline
  alone cannot be counted as successful curtailment.
- Recovery checks compare healthy generation with the **last observed sunlight**,
  not an assumption that afternoon PV must return to its earlier peak. Any
  claimed limiting/rebound must be assessed from the actual power trace.
- Host watchdog has a 45-minute process ceiling covering preparation, hold and
  recovery, but the journal's physical restoration deadline is twenty minutes
  plus a short cleanup allowance. It ends when exact restoration is confirmed.

The same-field native app Save was requested optionally before17:50. The owner
subsequently explicitly reported a later Save at17:52; that latest instruction
was handled by the fresh adoption above, not by pretending the old restored
journal still supervised it.

The new engine is `tools/commissioning/production_long_trial.py`. Four offline
tests cover a response delayed beyond six minutes while still holding the full
twenty-minute window, exact two-write restoration, the import cutoff, lost ACK
without resend and rejection of the short-window confirmation. Full suite:
**281 discovered / 279 pass / two platform skips**. Installed HA remains v0.5.47;
the commissioning process does not deploy controller changes or restart HA.

The new `tools/commissioning/adopted_output_observer.py` has four additional
offline tests: Save-based deadline, no activation writes, one-shot watchdog
restore and preservation of outside edits.

## Completion

The first long worker is **restored**. The owner-Save adoption is
**external_change_preserved**, not restored. The later owner instruction
supersedes the historical restoration plan above. Final read-only checks must
record the owner's actual configuration without setting output1100 or exportOff.
The current full offline suite discovered286 tests:284 pass, two platform skips.
