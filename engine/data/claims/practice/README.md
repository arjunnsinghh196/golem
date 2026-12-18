# Practice claims

92 fictional Texas homeowners claims on the Texas FAIR Plan form (`tfpa-ho-2024-10`). Each one comes
with a full set of documents and a decision. Golem works every claim end to end, and
`golem-practice` checks its result against the decision.

**These are not adjuster-reviewed.** Claude (an AI) wrote the claims and made the decisions from the
TFPA form text and Tex. Ins. Code ch. 542. Every claim says so in `review.written_by`, and
`review.reviewed_on` is empty. They are practice material and a regression check, not ground truth
for a published accuracy number. That needs the locked, adjuster-written set in
`achievements.md` (Achievement 1). The people, addresses, policy numbers and events are all made up.

## What's in a claim

- `<id>.yaml`: the facts, policy, estimate, statutory events, an `as_of` date (so a run is
  reproducible) and an `answer`.
- `<id>/`: the documents an adjuster would see. Every claim has a declarations page, the first notice
  of loss and the field inspection. Most also have an estimate, and some have a police report,
  weather data, a fire marshal or engineer report, a utility letter, a city order or a pawn record.

The `answer` holds:
- the decision (pay, pay_in_part, deny, need_more_info)
- the amount payable now
- which deductible applies
- the reasoning
- the clauses, and the walk's clause IDs
- missing documents
- whether a senior must decide, and why
- the traps a junior might fall into

Amounts were worked out with separate arithmetic in `tools/practice/gen_common.py`, not taken from
Golem.

## The mix

| Decision | Claims | Examples |
|---|---|---|
| pay | 51 | fire, lightning, smoke, explosion, aircraft, riot; hail and wind on the 1–2% wind/hail deductible; rain through a wind-made opening; theft; vandalism and vehicles by non-residents; losses under the deductible; supplements net of a prior payment |
| deny | 29 | plumbing, appliance, freezing and sewer water (not a listed peril); wear, settling; rain with no wind-made opening; flood, surface water, storm surge; power surge; government order; vacancy over 60 days; intentional loss; an occupant's vehicle; a long-term tenant's vandalism; agricultural or industrial smoke |
| pay_in_part | 5 | flood or surge followed by theft; power surge followed by fire |
| need_more_info | 7 | wind opening unconfirmed; leak source unknown; smoke source unknown; who drove; how long the vandal stayed; sudden or gradual |

18 claims go to a senior for one of these reasons:
- the payment is over the $25,000 authority
- a coverage fact is missing
- a Texas prompt-payment deadline was blown (acknowledge, decide or pay)
- it is an intentional-loss denial, which needs the innocent-insured check in I.exclusions.8 and an
  investigations referral

## Running it

```
golem-practice          # summary and every disagreement
golem-practice --all    # one line per claim
```

`tests/test_practice.py` requires every claim to agree. To change or add claims, edit the scenario
files in `tools/practice/` and run `python tools/practice/run_all.py`, which rewrites this folder.

## What the first run found

The first run agreed on 88 of 92 claims. The other four found two engine gaps, and the form backs
both fixes:

1. **Coverage B special limits were not applied.** Golem paid $7,380.67 on a burglary where the form
   caps theft of jewelry and watches at $500 and money at $100 for each loss
   (I.coverage.special-limits-of-liability.1–4). It also paid a home photographer's business
   equipment in full, where the form caps business property at $2,500. The limits are now in the
   form map and the payout applies them.
2. **Intentional-loss denials did not go to a senior.** The exclusion has an exception for an
   insured who took no part in the act, which is a judgement about people, and the file needs a
   special investigations referral. The form map now marks that exclusion `senior`, and escalation
   turns it into a must-decide trigger.
