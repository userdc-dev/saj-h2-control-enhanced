# Draft technical enquiry — not sent

Please confirm the supported local solar/export curtailment procedure for an
H2-10K-S3-A, device code 0x005B, rated-power readback 9,900 W, display firmware
5.042 and control firmware 2.018. Working-mode changes and TOU schedules work,
but the documented export/output limits have not demonstrated enforcement.

With a healthy running inverter, full idle battery, online Meter A and surplus
PV, we confirmed all-day Total Power export targets in elekeeper and Modbus:
0 W = 0x365A raw 0, 3,000 W = raw 303, enabled 0x365C = 1. Export remained above
the target during six-minute windows, including an idle Time-of-Use comparison.
Single-word FC06 and FC16 export writes have both been tested. The exact
Stanus74 export handler was also executed with real measured-power observation;
it adds no apply/commit or export-enable command.

For the separate Power Adjustment → Inverter grid-port output power setting,
0x3650 raw 303 was paired directly with **30.3% shown in elekeeper**. The owner
also pressed Save beside that same setting. No immediate reduction in PV or
reported AC output followed. A communication timeout limited that native Save
comparison to about 1.5 minutes before restoration, so we do not claim a full
five-minute native-Save test. The full test report contains the later timed
comparison and its precise limits. All temporary settings were restored, and
existing SOC/BMS, reactive power, country and voltage/frequency protections
were preserved.

Please clarify:

Additional direct double read at18:56 Adelaide: meter wiring/address0x3630..31
=[1,1], reverse-flow master/slave enable0x3635=1, reported meter mode0x4030=1,
Meter A online0xA03C=1, export settings[0,0,1]. Meter A itself reported−1392W
at the same value as system-grid power; PV~2334W, house~954W, battery~12W,
healthy running2/eight fault words0. Thus the documented separate reverse-flow
master enable is alreadyOn, not an omitted setting to suggest blindly.
See [the follow-up control-path checks](CURTAILMENT_CONTROL_PATH_CHECK_2026-12-27.md).

1. Are 0x365A/0x365C and 0x3650 physically supported on this exact S3-A hardware
   and firmware, or are they stored presets requiring another supported enable
   or apply command?
2. Does 0x3650 constrain total inverter AC output, the inverter grid port, net
   site export, or only a particular working mode? Does backup-load placement
   change its meaning?
3. What documented local command selects the separate Soft export / Hard export
   / Soft-Hard generation option, and which grid-code prerequisites apply?
   We have not guessed this register or altered the installed grid code.
4. Is a manufacturer-supported firmware update or configuration prerequisite
   needed? Please supply the applicable S3-A register map and command sequence.
5. Which supported volatile setpoint should a home energy controller use for
   frequent export/generation changes, and what rate, timeout, readback and
   fallback behavior are specified?
6. The owner additionally reports that enabling Time of Use Export Limitations,
   adding an all-days entry and saving shows no error, but both the switch and
   schedule disappear after reopening. Is this feature supported on firmware
   2.018? What is the export-schedule table/enable/readback command, and are
   there repeat/day/date/time prerequisites? The owner repeated with one day
   selected; that schedule also disappeared after reopening.
7. The app accepts−1000..9900W for the all-day target. What precisely does a
   negative value request on this model? We have not assumed import semantics.

Later owner-managed combination observations are retained separately. The owner
explicitly requested leaving those manual settings active; the earlier test
restoration statement does not describe their later chosen configuration.

Measurements, exact write scope and restoration evidence are retained in
[the investigation](STANUS_CURTAILMENT_INVESTIGATION_2026-12-27.md). The owner can
provide the serial number privately to support. No third-party integration was
installed alongside the existing monitor, and no country/protection workaround
was attempted.
