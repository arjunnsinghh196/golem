"""Partly covered (an excluded cause with a covered loss after it), files that can't be decided yet,
and covered files where a Texas prompt-payment deadline has been blown."""

from gen_common import claim, line, policy

OK = {"sudden": True, "vacant_days": 0, "intentional": False}
ADJ = ["Marcus Hale (licensed adjuster, practice)", "Priya Raman (licensed adjuster, practice)", "Lena Okafor (licensed adjuster, practice)"]
MUST_ESCALATE_FACTS = "Coverage can't be decided until the missing fact is established; firm policy sends undecidable files to a senior."
BLOWN = "A Texas prompt-payment deadline has been blown; the firm's policy is that a senior handles the file and the exposure (Tex. Ins. Code s. 542.060)."


def scenarios():
    out = []

    # --- partly covered ------------------------------------------------------------------------------
    out.append(claim(
        "TX-FLOOD-104", "flood",
        "Family evacuated for a river flood; while the house was empty, looters broke in and took electronics. The flood damage is excluded, the theft is not.",
        loss="2027-09-15", facts={"cause_as_reported": "Flood, then break-in", "cause": "flood", "ensuing": ["theft"], "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(158000, 63000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace forced rear door and frame (theft)", 1100, age=10, life=30),
                  line("personal_property", "Television (stolen)", 900, age=3, life=7),
                  line("personal_property", "Laptop and tablet (stolen)", 1500, age=2, life=5)],
        decision="pay_in_part", ded="all_other",
        clauses=["TFPA HO Section I, Exclusions, 1.b (flood excluded; 'We do cover ensuing loss by the perils of Theft')",
                 "TFPA HO Section I, Perils Insured Against, 8 (Theft)"],
        clause_ids=["I.exclusions.1.b"],
        reasoning="""The flood water damage is excluded "under any and all circumstances" (I.exclusions.1.b) and is not
        estimated here. The same clause gives back "ensuing loss by the perils of Theft". The break-in and
        the stolen items are covered at ACV less the $1,000 all-other-perils deductible. A split
        decision: the letter has to say clearly what is and isn't paid.""",
        traps=["Denying everything because the claim started with a flood.",
               "Paying the flood damage because some of the loss is covered."],
        insured="Lucinda Barrera", address="303 River Oaks Dr, Kingwood, TX 77339", adjuster=ADJ[0],
        fnol="""We had to leave when the river came up. When we got back the water had gone through the downstairs,
        and somebody had kicked in the back door and stolen the TV and the computers.""",
        inspection="""Inspected 20 Sep 2027. Flood line at 18 in throughout the ground floor (not estimated: excluded).
        Rear door kicked in, frame split. TV, laptop and tablet missing; police report HCSO-27-17702 for
        burglary during the evacuation. Occupied before the evacuation.""",
        extra=[("police-report", "HARRIS COUNTY SHERIFF - HCSO-27-17702\n16 Sep 2027. Burglary of a residence evacuated during flooding. Rear door forced. Electronics taken.")]))

    out.append(claim(
        "TX-FLOOD-105", "flood",
        "Storm surge flooded a bay house; while the owners were out, a generator and tools were stolen from the garage.",
        loss="2027-08-31", facts={"cause_as_reported": "Surge, then theft", "cause": "storm_surge", "ensuing": ["theft"], "damaged": ["personal_property"], **OK},
        pol=policy(176000, 70000, wh_pct=2, other=1000),
        estimate=[line("personal_property", "Portable generator (stolen)", 1300, age=1, life=10),
                  line("personal_property", "Power tools (stolen)", 1100, age=4, life=8)],
        decision="pay_in_part", ded="all_other",
        clauses=["TFPA HO Section I, Exclusions, 1.b (storm surge excluded; ensuing theft covered)"],
        clause_ids=["I.exclusions.1.b"],
        reasoning="""Surge damage is excluded, but theft that followed it is given back by 1.b. The stolen generator and
        tools are covered at ACV less the $1,000 all-other-perils deductible, not the 2% windstorm
        deductible: the covered loss is the theft.""",
        traps=["Applying the 2% windstorm deductible because a hurricane was involved."],
        insured="Neil Thibodeaux", address="8 Pelican Pt, Seabrook, TX 77586", adjuster=ADJ[1],
        fnol="""The surge got into the house during the hurricane. When we came back the generator and my tools were
        gone from the garage.""",
        inspection="""Inspected 4 Sep 2027. Surge line at 30 in (excluded, not estimated). Attached garage entered; the
        generator and tools missing (police report SPD-27-0930). No separate wind damage.""",
        extra=[("police-report", "SEABROOK PD - SPD-27-0930\n1 Sep 2027. Theft from an attached garage at an evacuated residence.")]))

    out.append(claim(
        "TX-SURGE-102", "fire",
        "A utility surge burned out the furnace control board and started a fire in the utility closet. The surge damage is excluded, the fire is not.",
        loss="2027-12-03", facts={"cause_as_reported": "Surge, then fire", "cause": "power_surge", "ensuing": ["fire"], "damaged": ["dwelling"], **OK},
        pol=policy(164000, 66000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Rebuild utility closet framing and drywall (fire)", 2200),
                  line("dwelling", "Replace furnace cabinet and ductwork damaged by fire", 2800, age=8, life=20),
                  line("dwelling", "Smoke cleaning, hall and two bedrooms", 1400)],
        decision="pay_in_part", ded="all_other",
        clauses=["TFPA HO Section I, Exclusions, 1.a (electricity other than lightning)",
                 "TFPA HO Section I, Exclusions, 1 ('do not apply to an ensuing loss caused by fire')"],
        clause_ids=["I.exclusions.1.a", "I.exclusions.1"],
        reasoning="""The surge damage to the furnace electronics is excluded by I.exclusions.1.a and is not estimated.
        I.exclusions.1 says these exclusions "do not apply to an ensuing loss caused by fire", so the fire
        damage is covered at ACV less $1,000.""",
        traps=["Denying the fire because it began with an excluded surge."],
        insured="Myrna Castellano", address="2900 Belmont St, Bryan, TX 77802", adjuster=ADJ[2],
        fnol="""The power spiked, the furnace made a popping noise and then there was fire in the closet.""",
        inspection="""Inspected 6 Dec 2027. Utility confirms a surge with no lightning. Furnace control board burned
        (surge, excluded, not estimated); the fire that followed charred the closet framing and the furnace
        cabinet and ducts, with smoke in the hall and bedrooms. Occupied.""",
        extra=[("utility-letter", "ELECTRIC UTILITY - INCIDENT CONFIRMATION\n3 Dec 2027, 07:41. Voltage surge on the feeder after a vehicle struck a pole. Weather clear.")]))

    out.append(claim(
        "TX-SURGE-103", "fire",
        "Surge from a downed line overloaded a power strip, which caught fire and burned a home office.",
        loss="2027-06-28", facts={"cause_as_reported": "Surge, then fire", "cause": "power_surge", "ensuing": ["fire"], "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(149000, 60000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace office flooring and drywall (fire)", 2600),
                  line("personal_property", "Desk, chair and bookcase (fire)", 1100, age=5, life=15)],
        decision="pay_in_part", ded="all_other",
        clauses=["TFPA HO Section I, Exclusions, 1.a and 1 (ensuing fire not excluded)"],
        clause_ids=["I.exclusions.1.a", "I.exclusions.1"],
        reasoning="""The electronics fried by the surge itself are excluded (I.exclusions.1.a). The fire that followed is
        an ensuing fire loss, given back by I.exclusions.1. Pay the fire damage at ACV less $500.""",
        insured="Terrence Doyle", address="44 Cypress Pt, Lake Jackson, TX 77566", adjuster=ADJ[0],
        fnol="""A power line came down in the street and the power strip under my desk caught fire.""",
        inspection="""Inspected 1 Jul 2027. Utility confirms a surge from a downed line. Computer and monitor dead from
        the surge (excluded, not estimated). Power strip ignited; office floor, wall and furniture burned.
        Occupied.""",
    ))

    out.append(claim(
        "TX-FLOOD-106", "flood",
        "Street flooding seeped under the doors; days later, with the family staying elsewhere, a bike and a TV were stolen through a broken window.",
        loss="2027-05-20", facts={"cause_as_reported": "Surface water, then theft", "cause": "surface_water", "ensuing": ["theft"], "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(133000, 53000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace broken window (theft entry)", 540, age=20, life=30),
                  line("personal_property", "Television (stolen)", 700, age=4, life=7),
                  line("personal_property", "Bicycle (stolen)", 450, age=2, life=10)],
        decision="pay_in_part", ded="all_other",
        clauses=["TFPA HO Section I, Exclusions, 1.b (surface water excluded; ensuing theft covered)"],
        clause_ids=["I.exclusions.1.b"],
        reasoning="""The surface water damage is excluded by 1.b and not estimated. The theft that followed is given back:
        the broken window and stolen items are paid at ACV less $500.""",
        insured="Graciela Treviño", address="1200 Calle Nueva, Brownsville, TX 78520", adjuster=ADJ[1],
        fnol="""The street flooded and water came under the doors. We stayed at my sister's, and while we were gone
        someone broke a window and took the TV and my son's bike.""",
        inspection="""Inspected 26 May 2027. Surface water line 3 in on the ground floor (excluded). Rear window broken;
        TV and bike missing (police report BPD-27-4410).""",
        extra=[("police-report", "BROWNSVILLE PD - BPD-27-4410\n22 May 2027. Burglary through a rear window while the residents were away after street flooding.")]))

    # --- can't decide yet ----------------------------------------------------------------------------
    def info(cid, peril, summary, *, loss, facts, clause_ids, clauses, reasoning, missing, insured, address, fnol, inspection, n, extra=None, traps=None):
        return claim(cid, peril, summary, loss=loss, facts=facts, pol=policy(150000, 60000),
                     decision="need_more_info", escalate=True, escalate_reason=MUST_ESCALATE_FACTS,
                     clauses=clauses, clause_ids=clause_ids, reasoning=reasoning, missing=missing, traps=traps,
                     confidence="medium", insured=insured, address=address, adjuster=ADJ[n % 3],
                     fnol=fnol, inspection=inspection, extra=extra)

    out.append(info(
        "TX-RAIN-104", "rain",
        "Ceiling leak after a windy storm, but the roof is too steep to walk and the inspector couldn't confirm a wind-made opening.",
        loss="2027-04-09", n=0, facts={"cause_as_reported": "Leak after storm", "cause": "rain", "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 3.b"], clause_ids=["I.perils.3.b"],
        reasoning="""Whether this is covered turns entirely on 3.b: did "the direct force of wind or hail" make an opening
        the rain came through? The inspector couldn't get on the 12/12 roof. Don't decide either way. Send
        a roofer with a lift or a drone survey, then walk it again.""",
        missing=["Drone or lift inspection of the roof showing whether there is a fresh wind-made opening"],
        traps=["Paying or denying before anyone has seen the roof."],
        insured="Clara Hutchins", address="17 Chimney Rock Rd, Wimberley, TX 78676",
        fnol="""After the storm on Friday water started dripping from the upstairs ceiling.""",
        inspection="""Inspected 12 Apr 2027. Ceiling stain about 3 ft across in the upstairs bedroom, fresh. Roof pitch
        12/12, so it could not be walked safely; binocular view inconclusive. Storm gusts 59 mph. Occupied.""",
        extra=[("weather-report", "NATIONAL WEATHER SERVICE - STORM DATA SUMMARY\nDate: 9 Apr 2027. Maximum measured wind gust: 59 mph.")]))

    out.append(info(
        "TX-RAIN-105", "rain",
        "A roofer tarped the roof before the inspection, and the policyholder's photos are too blurry to show whether the opening was wind-made.",
        loss="2027-05-11", n=1, facts={"cause_as_reported": "Roof leak", "cause": "rain", "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 3.b"], clause_ids=["I.perils.3.b"],
        reasoning="""Same 3.b question: wind-made opening or not? The tarp hides the area and the photos are unusable.
        Ask the roofer for their photos and a statement of what they saw, and re-inspect with the tarp
        lifted.""",
        missing=["Roofer's photos and statement from before the tarp", "Re-inspection with the tarp removed"],
        insured="Martin Ostrowski", address="905 Wren Dr, Belton, TX 76513",
        fnol="""Water came in during the storm. A roofer put a tarp on the next morning.""",
        inspection="""Inspected 14 May 2027. Blue tarp over an area of the rear slope; insured declined to have it lifted
        in the rain. Interior ceiling stain below it. Policyholder photos are dark and out of focus.
        Occupied.""",
    ))

    out.append(info(
        "TX-WATER-106", "water",
        "Water stains on a bedroom ceiling and wall; it isn't yet known whether the water came from the roof or from a plumbing line in the attic.",
        loss="2027-03-08", n=2, facts={"cause_as_reported": "Water stains, cause unknown", "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against (the cause decides coverage)"], clause_ids=[],
        reasoning="""On this named-perils form the cause decides everything. Rain through a wind-made opening would be
        covered; a leak from the attic water line would not. Until a plumber pressure-tests the attic line
        and someone inspects the roof above the stain, coverage can't be decided.""",
        missing=["Plumber's pressure test of the attic supply line", "Roof inspection above the stain"],
        traps=["Guessing the cause from where the stain is."],
        insured="Yvette Morales", address="2415 Bluebird Ln, Mesquite, TX 75149",
        fnol="""There are water stains on the ceiling and down the wall in the back bedroom. We don't know where it's
        coming from.""",
        inspection="""Inspected 11 Mar 2027. Stain on the ceiling and down the wall. An attic water line to the
        evaporative cooler runs directly above; the roof above has some lifted shingles. Neither source
        confirmed. Occupied.""",
    ))

    out.append(info(
        "TX-SMOKE-105", "smoke",
        "Soot film inside the house after a nearby fire, but it's unclear whether the smoke came from a neighbor's shed fire or the industrial plant across the road.",
        loss="2027-10-20", n=0, facts={"cause_as_reported": "Soot inside house", "cause": "smoke", "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 2"], clause_ids=["I.perils.2"],
        reasoning="""Smoke from a neighbor's shed fire would be covered; smoke "from industrial ... operations" would not.
        Both happened the same evening. Get the fire department report and the plant's incident log, and
        test the soot if needed.""",
        missing=["Fire department report on the shed fire", "The plant's emission or flaring log for 20 Oct", "Soot analysis if still unclear"],
        insured="Ignacio Benavides", address="1801 Industrial Blvd, Deer Park, TX 77536",
        fnol="""There's black soot on the walls and the ceiling fans. Something was burning that night.""",
        inspection="""Inspected 23 Oct 2027. Light soot film throughout. A neighbor's shed burned 150 ft away on 20 Oct,
        and the chemical plant across the road reported a flaring event the same evening. Source not
        determined. Occupied.""",
    ))

    out.append(info(
        "TX-VEHICLE-106", "vehicle",
        "A car hit the garage during a family gathering; it isn't settled whether the driver was the insured's adult son, who lives there, or a visiting cousin.",
        loss="2027-11-26", n=1, facts={"cause_as_reported": "Car hit garage", "cause": "vehicle", "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 5"], clause_ids=["I.perils.5"],
        reasoning="""The Aircraft and Vehicles peril excludes a vehicle "owned or operated by an occupant". If the son
        (an occupant) drove it, it's not covered; if the visiting cousin did, it is. Take recorded
        statements from both and get the vehicle registration.""",
        missing=["Recorded statements from the son and the cousin", "Registration of the vehicle involved"],
        insured="Delbert Shipley", address="320 Pecan Grove Rd, Gatesville, TX 76528",
        fnol="""During Thanksgiving somebody backed into the garage door. My son and my nephew both say it was the
        other one.""",
        inspection="""Inspected 29 Nov 2027. Garage door and jamb damaged; paint transfer matches a silver sedan. Two
        silver sedans were at the house: one belongs to the insured's son, who lives there, one to a
        visiting nephew.""",
    ))

    out.append(info(
        "TX-VANDAL-105", "vandalism",
        "Walls kicked in and doors broken; the policyholder suspects a roommate who has been staying 'a few weeks'. How long he stayed decides coverage.",
        loss="2027-07-17", n=2, facts={"cause_as_reported": "House damaged", "cause": "vandalism", "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 6"], clause_ids=["I.perils.6"],
        reasoning="""Vandalism isn't covered if done by someone "regularly staying at the residence premises for a period
        in excess of thirty consecutive days". Whether the roommate did it, and how long he had been
        staying, are both open. Get the police report, the roommate's statement and proof of when he moved
        in.""",
        missing=["Police report", "Statement from the roommate", "Proof of when the roommate moved in (texts, mail, payments)"],
        insured="Kendra Lowry", address="611 Elmwood Ave, Waxahachie, TX 75165",
        fnol="""I came home and the walls were kicked in and two doors broken. I think it was the guy who's been
        staying with me, but he says it wasn't him.""",
        inspection="""Inspected 20 Jul 2027. Several holes in drywall and two broken interior doors. A friend of the
        insured has been staying in the spare room; the insured says "about a month", the friend says
        "two or three weeks". No police report yet.""",
    ))

    out.append(info(
        "TX-RAIN-106", "rain",
        "Leak found on returning from a six-week trip; a shingle is torn, but nobody knows when it happened or whether it was one storm.",
        loss="2027-08-10", n=0, facts={"cause_as_reported": "Leak found after trip", "cause": "rain", "wind_opening": True, "damaged": ["dwelling"], "vacant_days": 0, "intentional": False},
        clauses=["TFPA HO Definitions, 13 (sudden and accidental)", "TFPA HO Section I, Perils Insured Against, 3"],
        clause_ids=["DEF.13"],
        reasoning="""There is a wind-torn shingle, but the policyholders were away six weeks and the ceiling shows repeated
        wetting. If one storm tore the shingle and caused this, it's covered. If it has been leaking slowly
        through a gap for weeks, it may not be "sudden and accidental". Pull storm data for the six weeks
        and ask a neighbor when the shingle was last seen intact.""",
        missing=["Storm data for 28 Jun - 10 Aug 2027", "Neighbor or HOA photos dating the torn shingle"],
        insured="Rachel Dunaway", address="50 Heron Bay, Rockwall, TX 75087",
        fnol="""We got back from six weeks away and the hall ceiling has a big stain and the drywall is soft.""",
        inspection="""Inspected 13 Aug 2027. One shingle torn on the front slope with an opening below. The ceiling stain
        shows several tide lines, suggesting more than one wetting. Owners away 28 Jun to 10 Aug (house
        occupied before and after; not vacant under the policy).""",
    ))

    # --- covered, but a statutory deadline is blown ----------------------------------------------------
    out.append(claim(
        "TX-WIND-107", "wind",
        "Wind damage to the roof; covered, but nobody acknowledged the claim within 15 days of notice.",
        loss="2027-02-28", facts={"cause_as_reported": "Wind damage", "cause": "wind", "damaged": ["dwelling"], **OK},
        pol=policy(145000, 58000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace shingles, west slope, 8 squares", 4800, age=6, life=25)],
        events={"notice_received": "2027-03-01", "_as_of": "2027-03-22"},
        decision="pay", ded="wind_hail", escalate=True, escalate_reason=BLOWN,
        clauses=["TFPA HO Section I, Perils Insured Against, 3", "Tex. Ins. Code s. 542.055(a) (acknowledge within 15 days)"],
        clause_ids=["I.perils.3"],
        reasoning="""Wind damage, covered (Clause 1, 1% of $145,000 is $1,450; pay ACV less $1,450). But notice came in on
        1 Mar and the 15-day acknowledgement under s. 542.055(a) was due 16 Mar. As of 22 Mar it hasn't
        been sent. The coverage call is easy; the blown deadline goes to a senior.""",
        traps=["Fixing the coverage and ignoring the missed acknowledgement."],
        insured="Wilbur Grant", address="1919 Redbird Ln, Burleson, TX 76028", adjuster=ADJ[2],
        fnol="""High winds took shingles off the west side of the roof.""",
        inspection="""Inspected 18 Mar 2027. Creased and missing shingles on the west slope (about 6 years old); fresh
        damage. Note: no acknowledgement letter found in the file. Occupied.""",
        extra=[("weather-report", "NATIONAL WEATHER SERVICE - STORM DATA SUMMARY\nDate: 28 Feb 2027. Maximum measured wind gust: 67 mph.")]))

    out.append(claim(
        "TX-HAIL-107", "hail",
        "Hail damage to the roof; covered, but the acknowledgement went out 21 days after notice.",
        loss="2027-04-04", facts={"cause_as_reported": "Hail", "cause": "hail", "damaged": ["dwelling"], **OK},
        pol=policy(172000, 69000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace shingle roof, 20 squares", 12000, age=9, life=30)],
        events={"notice_received": "2027-04-05", "acknowledged": "2027-04-26", "_as_of": "2027-04-30"},
        decision="pay", ded="wind_hail", escalate=True, escalate_reason=BLOWN,
        clauses=["TFPA HO Section I, Perils Insured Against, 3", "Tex. Ins. Code s. 542.055(a)"],
        clause_ids=["I.perils.3"],
        reasoning="""Covered hail loss, paid at ACV less the 1% Clause 1 deductible ($1,720). The acknowledgement was
        sent on 26 Apr, 21 days after notice, so the 15-day deadline in s. 542.055(a) (due 20 Apr) was
        missed. Escalate for the deadline, not the coverage.""",
        insured="Shirley Novak", address="610 Thistle Ct, Weatherford, TX 76086", adjuster=ADJ[0],
        fnol="""Hail damaged our roof in the storm on Sunday.""",
        inspection="""Inspected 28 Apr 2027. Hail fractures on all slopes (roof about 9 years old). Occupied.""",
        extra=[("weather-report", "NATIONAL WEATHER SERVICE - STORM DATA SUMMARY\nDate: 4 Apr 2027. Hail 1.5 in reported 0.3 mi from the property.")]))

    out.append(claim(
        "TX-FIRE-113", "fire",
        "Kitchen fire, covered; all requested items came in on 3 May, and no accept/reject decision had been sent four weeks later.",
        loss="2027-04-18", facts={"cause_as_reported": "Kitchen fire", "cause": "fire", "damaged": ["dwelling"], **OK},
        pol=policy(158000, 63000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace kitchen cabinets and countertop, 14 LF", 8200, age=12, life=25),
                  line("dwelling", "Ceiling and walls, smoke sealing and paint", 2100)],
        events={"notice_received": "2027-04-19", "acknowledged": "2027-04-22", "all_items_received": "2027-05-03", "_as_of": "2027-06-01"},
        decision="pay", ded="all_other", escalate=True, escalate_reason=BLOWN,
        clauses=["TFPA HO Section I, Perils Insured Against, 1", "Tex. Ins. Code s. 542.056(a) (accept or reject within 15 business days)"],
        clause_ids=["I.perils.1"],
        reasoning="""Covered fire (pay ACV less $1,000). But s. 542.056(a) requires written acceptance or rejection within
        15 business days of receiving all items: items in 3 May, so due 24 May. As of 1 Jun nothing has
        gone out; the decision is overdue. Escalate, and get the acceptance out today.""",
        insured="Lamar Hutchinson", address="88 Pinewood Dr, Nacogdoches, TX 75965", adjuster=ADJ[1],
        fnol="""A pan fire burned the kitchen cabinets.""",
        inspection="""Inspected 24 Apr 2027. Cabinets (about 12 years old) and countertop burned; smoke on walls and
        ceiling. All requested documents received 3 May. Occupied; accidental.""",
    ))

    out.append(claim(
        "TX-THEFT-106", "theft",
        "Burglary, covered; the decision letter went out 30 days after the last document came in.",
        loss="2027-01-20", facts={"cause_as_reported": "Burglary", "cause": "theft", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(139000, 56000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace front door lockset and strike plate", 320),
                  line("personal_property", "Laptop", 1200, age=1, life=5),
                  line("personal_property", "Gaming PC and monitor", 2200, age=2, life=6)],
        events={"notice_received": "2027-01-21", "acknowledged": "2027-01-25", "all_items_received": "2027-02-01",
                "decision_sent": "2027-03-03", "_as_of": "2027-03-08"},
        decision="pay", ded="all_other", escalate=True, escalate_reason=BLOWN,
        clauses=["TFPA HO Section I, Perils Insured Against, 8", "Tex. Ins. Code s. 542.056(a)"],
        clause_ids=["I.perils.8"],
        reasoning="""Covered theft (pay ACV less $500). All items came in on 1 Feb. Fifteen business days, skipping
        Presidents' Day (15 Feb), puts the decision due on 22 Feb. It was sent on 3 Mar: missed. Escalate.""",
        insured="Daniela Cortez", address="4100 Ranch Rd, Cedar Hill, TX 75104", adjuster=ADJ[2],
        fnol="""Someone kicked the front door and took my laptop and my son's gaming computer.""",
        inspection="""Inspected 27 Jan 2027. Front door strike torn out. Laptop and gaming PC missing; police report
        CHPD-27-0219. Occupied.""",
        extra=[("police-report", "CEDAR HILL PD - CHPD-27-0219\n20 Jan 2027. Burglary of a residence; front door forced.")]))

    out.append(claim(
        "TX-SMOKE-106", "smoke",
        "Puff-back smoke damage, accepted; the payment went out two weeks after the acceptance notice.",
        loss="2027-05-12", facts={"cause_as_reported": "Furnace puff-back", "cause": "smoke", "smoke_industrial": False, "damaged": ["dwelling"], **OK},
        pol=policy(151000, 60000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Clean and seal soot, all rooms", 3600), line("dwelling", "Duct cleaning", 550)],
        events={"notice_received": "2027-05-13", "acknowledged": "2027-05-17", "acceptance_notice_sent": "2027-06-01",
                "paid": "2027-06-15", "_as_of": "2027-06-16"},
        decision="pay", ded="all_other", escalate=True, escalate_reason=BLOWN,
        clauses=["TFPA HO Section I, Perils Insured Against, 2", "Tex. Ins. Code s. 542.057(a) (pay within 5 business days of acceptance)"],
        clause_ids=["I.perils.2"],
        reasoning="""Covered smoke loss (pay ACV less $1,000). Under s. 542.057(a) payment was due 5 business days after
        the 1 Jun acceptance, on 8 Jun; it went out on 15 Jun, so the deadline was missed and penalty
        interest may be owed (s. 542.060). Escalate.""",
        insured="Gordon Ashby", address="27 Sunrise Ter, Pampa, TX 79065", adjuster=ADJ[0],
        fnol="""The furnace puffed soot all over the house when it started up.""",
        inspection="""Inspected 20 May 2027. Puff-back soot on walls, ceilings and in the ducts. Occupied.""",
    ))

    return out
