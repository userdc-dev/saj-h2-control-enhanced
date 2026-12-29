# Curtailment control-path investigation after the manual comparison

## Result

The additional read-only checks at **18:55–18:56 Adelaide** found no disabled
documented reverse-flow controller prerequisite. The saved zero target remains
unenforced in the observed readings. No new inverter writes, restart, deployment
or firmware change were performed. The owner's manual settings remain active.
The exact reason for non-enforcement is still not established.

`inspect_curtailment_prerequisites_readonly.py` reads a fixed list of named
registers with FC03, twice; it contains no write methods. The two snapshots show:

| Check | Actual reading | Meaning and limit of the finding |
|---|---|---|
| Profile | [91,9900,0] | Same commissioned S3 family/rating |
| Meter wiring/address,0x3630..31 | [1,1] | Single-phase meter, address1 in the 2022 protocol |
| Reverse-flow controller,0x3635 | 1 | Documented enabled master that reads meter data; not Off or external-data slave |
| Meter feedback,0x4030 | 1 | Consistent single-phase meter feedback |
| Meter A,0xA03C | 1 | Online status; does not prove wiring/topology or every internal DSP control path |
| Export target/mode,0x365A..C | [0,0,1] | Zero target, total-power mode enabled |
| Requested/effective app mode,0x3647/4022 | 0/0 | Both report Self-consumption |
| Grid-port output cap,0x3650 | 1100 | Owner's current110% value; no fresh output-cap experiment |
| Run/faults | 2/eight zero words | Healthy sampled state |

First snapshot: Meter A raw power64144=**−1392W**, identical to the system-grid
reading. Next meter read−1407W and subsequent system read−1418W; these are
sequential readings, not simultaneous. PV2334–2338W, house930–954W and battery
10–12W support real surplus. This makes an absent meter, the documented master
enable beingOff, or only a stale frontend value poor explanations for this
snapshot. It does not certify physical meter wiring or firmware implementation.

The earlier supplementary18:55:42 snapshot showed inverter AC2154W and site
export1539W while the owner-selected zero-export setting was still present in
the following named checks. The distinct inverter/grid-port/site power values
must not be interchanged when assessing a limit.

Raw evidence is in
`docs/evidence/control-path-2026-12-27/curtailment-prerequisites-current.json`
and the two supplementary read-only captures alongside it.

## Source comparisons

The local primary SAJ H2 communication protocol dated2022-12-02 identifies
0x3635 as reverse-flow master/slave enable:0 disabled,1 enabled master reading
meter data,2 enabled slave receiving external data. This is a distinct setting
from0x365C. It has now been read directly, not guessed or written.

- A [Home Assistant owner report](https://community.home-assistant.io/t/saj-solar-inverter/111932/298)
  describes physical output reduction using0x3650 on another H2. We already
  tested that same address with app pairing,FC06 and single-wordFC16; the report
  supplies no additional activation step or S3-A firmware prerequisite.
- The [Stanus unresolved export report](https://github.com/stanus74/home-assistant-saj-h2-modbus/discussions/136)
  still has no replies. It corroborates a symptom on another installation,
  not the cause here.
- [OpenAmpere's H2 knowledge page](https://github.com/Gr33ndev/OpenAmpere/blob/main/docs/devices/saj/h2-family.md)
  explicitly distinguishes documented mappings from hardware-confirmed writes.
  It lists the same365A/365C mechanism; it does not provide a proven alternative
  export activation sequence for this S3-A. Do not transplant its passive,
  backup-reserve or undocumented0x8300 controls into this commissioning test.
- [Eniris's compatibility page](https://docs.eniris.com/en/Controller/Devices/PV-hybrid-and-battery-inverters/SAJ)
  advertises H2 curtailment but publishes no exact command sequence. Its
  backup-port compensation note for an H2 without its own meter does not
  establish a fix for the present meter-enabled installation.
- SAJ's [eManager manual firmware table](https://www.saj-electric.com/hubfs/Guides%20and%20Manuals/eManager/eManager_User_Manual_en.pdf#page=44)
  describes compatibility upgrades for listed models. It does **not** list
  H2-(5K-10K)-S3/S3-A in that table; T2/HS3 thresholds cannot be applied to this
  inverter's2.018/5.042 versions. No supported update version was established.

## Outstanding requirement

The unresolved question is whether this exact S3-A firmware requires a different
supported activation/commit, has a feature/firmware prerequisite, or does not
implement the public map's limiting behavior in this configuration. These are
investigation candidates, not a confirmed firmware diagnosis.

Separately the owner reproduced native timed-export schedule loss with both
all days and one day selected. Its dedicated table/enable mapping is not known.
Changing ordinary battery TOU masks or0x3660 cannot be claimed to fix it.

The [unsent technical enquiry](SAJ_CURTAILMENT_SUPPORT_REQUEST.md) now includes
the enabled master/meter evidence. Further identical target writes have no new
mechanism to validate; no working curtailment actuator is claimed.
