"""Denials: not a listed peril, a peril's own carve-out, or an exclusion. No payment, no estimate."""

from gen_common import claim, policy

OK = {"vacant_days": 0, "intentional": False}
NAMED = "TFPA HO Section I, Perils Insured Against (named perils: only the eight listed perils are covered)"
ADJ = ["Marcus Hale (licensed adjuster, practice)", "Priya Raman (licensed adjuster, practice)", "Lena Okafor (licensed adjuster, practice)"]


def deny(cid, peril, summary, *, loss, facts, clause_ids, clauses, reasoning, insured, address, fnol, inspection,
         traps=None, extra=None, escalate=False, escalate_reason=None, pol=None, n=0, **kw):
    return claim(cid, peril, summary, loss=loss, facts=facts, pol=pol or policy(150000, 60000),
                 decision="deny", clauses=clauses, clause_ids=clause_ids, reasoning=reasoning,
                 traps=traps, escalate=escalate, escalate_reason=escalate_reason,
                 insured=insured, address=address, adjuster=ADJ[n % 3], fnol=fnol, inspection=inspection,
                 extra=extra, **kw)


def scenarios():
    out = []

    # --- water the TFPA form does not cover ---------------------------------------------------
    out.append(deny(
        "TX-WATER-101", "water",
        "Supply line under the kitchen sink burst while the family was out; water across the kitchen and dining room.",
        loss="2027-01-09", n=0,
        facts={"cause_as_reported": "Burst supply line", "cause": "plumbing_leak", "sudden": True, "damaged": ["dwelling", "personal_property"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Perils Insured Against, 4.a and 4.c (water from plumbing named only to leave it out of Explosion)"],
        clause_ids=["I.perils"],
        reasoning="""The TFPA policy is named-perils: it covers only loss "caused by a peril listed below". Water from a
        plumbing system is not one of the eight listed perils; the form mentions it only in 4.a and 4.c,
        to say Explosion does not cover it. The loss is sudden and real, but not covered. Deny, citing
        the named-perils insuring agreement.""",
        traps=["Paying because 'a burst pipe is always covered': that's true of most open-perils policies, not this one."],
        insured="Carl Mabry", address="2204 Pinehurst Dr, Nacogdoches, TX 75961",
        fnol="""We came home and there was an inch of water in the kitchen. The hose under the sink split.""",
        inspection="""Inspected 12 Jan 2027. Braided supply line to the kitchen faucet ruptured. Water damage to the
        kitchen and dining room flooring, lower cabinets and baseboards. No storm, fire or other listed
        peril involved. Occupied.""",
        extra=[("plumber-invoice", "PLUMBER INVOICE - replaced ruptured braided supply line, kitchen sink. 9 Jan 2027. $185.")]))

    out.append(deny(
        "TX-WATER-102", "water",
        "Slab leak under the master bath found after weeks of rising water bills; flooring and baseboards damaged.",
        loss="2027-02-15", n=1,
        facts={"cause_as_reported": "Slab leak", "cause": "plumbing_leak", "sudden": False, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Definitions, 13 (sudden and accidental)"],
        clause_ids=["I.perils"],
        reasoning="""Water from a leaking pipe under the slab is not a listed peril. It also ran for weeks, so it is not
        "an abrupt, fortuitous event" either. Deny under the named-perils insuring agreement.""",
        insured="Evelyn Strand", address="118 Laurel Oak Dr, The Woodlands, TX 77380",
        fnol="""Our water bill doubled and then the floor in the bathroom got warm and wet. A plumber found a leak
        under the slab.""",
        inspection="""Inspected 18 Feb 2027. Leak detection located a pinhole leak in the hot-water line under the slab.
        Water wicking into the bathroom and bedroom flooring for an estimated 4-6 weeks (water bills
        attached). No listed peril involved. Occupied.""",
        extra=[("leak-detection-report", "LEAK DETECTION REPORT - pinhole leak, hot water supply under slab, master bath. Duration estimated 4-6 weeks from usage records.")]))

    out.append(deny(
        "TX-WATER-103", "water",
        "Water heater tank rusted through and flooded the hall closet and adjoining bedroom carpet.",
        loss="2027-03-03", n=2,
        facts={"cause_as_reported": "Water heater leaked", "cause": "appliance_leak", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Perils Insured Against, 4.c"],
        clause_ids=["I.perils", "I.perils.4.c"],
        reasoning="""Water discharging from a household appliance (the water heater) is not a listed peril; the form
        names it in 4.c only to exclude it from Explosion. Deny.""",
        insured="Tommy Hargrove", address="909 Dogwood Ln, Marshall, TX 75670",
        fnol="""The water heater in the hall closet started leaking and soaked the carpet in the bedroom next to it.""",
        inspection="""Inspected 6 Mar 2027. Tank rusted through at the base (unit 13 years old). Carpet and pad
        saturated in the adjoining bedroom; closet floor damaged. Occupied.""",
    ))

    out.append(deny(
        "TX-WATER-104", "water",
        "Dishwasher supply hose failed overnight; water under the cabinets and across the kitchen floor.",
        loss="2027-04-11", n=0,
        facts={"cause_as_reported": "Dishwasher leaked", "cause": "appliance_leak", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Perils Insured Against, 4.c"],
        clause_ids=["I.perils", "I.perils.4.c"],
        reasoning="""A sudden appliance leak, but not one of the listed perils. Deny under the named-perils insuring
        agreement (see 4.c).""",
        insured="Mei-Ling Chou", address="4412 Bluestem Way, Austin, TX 78748",
        fnol="""The dishwasher hose came off and the kitchen flooded overnight.""",
        inspection="""Inspected 13 Apr 2027. Dishwasher inlet hose separated at the valve. Laminate flooring swollen,
        cabinet toe kicks damaged. Occupied.""",
    ))

    out.append(deny(
        "TX-WATER-105", "water",
        "Washing machine drain hose popped out of the standpipe during a cycle; laundry and hallway flooring soaked.",
        loss="2027-05-30", n=1,
        facts={"cause_as_reported": "Washer overflowed", "cause": "appliance_leak", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED], clause_ids=["I.perils"],
        reasoning="""Overflow of water from a household appliance is not a listed peril. Deny.""",
        insured="Beverly Odom", address="77 Hickory Hill, Jasper, TX 75951",
        fnol="""The washer drain hose came out of the pipe and pumped water all over the laundry room and hall.""",
        inspection="""Inspected 2 Jun 2027. Drain hose found out of the standpipe; flooring in the laundry and hallway
        damaged. Occupied.""",
    ))

    out.append(deny(
        "TX-FREEZE-101", "water",
        "Pipes froze and split in the exterior wall during a hard freeze; water damaged the bathroom and bedroom.",
        loss="2027-01-18", n=2,
        facts={"cause_as_reported": "Frozen pipe burst", "cause": "freezing", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Perils Insured Against, 4.b"],
        clause_ids=["I.perils", "I.perils.4.b"],
        reasoning="""Freezing of plumbing is not a listed peril. The form names it in 4.b only to keep it out of
        Explosion. Deny.""",
        traps=["Treating the winter storm as 'windstorm': the damage is from freezing pipes, not wind."],
        insured="Gary Lindqvist", address="503 Aspen Ct, Amarillo, TX 79109",
        fnol="""During the freeze the pipe in the bathroom wall burst. Water ran into the bedroom.""",
        inspection="""Inspected 21 Jan 2027. Copper supply line split in the exterior bathroom wall; classic freeze
        split. Overnight low 9 F. Drywall, insulation and flooring water-damaged. No wind or roof
        damage. Occupied.""",
    ))

    out.append(deny(
        "TX-FREEZE-102", "water",
        "Frozen line to the ice maker split behind the refrigerator during a winter storm.",
        loss="2027-01-19", n=0,
        facts={"cause_as_reported": "Ice maker line froze", "cause": "freezing", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Perils Insured Against, 4.b"],
        clause_ids=["I.perils", "I.perils.4.b"],
        reasoning="""Freezing of a household appliance's water line is not a listed peril (named in 4.b only to be
        excluded from Explosion). Deny.""",
        insured="Rita Valdez", address="1610 Ocotillo Dr, San Angelo, TX 76904",
        fnol="""The water line to the fridge froze and split when the power went out in the storm.""",
        inspection="""Inspected 22 Jan 2027. Plastic ice maker line split behind the refrigerator; power outage of 30
        hours during the freeze. Kitchen flooring damaged. Occupied.""",
    ))

    out.append(deny(
        "TX-SEWER-101", "water",
        "City sewer main backed up through the downstairs shower and toilet during heavy rain.",
        loss="2027-05-10", n=1,
        facts={"cause_as_reported": "Sewer backup", "cause": "sewer_backup", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Perils Insured Against, 4.c"],
        clause_ids=["I.perils", "I.perils.4.c"],
        reasoning="""Sewage backing up through the drains is not a listed peril, and it isn't rain through a wind-made
        opening either. Deny.""",
        insured="Leroy Banks", address="2716 Bayou Bend, Houston, TX 77016",
        fnol="""Sewage came up through the shower and toilet downstairs during the big rain.""",
        inspection="""Inspected 13 May 2027. Backflow from the municipal main through the lowest fixtures; sewage on the
        bathroom and hall floors. City confirms main surcharge. No roof or wall opening. Occupied.""",
    ))

    out.append(deny(
        "TX-SEWER-102", "water",
        "Tree roots blocked the private sewer line and waste water backed up into the laundry room.",
        loss="2027-07-22", n=2,
        facts={"cause_as_reported": "Drain backed up", "cause": "sewer_backup", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED], clause_ids=["I.perils"],
        reasoning="""Sewer backup is not a listed peril. Deny.""",
        insured="Alma Rocha", address="390 Mission Rd, Edinburg, TX 78539",
        fnol="""The drain backed up into the laundry room. The plumber says roots are in the line.""",
        inspection="""Inspected 25 Jul 2027. Camera inspection shows root intrusion in the clay sewer lateral.
        Waste water on the laundry room floor. Occupied.""",
    ))

    # --- wear, settling -----------------------------------------------------------------------------
    out.append(deny(
        "TX-ROOF-101", "wind",
        "Policyholder reports storm damage, but the roof is 26 years old with curled, brittle shingles and no fresh damage.",
        loss="2027-04-21", n=0,
        facts={"cause_as_reported": "Storm damage to roof", "cause": "roof_wear", "sudden": False, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Definitions, 13"], clause_ids=["I.perils", "DEF.13"],
        reasoning="""The policyholder says "storm", but the inspection found no wind or hail damage: the shingles are
        curled and brittle from age, with no creases, tears or hits. Wear is not a listed peril and is
        not "an abrupt, fortuitous event". Deny. The weather report shows only 34 mph gusts.""",
        traps=["Accepting the policyholder's 'storm' label without checking the roof and the weather data."],
        insured="Herbert Collier", address="1205 Bois d'Arc St, Corsicana, TX 75110",
        fnol="""The storm last week damaged our roof and now it leaks in the den.""",
        inspection="""Inspected 24 Apr 2027. Roof covering about 26 years old: shingles curled and cupped, widespread
        granule loss, cracked brittle tabs, exposed nail heads rusted. No creased or torn tabs, no hail
        hits, no fresh debris. Den ceiling stain shows tide lines from repeated wetting. Occupied.""",
        extra=[("weather-report", "NATIONAL WEATHER SERVICE - STORM DATA SUMMARY\nDate: 18-21 Apr 2027. Maximum measured wind gust: 34 mph. No hail reports.")]))

    out.append(deny(
        "TX-ROOF-102", "other",
        "Leak around the chimney: the flashing is rusted through and the sealant failed years ago.",
        loss="2027-02-26", n=1,
        facts={"cause_as_reported": "Roof leak", "cause": "roof_wear", "sudden": False, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Definitions, 13"], clause_ids=["I.perils", "DEF.13"],
        reasoning="""Deterioration of flashing and sealant is wear, not a listed peril and not sudden and accidental.
        Deny.""",
        insured="Doris Gentry", address="88 Lakeview Dr, Granbury, TX 76048",
        fnol="""Water is coming in around the chimney when it rains.""",
        inspection="""Inspected 1 Mar 2027. Step flashing rusted through, counter-flashing sealant dried and separated.
        Rot in the decking around the chimney indicates long-term leakage. No storm damage. Occupied.""",
    ))

    out.append(deny(
        "TX-ROOF-103", "rain",
        "Rain leaked through an old roof with missing shingles that the inspector dates to well before the claimed storm.",
        loss="2027-06-07", n=2,
        facts={"cause_as_reported": "Rain leak", "cause": "rain", "wind_opening": False, "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 3.b"], clause_ids=["I.perils.3", "I.perils.3.b"],
        reasoning="""Rain is covered only if "the direct force of wind or hail makes an opening" and the rain comes in
        through it. The openings here are weathered gaps from long-missing shingles: the exposed decking
        is grey and weathered, not fresh. Wind did not make them in this storm. Deny under 3.b.""",
        traps=["Paying because it rained hard: the opening has to be made by wind or hail."],
        insured="Wendell Shaw", address="2402 Caddo St, Greenville, TX 75401",
        fnol="""It rained really hard and water came through the ceiling in two places.""",
        inspection="""Inspected 10 Jun 2027. Six missing shingles on the rear slope; exposed decking is grey,
        weathered and has moss in the seams, so the shingles have been gone for months. No fresh tears.
        Weather report shows heavy rain but gusts only 29 mph. Occupied.""",
        extra=[("weather-report", "NATIONAL WEATHER SERVICE - STORM DATA SUMMARY\nDate: 7 Jun 2027. Rainfall 3.1 in. Maximum measured wind gust: 29 mph.")]))

    out.append(deny(
        "TX-ROOF-104", "rain",
        "Rain blew in through a window the policyholder had left open during a storm.",
        loss="2027-08-02", n=0,
        facts={"cause_as_reported": "Rain came in window", "cause": "rain", "wind_opening": False, "sudden": True, "damaged": ["dwelling", "personal_property"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 3.b"], clause_ids=["I.perils.3", "I.perils.3.b"],
        reasoning="""The rain came in through an open window, not an opening made by "the direct force of wind or
        hail". 3.b excludes rain "whether or not driven by wind" unless wind or hail made the opening.
        Deny.""",
        insured="Kayla Henson", address="315 Magnolia St, Victoria, TX 77901",
        fnol="""I left the bedroom window open and a storm came through. The carpet and the wall are soaked.""",
        inspection="""Inspected 5 Aug 2027. Window undamaged, found open. Carpet and wall below saturated. No damage to
        the roof or walls. Occupied.""",
    ))

    out.append(deny(
        "TX-SETTLE-101", "other",
        "Diagonal cracks in the brick and sticking doors; an engineer attributes them to foundation settlement over years.",
        loss="2027-03-15", n=1,
        facts={"cause_as_reported": "Cracks in walls", "cause": "foundation_settling", "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Definitions, 13"], clause_ids=["I.perils", "DEF.13"],
        reasoning="""Settlement of the foundation is gradual. It is not a listed peril and not sudden and accidental.
        Deny.""",
        insured="Lorraine Pace", address="1001 Clay Ridge Rd, Mansfield, TX 76063",
        fnol="""Big cracks have appeared in the brick and the inside walls, and the doors won't close.""",
        inspection="""Inspected 18 Mar 2027. Stair-step cracks in brick veneer, drywall cracks at door corners, doors
        out of square. Engineer's report: differential settlement of the slab from expansive clay soils
        over several years. Occupied.""",
        extra=[("engineer-report", "STRUCTURAL ENGINEER'S LETTER - Observed differential movement of 1.8 in across the slab, consistent with long-term settlement in expansive clay. No sudden event identified.")]))

    out.append(deny(
        "TX-SETTLE-102", "other",
        "Driveway-side wall pulling away from the house; cracks have grown slowly over two years.",
        loss="2027-09-20", n=2,
        facts={"cause_as_reported": "Wall separating", "cause": "foundation_settling", "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Definitions, 13"], clause_ids=["I.perils", "DEF.13"],
        reasoning="""Slow movement over two years is settling: not a listed peril, not sudden and accidental. Deny.""",
        insured="Francisco Ibarra", address="57 Arroyo Seco, Seguin, TX 78155",
        fnol="""The side wall is separating from the house and the crack keeps getting bigger.""",
        inspection="""Inspected 23 Sep 2027. Gap of about 3/4 in between the side wall and the main structure; photos
        from 2025 show the same crack at 1/4 in. Settlement of the slab edge. Occupied.""",
    ))

    # --- flood and surface water -------------------------------------------------------------------
    out.append(deny(
        "TX-FLOOD-101", "flood",
        "Creek overflowed after a tropical storm and put two feet of water in the house.",
        loss="2027-09-14", n=0,
        facts={"cause_as_reported": "Flood", "cause": "flood", "sudden": True, "damaged": ["dwelling", "personal_property"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Exclusions, 1.b (flood, surface water, overflow of streams)"],
        clause_ids=["I.perils", "I.exclusions.1.b"],
        reasoning="""Flood is not a listed peril, and I.exclusions.1.b excludes "under any and all circumstances" loss
        from flood and "overflow of streams or other bodies of water". Nothing followed it that the clause
        gives back (no theft). Deny, and refer the policyholder to any NFIP flood policy.""",
        insured="Glenda Moreau", address="14 Creekside Ln, Dickinson, TX 77539",
        fnol="""The creek behind the house came up and we had two feet of water inside.""",
        inspection="""Inspected 18 Sep 2027. Flood line at 24 in on interior walls throughout; silt deposits. Creek
        overflow confirmed by the county. No wind damage to the roof or walls. Occupied.""",
    ))

    out.append(deny(
        "TX-FLOOD-102", "flood",
        "Heavy rain ran off the street and flowed in under the front door.",
        loss="2027-06-24", n=1,
        facts={"cause_as_reported": "Water came in under door", "cause": "surface_water", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Exclusions, 1.b (surface water)"],
        clause_ids=["I.perils", "I.exclusions.1.b"],
        reasoning="""Rain running across the ground and in under the door is surface water: not a listed peril and
        excluded by I.exclusions.1.b. Deny.""",
        traps=["Treating it as rain damage under Windstorm: the water came in at ground level, not through a wind-made opening."],
        insured="Javier Ruelas", address="811 Fresno St, Mission, TX 78572",
        fnol="""The street flooded and water came in under the front door into the living room.""",
        inspection="""Inspected 27 Jun 2027. Water line 2 in on baseboards near the front door; mud tracking from the
        street. Roof intact. Occupied.""",
    ))

    out.append(deny(
        "TX-FLOOD-103", "flood",
        "Hurricane storm surge pushed seawater into the ground floor of a bayfront house.",
        loss="2027-08-30", n=2,
        facts={"cause_as_reported": "Storm surge", "cause": "storm_surge", "sudden": True, "damaged": ["dwelling", "personal_property"], **OK},
        clauses=[NAMED, "TFPA HO Section I, Exclusions, 1.b (storm surge, waves, tidal water)"],
        clause_ids=["I.perils", "I.exclusions.1.b"],
        reasoning="""Storm surge is excluded "under any and all circumstances", whether driven by wind or not. The
        house had no separate wind damage. Deny; refer to the flood carrier.""",
        traps=["Paying under Windstorm because a hurricane caused the surge: 1.b excludes surge 'whether driven by wind or not'."],
        insured="Clifford Arceneaux", address="3 Bayshore Dr, Port Lavaca, TX 77979",
        fnol="""The hurricane surge came up into the downstairs. Everything on the ground floor is ruined.""",
        inspection="""Inspected 5 Sep 2027. Saltwater line at 38 in on the ground floor; debris line on the exterior.
        Roof, windows and upper walls intact, with no wind damage. Occupied.""",
    ))

    # --- exclusions and carve-outs -------------------------------------------------------------------
    out.append(deny(
        "TX-SURGE-101", "other",
        "A utility power surge (no lightning) burned out the refrigerator, TV and the HVAC board.",
        loss="2027-07-11", n=0,
        facts={"cause_as_reported": "Power surge", "cause": "power_surge", "sudden": True, "damaged": ["dwelling", "personal_property"], **OK},
        clauses=["TFPA HO Section I, Exclusions, 1.a (electricity other than lightning)"],
        clause_ids=["I.exclusions.1.a"],
        reasoning="""The utility confirms a switching surge with no lightning in the area. Damage to electrical devices
        from "electricity other than lightning" is excluded (I.exclusions.1.a), and a power surge isn't a
        listed peril anyway. No fire followed. Deny.""",
        traps=["Paying as lightning without checking the lightning data."],
        insured="Pamela Yates", address="2020 Westlake Dr, Abilene, TX 79601",
        fnol="""The power flickered and came back with a bang. The fridge, the TV and the AC all died.""",
        inspection="""Inspected 14 Jul 2027. Utility letter confirms a transformer switching surge at 14:02. Lightning
        data shows no strikes within 10 miles that day. No fire. Occupied.""",
        extra=[("utility-letter", "ELECTRIC UTILITY - INCIDENT CONFIRMATION\n11 Jul 2027, 14:02. Voltage surge on feeder 12 during switching. Weather clear.")]))

    out.append(deny(
        "TX-GOV-101", "other",
        "The city ordered an unpermitted, unsafe rear addition torn down and demolished it.",
        loss="2027-10-05", n=1,
        facts={"cause_as_reported": "City demolished addition", "cause": "government_order", "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Exclusions, 2 (Governmental Action)"],
        clause_ids=["I.exclusions.2"],
        reasoning="""Destruction of property by order of governmental authority is excluded (I.exclusions.2). The
        clause's exception, destruction ordered at the time of a fire to stop it spreading, doesn't
        apply: there was no fire. Deny.""",
        insured="Desmond Clay", address="414 Sabine St, Beaumont, TX 77701",
        fnol="""The city tore down the room we added on the back because they said it wasn't permitted.""",
        inspection="""Inspected 8 Oct 2027. Rear addition demolished by the city under a demolition order for an
        unpermitted, unsafe structure (order attached). No fire or other peril. Occupied.""",
        extra=[("city-order", "CITY OF BEAUMONT - ORDER OF DEMOLITION\nUnpermitted rear addition at 414 Sabine St found unsafe; demolition ordered and completed 5 Oct 2027.")]))

    out.append(deny(
        "TX-VACANT-101", "fire",
        "Fire in a rental house that had sat empty between tenants for about four months.",
        loss="2027-11-08", n=2,
        facts={"cause_as_reported": "Fire in empty rental", "cause": "fire", "sudden": True, "damaged": ["dwelling"], "vacant_days": 118, "intentional": False},
        clauses=["TFPA HO Section I, Exclusions, 9 (Vacancy: more than 60 consecutive days)"],
        clause_ids=["I.perils.1", "I.exclusions.9"],
        reasoning="""Fire is a listed peril, but I.exclusions.9 excludes any loss "if the dwelling has been vacant for
        more than 60 consecutive days before the loss", "even if it was caused by Perils Insured Against".
        The last tenant left 118 days before the fire (lease end and utility records). Deny. (The
        mortgagee may still be paid under the Mortgage Clause; that's a separate notice.)""",
        traps=["Paying because fire is a listed peril: the vacancy exclusion applies anyway.",
               "Forgetting the mortgagee's separate rights."],
        insured="Raymond Ochoa (landlord)", address="1907 W Ave K, Temple, TX 76504",
        fnol="""My rental house caught fire. Nobody was living there; I was getting it ready for new tenants.""",
        inspection="""Inspected 11 Nov 2027. Fire damage to the kitchen and living room. House empty: no furniture, the
        last tenant moved out 13 Jul 2027 (lease and utility disconnect attached), so vacant for 118
        days. Cause undetermined, possibly squatters; no evidence pointing to the insured.""",
        extra=[("utility-records", "UTILITY ACCOUNT HISTORY - service disconnected 13 Jul 2027 at tenant request; reconnected 6 Nov 2027 for make-ready work.")]))

    out.append(deny(
        "TX-VACANT-102", "vandalism",
        "House inherited from a parent and left empty for five months was broken into and vandalized.",
        loss="2027-04-02", n=0,
        facts={"cause_as_reported": "Vandalism", "cause": "vandalism", "by_resident": False, "sudden": True, "damaged": ["dwelling"], "vacant_days": 150, "intentional": False},
        clauses=["TFPA HO Section I, Exclusions, 9 (Vacancy)"],
        clause_ids=["I.perils.6", "I.exclusions.9"],
        reasoning="""Vandalism by strangers is a listed peril, but the dwelling had been vacant about 150 consecutive
        days, more than 60, so I.exclusions.9 excludes the loss. Deny.""",
        insured="Gail Thornton", address="62 Cotton Gin Rd, Hillsboro, TX 76645",
        fnol="""Mom's house has been empty since she passed in November. Someone broke in and trashed it.""",
        inspection="""Inspected 5 Apr 2027. Broken windows, holes punched in drywall, graffiti. Home unoccupied and
        unfurnished since early November 2026 (about 150 days). Police report HCSO-27-0411.""",
        extra=[("police-report", "HILL COUNTY SHERIFF - INCIDENT HCSO-27-0411\n2 Apr 2027. Criminal mischief at an unoccupied residence. Suspects unknown.")]))

    out.append(deny(
        "TX-ARSON-101", "fire",
        "House fire set by the named insured, who has confessed and been charged with arson.",
        loss="2027-06-16", n=1,
        facts={"cause_as_reported": "House fire", "cause": "fire", "sudden": True, "damaged": ["dwelling", "personal_property"], "vacant_days": 0, "intentional": True},
        clauses=["TFPA HO Section I, Exclusions, 8 (Intentional Loss)"],
        clause_ids=["I.exclusions.8"],
        escalate=True, escalate_reason="Intentional-loss denial: SIU referral, and the innocent-insured exception in I.exclusions.8 needs a senior's review before any letter goes out.",
        reasoning="""Fire is a listed peril, but I.exclusions.8 excludes loss from an act an insured commits "with the
        intent to cause a loss". The fire marshal found the fire was set, and the named insured confessed.
        Deny as to him. The exclusion has an exception for an insured who did not take part, filed a
        police report and cooperated, limited to their interest. The co-owner spouse may qualify, so the
        file goes to a senior and SIU before any letter.""",
        traps=["Denying every insured without checking the innocent-insured exception in I.exclusions.8.",
               "Sending a denial without SIU and senior review."],
        insured="Curtis Lomax and Angela Lomax", address="58 Hollow Creek Rd, Palestine, TX 75801",
        fnol="""Reported by Angela Lomax: our house burned last night. The police took my husband in.""",
        inspection="""Inspected 19 Jun 2027. Multiple points of origin; gasoline detected by canine and lab. Fire
        marshal: incendiary. Named insured Curtis Lomax charged with arson after a recorded confession.
        Co-insured Angela Lomax was out of town (hotel receipts), filed a police report, and is
        cooperating with investigators.""",
        extra=[("fire-marshal-report", "ANDERSON COUNTY FIRE MARSHAL - ORIGIN AND CAUSE\nIncident 27-0391, 16 Jun 2027. Three separate points of origin; ignitable liquid confirmed by lab. Classification: incendiary. Suspect: Curtis Lomax (charged).")]))

    out.append(deny(
        "TX-ARSON-102", "theft",
        "Reported burglary turns out to be staged: the 'stolen' TV and jewelry were pawned by the insured the week before.",
        loss="2027-02-08", n=2,
        facts={"cause_as_reported": "Burglary", "cause": "theft", "sudden": True, "damaged": ["personal_property"], "vacant_days": 0, "intentional": True},
        clauses=["TFPA HO Section I, Exclusions, 8 (Intentional Loss)",
                 "TFPA HO Section I and II Conditions (concealment or fraud)"],
        clause_ids=["I.exclusions.8"],
        escalate=True, escalate_reason="Suspected fraud: SIU referral and senior sign-off on the denial.",
        reasoning="""Pawn records show the insured sold the 'stolen' TV and jewelry five days before the reported
        burglary, and there was no forced entry. That is a loss the insured caused on purpose (and a false
        claim). Deny under I.exclusions.8. Refer to SIU and have a senior approve the denial wording.""",
        traps=["Paying on the police report alone: a report only records what the insured said."],
        insured="Brandon Keefe", address="1300 Lamar Blvd #4, Austin, TX 78703",
        fnol="""Someone broke in and took my TV and my grandmother's jewelry.""",
        inspection="""Inspected 11 Feb 2027. No forced entry; doors and windows intact. Pawn database shows the TV
        (by serial number) and two rings pawned by the insured on 3 Feb 2027. Insured declined a
        recorded statement.""",
        extra=[("pawn-record", "PAWN TRANSACTION RECORD - 3 Feb 2027. Seller: Brandon Keefe. Items: 65-in TV (serial matches the claim), two gold rings.")]))

    out.append(deny(
        "TX-VEHICLE-104", "vehicle",
        "The policyholder's teenage son backed the family truck into the garage wall.",
        loss="2027-03-27", n=0,
        facts={"cause_as_reported": "Son backed truck into garage", "cause": "vehicle", "vehicle_of_occupant": True, "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 5 (not a vehicle owned or operated by an occupant)"],
        clause_ids=["I.perils.5"],
        reasoning="""The Aircraft and Vehicles peril "does not cover loss caused by any vehicle owned or operated by an
        occupant of the residence premises". The son lives at the home and was driving the family truck.
        Deny. The family's auto policy may respond.""",
        insured="Glenn Avery", address="4501 Sage Brush Trl, Weatherford, TX 76087",
        fnol="""My son was backing the truck out and hit the garage wall. It cracked the brick and bent the door track.""",
        inspection="""Inspected 30 Mar 2027. Brick and framing damage at the garage; truck registered to the insured,
        driven by his 17-year-old son who lives at the home. Occupied.""",
    ))

    out.append(deny(
        "TX-VEHICLE-105", "vehicle",
        "The insured drove her own car through the garage back wall after mistaking the gas for the brake.",
        loss="2027-07-30", n=1,
        facts={"cause_as_reported": "Drove into garage wall", "cause": "vehicle", "vehicle_of_occupant": True, "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 5"],
        clause_ids=["I.perils.5"],
        reasoning="""The vehicle was owned and driven by the insured, an occupant. The Aircraft and Vehicles peril
        doesn't cover it. Deny; refer to her auto carrier.""",
        insured="Loretta Spivey", address="9 Quail Run, Boerne, TX 78006",
        fnol="""I hit the gas instead of the brake pulling into the garage and went through the back wall.""",
        inspection="""Inspected 2 Aug 2027. Garage rear wall framing and siding broken out. Insured's own vehicle,
        driven by her. Occupied.""",
    ))

    out.append(deny(
        "TX-VANDAL-104", "vandalism",
        "A tenant renting a room for six months punched holes in walls and broke doors when asked to leave.",
        loss="2027-05-14", n=2,
        facts={"cause_as_reported": "Tenant damaged house", "cause": "vandalism", "by_resident": True, "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 6 (not by a tenant or person staying over 30 days)"],
        clause_ids=["I.perils.6"],
        reasoning="""Vandalism is covered, except loss caused by "a roomer, tenant, or any other person regularly
        staying at the residence premises" for more than 30 consecutive days. The roomer had rented for
        six months. Deny.""",
        insured="Owen Pritchard", address="2311 University Dr, College Station, TX 77840",
        fnol="""The guy renting my spare room for the last six months wrecked it when I told him to move out.""",
        inspection="""Inspected 17 May 2027. Holes in drywall, two interior doors broken, closet door off its track.
        Room rented since November 2026 (written agreement attached). Police report CSPD-27-2290.""",
        extra=[("police-report", "COLLEGE STATION PD - CSPD-27-2290\n14 May 2027. Criminal mischief by a roomer at the residence; roomer moved in Nov 2026.")]))

    out.append(deny(
        "TX-SMOKE-103", "smoke",
        "Smoke and soot from a neighboring farm's field burning drifted onto the house; siding and screens discolored.",
        loss="2027-02-20", n=0,
        facts={"cause_as_reported": "Smoke from field burning", "cause": "smoke", "smoke_industrial": True, "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 2 (not smoke from agricultural operations)"],
        clause_ids=["I.perils.2"],
        reasoning="""The smoke peril "does not cover loss caused by smog or by smoke from industrial or agricultural
        operations". Controlled burning of a sugar cane field is an agricultural operation. Deny.""",
        insured="Hector Villarreal", address="Rural Route 2 Box 88, Santa Rosa, TX 78593",
        fnol="""The farm next door burned their cane field and black soot covered the whole side of our house.""",
        inspection="""Inspected 23 Feb 2027. Soot deposit on the east siding and screens. Neighboring farm conducted a
        permitted pre-harvest cane burn on 20 Feb (permit attached). No fire at the insured's home.
        Occupied.""",
    ))

    out.append(deny(
        "TX-SMOKE-104", "smoke",
        "Soot fallout from a nearby refinery flare event coated the house and pool screen enclosure.",
        loss="2027-09-09", n=1,
        facts={"cause_as_reported": "Refinery soot", "cause": "smoke", "smoke_industrial": True, "sudden": True, "damaged": ["dwelling"], **OK},
        clauses=["TFPA HO Section I, Perils Insured Against, 2 (not smoke from industrial operations)"],
        clause_ids=["I.perils.2"],
        reasoning="""Smoke from industrial operations is carved out of the smoke peril. Deny, and suggest the
        policyholder file with the refinery, which has opened a claims line.""",
        insured="Bernice Fontenot", address="720 Refinery Rd, Texas City, TX 77590",
        fnol="""The refinery had a big flare and black soot came down all over our house.""",
        inspection="""Inspected 12 Sep 2027. Oily soot on the roof, siding and screen enclosure. Refinery acknowledged a
        flaring event on 9 Sep and set up a claims line for residents. Occupied.""",
    ))

    return out
