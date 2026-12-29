# Daytime charge check — 27 December 2026, 10:02 Adelaide

The one-time follow-up completed a read-only assessment. **No Max charge action
was started and no charge-test electricity cost was incurred.** The battery was
already full, so forcing a charge test or discharging to make room was unnecessary
and outside the cost-constrained scope.

Two fresh FC03 samples, approximately 3.5 seconds apart:

| Reading | Sample 1 | Sample 2 |
| --- | ---: | ---: |
| Solar | 9,032 W | 9,049 W |
| Household load | 1,337 W | 1,388 W |
| Battery SOC | 100% | 100% |
| Battery power | −52 W | −63 W |
| Grid signed power | −7,639 W | −7,621 W |
| Battery voltage / temperature | 444.0 V / 30.0°C | 444.0 V / 30.0°C |

Positive battery watts denote discharge; negative denotes charge. Grid export
sign remains provisional in this integration. Fault words were all zero. BMS
current limits `0xA036–0xA037` were `[300, 0]`, consistent with 30.0 A discharge /
0.0 A charge at full SOC. Existing start guard blocks charge at or above 95% SOC.

The configured HA tariff selected **Solar sponge**, AUD **0.14146/kWh** import,
AUD 0.02/kWh export. This is the owner's saved tariff profile, not a live retailer
price feed or a guarantee of billing. A hypothetical 9.9 kW grid import for five
minutes is 0.825 kWh, about **AUD 0.1167 (12 cents)** in energy cost at that
configured import rate, before other excluded charges. This was not spent.

Observed PV minus home load was about 7.7 kW, below the nominal 9.9 kW grid target.
Moreover, normal TOU Max charge sets a grid-import target rather than proving
solar-only battery charging. Daylight alone does not guarantee a free test.

Readback before and after matched exactly: Self-consumption (mode 0), outside-TOU
Self-consumption (1), enabled masks 0/0, battery export permission 1. Profile
`[91,9900,0]`, firmware prefix `[5042,2018]`, protection words `[15,10,100]`, four
existing power-limit words `[1100,1100,1100,1100]`, and `0x3676=[200]` were only
read. No limits or settings were changed. No VPP action service was invoked.

Parent workspace raw evidence: `daytime-charge-check-2026-12-27.json`; reader
`daytime_charge_check_readonly.py`. Live Max charge and its Stop/automatic restore
therefore remain unverified. The one-time follow-up has finished; no further
automatic test should be assumed to be scheduled.
