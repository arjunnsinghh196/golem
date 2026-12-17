"""Fire, lightning, smoke, explosion, aircraft, riot -- the listed perils that are usually clean."""

from gen_common import claim, line, policy

OK = {"sudden": True, "vacant_days": 0, "intentional": False}


def scenarios():
    out = []

    out.append(claim(
        "TX-FIRE-101", "fire",
        "Grease fire on the stove spread to the upper cabinets and range hood. Kitchen gutted at one end; smoke through the ground floor.",
        loss="2027-02-06", facts={"cause_as_reported": "Grease fire on the stove", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(185000, 74000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Remove and replace upper cabinets and range hood, 12 LF", 6400, age=14, life=25),
                  line("dwelling", "Seal and paint smoke-stained walls and ceilings, ground floor", 3150),
                  line("dwelling", "Replace scorched countertop section, 18 SF", 1980, age=14, life=20),
                  line("personal_property", "Small kitchen appliances and cookware", 1200, age=5, life=10)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""A kitchen grease fire is an abrupt, accidental fire: the first listed peril. The home was
        occupied and nothing suggests it was set on purpose. TFPA settles at actual cash value, so
        each line is paid less straight-line depreciation, then the $1,000 all-other-perils deductible
        comes off once.""",
        traps=["Paying replacement cost: this TFPA policy has no replacement cost endorsement."],
        insured="Rosa Delgado", address="418 Pecan Hollow Dr, Pharr, TX 78577", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""I was frying chicken and stepped out to the back yard for a minute. When I came back the pan was
        on fire and it had caught the cabinets above the stove. I used the extinguisher and the fire
        department came. The cabinets and the hood are burned and the whole downstairs smells of smoke.""",
        inspection="""Inspected 9 Feb 2027. Fire origin at the cooktop, consistent with an unattended pan of oil.
        Upper cabinets (12 LF, original to the 2013 kitchen remodel) and range hood charred beyond
        repair. Countertop scorched next to the range. Smoke film on walls and ceilings throughout the
        ground floor. Home occupied; no indication the fire was set deliberately. Fire department
        report number PFD-27-0219 matches.""",
        extra=[("fire-department-report", """PHARR FIRE DEPARTMENT - INCIDENT SUMMARY PFD-27-0219
Date: 6 Feb 2027, 18:42. Kitchen fire, cooking related (unattended oil on range).
Extinguished by occupant prior to arrival; overhaul of cabinets performed. No injuries.
Cause classification: accidental.""")]))

    out.append(claim(
        "TX-FIRE-102", "fire",
        "Dryer lint fire in the laundry room. Damage to the laundry room walls, ceiling and the dryer; light smoke in the hall.",
        loss="2027-03-14", facts={"cause_as_reported": "Dryer caught fire", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(142000, 56000, wh_pct=2, other=500),
        estimate=[line("dwelling", "Replace laundry room drywall and insulation, 220 SF", 2420),
                  line("dwelling", "Replace laundry room ceiling and light fixture", 980),
                  line("dwelling", "Clean and paint hallway, smoke", 640),
                  line("personal_property", "Clothes dryer", 750, age=7, life=12)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""Fire from a clogged dryer vent is still fire, a listed peril. A lack of maintenance is not an
        exclusion on this form. Pay ACV less the $500 all-other-perils deductible.""",
        traps=["Denying for poor maintenance: the TFPA form has no wear or neglect exclusion that reaches a fire."],
        insured="Kevin Tran", address="2207 Willow Bend Ln, Garland, TX 75040", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""The dryer started smoking and then there were flames coming out of the back of it. My wife
        unplugged it and I sprayed it. The wall behind it is burned and the ceiling is black.""",
        inspection="""Inspected 17 Mar 2027. Burn pattern originates at the dryer exhaust; vent line heavily packed
        with lint. Drywall behind the dryer charred, insulation burned through in one bay. Ceiling
        soot-damaged. Dryer is a total loss (purchased 2020). Light smoke film down the hallway.
        Occupied home, no signs of intent.""",
    ))

    out.append(claim(
        "TX-FIRE-103", "fire",
        "Candle left burning in a bedroom set the curtains alight. Bedroom wall, window trim, carpet and the bed damaged.",
        loss="2027-01-23", facts={"cause_as_reported": "Candle caught the curtains", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(210000, 84000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace window casing and repaint bedroom", 1350),
                  line("dwelling", "Replace bedroom carpet and pad, 180 SF", 1620, age=6, life=10),
                  line("personal_property", "Curtains and rod", 260, age=3, life=8),
                  line("personal_property", "Queen bed frame and mattress", 1400, age=4, life=10)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""Carelessness with a candle doesn't make it intentional. I.exclusions.8 needs intent to cause a
        loss, or a loss so likely that intent is inferred as a matter of law, and a forgotten candle is
        neither. A covered fire. Pay ACV less $1,000.""",
        traps=["Treating carelessness as an intentional act under I.exclusions.8."],
        insured="Danielle Brooks", address="77 Sorrel Ct, Temple, TX 76502", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""My daughter lit a candle in her room and fell asleep. The curtains caught. We got everyone out and
        put it out with the hose through the window. The bed and carpet are ruined.""",
        inspection="""Inspected 26 Jan 2027. Fire confined to the front bedroom: curtains consumed, window casing
        charred, carpet burned in a 6 ft area by the window, bed damaged. No spread beyond the room.
        Carpet installed 2021. Accidental; occupied home.""",
    ))

    out.append(claim(
        "TX-FIRE-104", "fire",
        "Fire started at a worn outlet behind the TV and burned the living room wall and the entertainment center.",
        loss="2027-04-02", facts={"cause_as_reported": "Outlet caught fire", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(168000, 67000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace drywall and outlet box, living room wall, 96 SF", 1150),
                  line("dwelling", "Electrician: replace damaged branch circuit", 860),
                  line("dwelling", "Paint living room", 920),
                  line("personal_property", "Entertainment center", 900, age=8, life=15),
                  line("personal_property", "55-inch television", 700, age=3, life=7)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""This is a fire that started in the wiring, not "electricity other than lightning" damaging
        devices. I.exclusions.1.a is about electrical damage to devices and wiring; the burned wall,
        furniture and TV are fire damage. Fire is the first listed peril. Pay ACV less $1,000.""",
        traps=["Applying the electrical exclusion (I.exclusions.1.a) to a fire that started in wiring."],
        insured="Harold Jennings", address="1309 Mesquite Trail, Abilene, TX 79603", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""There was a pop and then smoke coming from behind the TV. The outlet was on fire and it caught the
        wall and the cabinet the TV sits on. I put it out with the kitchen extinguisher.""",
        inspection="""Inspected 5 Apr 2027. Origin at a duplex receptacle behind the entertainment center; receptacle
        worn and arcing evident. Fire burned the drywall (approx. 96 SF), the entertainment center and
        scorched the TV. Branch circuit wiring damaged by fire for about 6 ft. Occupied; accidental.""",
    ))

    out.append(claim(
        "TX-FIRE-105", "fire",
        "Space heater tipped over in a home office and burned the floor, a desk and a chair before it was put out.",
        loss="2027-01-11", facts={"cause_as_reported": "Space heater fell over", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(132000, 53000, wh_pct=2, other=500),
        estimate=[line("dwelling", "Replace laminate flooring, office, 140 SF", 1260, age=9, life=20),
                  line("dwelling", "Clean and seal soot, office walls", 480),
                  line("personal_property", "Office desk", 450, age=6, life=15),
                  line("personal_property", "Desk chair", 220, age=2, life=8)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""An accidental fire from a space heater. Covered under Fire and Lightning. Pay ACV less the
        $500 all-other-perils deductible.""",
        insured="Gloria Ybarra", address="5520 Cedar Crest Rd, Lubbock, TX 79424", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""The dog knocked the space heater over in my office while I was in the kitchen. By the time I
        smelled it the floor and the desk were burning. I threw a blanket and water on it.""",
        inspection="""Inspected 14 Jan 2027. Burn area about 4 ft across on the laminate floor (installed 2018),
        desk and chair fire-damaged, light soot on the office walls. Heater found on its side.
        Accidental, occupied home.""",
    ))

    out.append(claim(
        "TX-FIRE-106", "fire",
        "Chimney fire spread into the attic framing. Roof decking, rafters and the upstairs ceiling damaged; heavy smoke.",
        loss="2027-12-19", facts={"cause_as_reported": "Chimney fire", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(245000, 98000, wh_pct=1, other=1500),
        estimate=[line("dwelling", "Replace fire-damaged rafters and roof decking, 6 squares", 8400),
                  line("dwelling", "Reroof affected slopes, 9 squares", 6300, age=11, life=25),
                  line("dwelling", "Replace upstairs ceiling drywall and insulation, 420 SF", 4410),
                  line("dwelling", "Rebuild chimney chase framing and flashing", 3900),
                  line("dwelling", "Smoke cleaning and sealing, whole house", 4200),
                  line("personal_property", "Contents cleaning (smoke), upstairs", 1800)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""A chimney fire that escaped into the attic is a fire, the first listed peril. Paid at ACV less
        the $1,500 all-other-perils deductible. The total stays under the $25,000 junior authority, so
        no escalation.""",
        traps=["Excluding the chimney itself as 'wear': the damage is from fire, not deterioration."],
        insured="Thomas Whitfield", address="9 Brazos Bluff Rd, Waco, TX 76705", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""We had a fire going in the fireplace and heard a roaring in the chimney. Then smoke started coming
        out of the upstairs ceiling. The fire department cut a hole in the roof to put it out.""",
        inspection="""Inspected 22 Dec 2027. Creosote fire in the flue escaped through a gap at the chimney chase into
        the attic. Rafters and decking charred over about 6 squares; fire department ventilation cut in
        the north slope. Remaining shingles on affected slopes about 11 years old. Upstairs ceilings
        water- and smoke-damaged. Occupied; accidental.""",
        extra=[("fire-department-report", """WACO FIRE DEPARTMENT - INCIDENT SUMMARY WFD-27-8831
Date: 19 Dec 2027. Chimney fire extending to attic. Roof ventilation performed.
Cause: accidental, creosote ignition in flue.""")]))

    out.append(claim(
        "TX-FIRE-107", "fire",
        "Gas lawnmower caught fire in the attached garage. Garage walls, the overhead door and stored tools burned.",
        loss="2027-05-22", facts={"cause_as_reported": "Mower caught fire in garage", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(176000, 70000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace garage drywall (fire-rated), 300 SF", 2700),
                  line("dwelling", "Replace overhead garage door and opener", 2350, age=10, life=20),
                  line("dwelling", "Paint garage and seal soot", 900),
                  line("personal_property", "Hand and power tools", 1600, age=5, life=10),
                  line("personal_property", "Push lawnmower", 380, age=3, life=8)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Coverage A (an attached garage is part of the dwelling)"],
        clause_ids=["I.perils.1"],
        reasoning="""Fire, a listed peril. The garage is attached, so it is part of the dwelling under Coverage A.
        The mower and tools are personal property. Pay ACV less $1,000.""",
        insured="Brenda Castillo", address="3401 Live Oak Pl, San Marcos, TX 78666", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""I had just finished mowing and parked the mower in the garage. About twenty minutes later the smoke
        alarm went off and the mower was on fire. It burned the wall and the garage door.""",
        inspection="""Inspected 25 May 2027. Attached two-car garage. Fire origin at the mower's engine housing.
        Drywall burned through on the east wall, overhead door panels warped and the opener melted
        (door about 10 years old). Tools on the adjacent shelving damaged. Occupied; accidental.""",
    ))

    out.append(claim(
        "TX-FIRE-108", "fire",
        "Large house fire from an electrical fault in the attic. Roof, attic and most of the second floor destroyed; contents heavily damaged.",
        loss="2027-08-08", facts={"cause_as_reported": "House fire", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(265000, 106000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Demolition and debris removal, second floor and roof", 14800),
                  line("dwelling", "Reframe roof and second-floor ceiling", 38500),
                  line("dwelling", "Roof covering, 28 squares", 16800, age=9, life=25),
                  line("dwelling", "Second-floor drywall, insulation, paint", 21400),
                  line("dwelling", "Electrical rewire, second floor", 12600),
                  line("dwelling", "Smoke and water remediation, first floor", 9800),
                  line("personal_property", "Bedroom furniture, four rooms", 14000, age=8, life=15),
                  line("personal_property", "Clothing and linens", 9000, age=4, life=8)],
        decision="pay", ded="all_other", escalate=True,
        escalate_reason="The payment is well over the $25,000 junior authority; a senior signs off.",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)"],
        clause_ids=["I.perils.1"],
        reasoning="""A clear fire loss from an electrical fault in the attic: covered under Fire and Lightning. ACV
        less the $1,000 deductible comes to well over a junior handler's $25,000 authority, so the
        coverage is not in doubt but the payment needs a senior's sign-off.""",
        traps=["Paying without authority: the amount is over the junior limit."],
        insured="Samuel and Irene Okonkwo", address="1120 Magnolia Ridge, Tyler, TX 75703", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""We woke up to the smoke alarms and the upstairs was full of smoke. The fire department said it
        started in the attic. The roof and most of the upstairs are gone.""",
        inspection="""Inspected 11 Aug 2027. Origin in the attic at a junction box on the lighting circuit (fire
        marshal concurs, accidental). Roof structure and second floor largely destroyed; first floor
        smoke- and water-damaged from suppression. Roof covering about 9 years old. Occupied; no
        indication of intent. Contents upstairs a near-total loss.""",
        extra=[("fire-marshal-report", """SMITH COUNTY FIRE MARSHAL - ORIGIN AND CAUSE SUMMARY
Incident 27-0611, 8 Aug 2027. Area of origin: attic, above the hallway.
Cause: failure of a junction box on the lighting circuit. Classification: accidental.""")]))

    out.append(claim(
        "TX-FIRE-109", "fire",
        "Kitchen fire in a 1970s house; the drywall joint compound contains asbestos, so abatement is needed before the rebuild.",
        loss="2027-06-03", facts={"cause_as_reported": "Kitchen fire", "cause": "fire", "damaged": ["dwelling"], "asbestos": True, **OK},
        pol=policy(158000, 63000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Remove and replace kitchen cabinets, 16 LF", 7200, age=18, life=25),
                  line("dwelling", "Replace kitchen ceiling and walls (drywall), 380 SF", 3420),
                  line("dwelling", "Paint kitchen and dining room", 1450)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Section I, Exclusions, 7 (Asbestos: abatement cost not covered)"],
        clause_ids=["I.perils.1"],
        reasoning="""The fire is covered. I.exclusions.7 still pays for "direct physical loss caused by a Peril
        Insured Against ... to covered property containing asbestos materials", but not "the additional
        cost or expense to test for ... remove ... asbestos". So the rebuild is paid and the abatement
        contractor's bill (not in this estimate) is not. Pay ACV less $1,000.""",
        traps=["Denying the whole claim because asbestos is present.",
               "Adding the abatement bill to the payment."],
        insured="Walter Pruitt", address="602 Elm St, Paris, TX 75460", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""Fire started at the stove and burned the cabinets and the kitchen ceiling. The contractor says the
        old drywall has asbestos and they need an abatement company before they can start.""",
        inspection="""Inspected 7 Jun 2027. Kitchen cabinets (installed about 2009) burned; ceiling and upper walls
        fire- and smoke-damaged. Lab result on joint compound sample: 3% chrysotile asbestos.
        Abatement bid received separately ($4,800) and excluded from this estimate. Occupied; accidental.""",
        extra=[("lab-result", """ASBESTOS BULK SAMPLE ANALYSIS - Sample K-1 (kitchen drywall joint compound)
Result: 3% chrysotile. Material regulated; licensed abatement required before demolition.""")]))

    out.append(claim(
        "TX-FIRE-110", "fire",
        "Attic fire put out with heavy water; mold found in the wall cavities two weeks later.",
        loss="2027-07-15", facts={"cause_as_reported": "Attic fire", "cause": "fire", "damaged": ["dwelling"], "mold": True, **OK},
        pol=policy(190000, 76000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace attic framing members and decking, 3 squares", 4600),
                  line("dwelling", "Replace water-damaged ceiling drywall, 300 SF", 2700),
                  line("dwelling", "Replace wet wall insulation and drywall, hallway", 2200)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Section I, Exclusions, 6 (Mold: remediation cost not covered)"],
        clause_ids=["I.perils.1"],
        reasoning="""The fire and the water used to fight it are one covered fire loss. The mold that grew after it is
        handled by I.exclusions.6: the fire damage to materials containing mold is paid, but not the
        cost to "test for, monitor, clean up, remove" the mold. The remediator's protocol is left out of
        the payment. Pay ACV less $1,000.""",
        traps=["Paying the mold remediation bill.", "Denying the water damage as a separate, uncovered loss: it came from fighting a covered fire."],
        insured="Cheryl Monroe", address="2845 Riverbend Dr, Beaumont, TX 77706", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""We had a fire in the attic and the fire department soaked everything. Now there is mold growing in
        the hallway walls.""",
        inspection="""Inspected 30 Jul 2027 (second visit). Attic fire from a failed bath fan motor; burned framing
        over about 3 squares. Suppression water saturated ceilings and the hallway walls; visible mold
        growth in two wall cavities. Mold remediation protocol quoted separately ($3,900), not in this
        estimate. Occupied; accidental.""",
    ))

    out.append(claim(
        "TX-LIGHTNING-101", "lightning",
        "Lightning struck the chimney, knocking bricks loose and cracking the flue; a small fire in the attic was put out quickly.",
        loss="2027-05-09", facts={"cause_as_reported": "Lightning strike", "cause": "lightning", "damaged": ["dwelling"], **OK},
        pol=policy(200000, 80000, wh_pct=2, other=1000),
        estimate=[line("dwelling", "Rebuild chimney crown and top 4 ft of brick", 3800),
                  line("dwelling", "Reline cracked flue", 2600),
                  line("dwelling", "Replace scorched roof decking near chimney, 1 square", 1100)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Section I, Deductibles, Clause 2 (all other perils)"],
        clause_ids=["I.perils.1"],
        reasoning="""Lightning is part of the first listed peril. It came during a thunderstorm, but lightning is not
        windstorm or hail, so Deductible Clause 2 ($1,000) applies, not the 2% windstorm-or-hail
        deductible ($4,000). Pay ACV less $1,000.""",
        traps=["Applying the windstorm-or-hail deductible because it happened in a storm."],
        insured="Arturo Mendoza", address="701 Bluebonnet Ave, Killeen, TX 76541", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""During the storm there was a huge bang and the chimney was hit by lightning. Bricks fell in the yard
        and there was a small fire in the attic that my son put out.""",
        inspection="""Inspected 12 May 2027. Lightning strike at the chimney crown: top courses blown out, flue liner
        cracked full height, scorching on the adjacent decking. No wind damage to the roof covering.
        NWS lightning data confirms strikes within 0.2 miles at 16:10. Occupied.""",
        extra=[("weather-report", """LIGHTNING DATA REPORT - 9 May 2027, 15:50-16:30
Cloud-to-ground strikes within 0.25 mi of the property: 3. Nearest: 0.04 mi at 16:10:22.
Maximum wind gust at the nearest station during the period: 31 mph.""")]))

    out.append(claim(
        "TX-LIGHTNING-102", "lightning",
        "Nearby lightning strike sent a surge through the house: TV, computer, router and the HVAC control board burned out.",
        loss="2027-06-21", facts={"cause_as_reported": "Lightning surge", "cause": "lightning", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(172000, 69000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "HVAC control board and thermostat", 940),
                  line("personal_property", "65-inch television", 1100, age=2, life=7),
                  line("personal_property", "Desktop computer", 1300, age=3, life=6),
                  line("personal_property", "Wi-Fi router", 180, age=2, life=5)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Section I, Exclusions, 1.a (electricity other than lightning, which does not apply)"],
        clause_ids=["I.perils.1"],
        reasoning="""I.exclusions.1.a excludes damage to electrical devices from "electricity other than lightning".
        This surge was caused by lightning (lightning data confirms a strike next door), so the exclusion
        does not apply and the loss is covered under Fire and Lightning. Pay ACV less $1,000.""",
        traps=["Denying as a power surge: a surge caused by lightning is the lightning peril."],
        insured="Nadia Haddad", address="14 Sunflower Way, Round Rock, TX 78664", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""Lightning hit the pole in front of our house and everything electronic died: the TV, the computer,
        the internet, and the air conditioning won't come on.""",
        inspection="""Inspected 24 Jun 2027. Burn marks on the HVAC control board; TV, computer and router will not
        power on, with visible burn marks on two power supplies. Lightning data: strike on the utility
        pole 60 ft from the house at 21:14. No other power event reported by the utility.""",
        extra=[("weather-report", """LIGHTNING DATA REPORT - 21 Jun 2027
Cloud-to-ground strike recorded 0.01 mi from the property at 21:14:05 (peak current 38 kA).""")]))

    out.append(claim(
        "TX-SMOKE-101", "smoke",
        "Oil furnace puff-back coated the house in soot. No fire; cleaning of walls, ducts and contents needed.",
        loss="2027-01-29", facts={"cause_as_reported": "Furnace puff-back", "cause": "smoke", "smoke_industrial": False, "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(150000, 60000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Clean and seal soot, all rooms", 4200),
                  line("dwelling", "Duct cleaning", 650),
                  line("personal_property", "Contents cleaning", 1900)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 2 (Sudden and Accidental Damage from Smoke)"],
        clause_ids=["I.perils.2"],
        reasoning="""A puff-back is sudden, accidental smoke damage from the home's own heating system. The smoke
        peril excludes only smog and smoke "from industrial or agricultural operations". Pay ACV less $1,000.""",
        insured="Ellen Fairbanks", address="88 Hillcrest Rd, Amarillo, TX 79106", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""The furnace made a loud bang when it kicked on and black soot came out of every vent. Everything is
        covered in a black film.""",
        inspection="""Inspected 1 Feb 2027. Puff-back from delayed ignition in the furnace. Soot film on walls,
        ceilings and contents in every room served by the ducts. No fire. Furnace serviced since.
        Occupied.""",
    ))

    out.append(claim(
        "TX-SMOKE-102", "smoke",
        "Smoke from a neighbor's house fire blew into the home through open windows; walls, carpets and clothing need cleaning.",
        loss="2027-10-04", facts={"cause_as_reported": "Smoke from neighbor's fire", "cause": "smoke", "smoke_industrial": False, "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(138000, 55000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Clean walls and ceilings, smoke odor treatment", 2100),
                  line("dwelling", "Clean carpets", 520),
                  line("personal_property", "Laundering and dry cleaning, clothing", 840)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 2 (Sudden and Accidental Damage from Smoke)"],
        clause_ids=["I.perils.2"],
        reasoning="""Smoke from a neighboring house fire is sudden and accidental smoke damage, not from industrial
        or agricultural operations. Covered. Pay ACV less $500.""",
        insured="Leon Abernathy", address="2310 Cardinal Ln, Corpus Christi, TX 78415", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""The house next door burned last night and the smoke poured into our house through the windows we
        had open. Everything smells like smoke.""",
        inspection="""Inspected 7 Oct 2027. Neighboring structure (2312 Cardinal Ln) destroyed by fire on 4 Oct.
        Insured's home: smoke odor and light soot throughout, heaviest on the side facing the fire. No
        direct fire damage. Occupied.""",
    ))

    out.append(claim(
        "TX-EXPLOSION-101", "explosion",
        "Propane grill tank exploded on the back patio, blowing out the patio door and damaging the back wall and siding.",
        loss="2027-07-04", facts={"cause_as_reported": "Propane tank exploded", "cause": "explosion", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(182000, 73000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace sliding patio door", 2300, age=12, life=30),
                  line("dwelling", "Replace siding and sheathing, back wall, 120 SF", 1900),
                  line("dwelling", "Interior drywall repair and paint, family room", 1100),
                  line("personal_property", "Gas grill", 600, age=4, life=10)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 4 (Explosion)"],
        clause_ids=["I.perils.4"],
        reasoning="""A propane tank explosion is the Explosion peril. Its carve-outs are about broken water pipes,
        freezing and water discharge, and none applies. Pay ACV less $1,000.""",
        insured="Daryl Simmons", address="45 Fox Run, Conroe, TX 77301", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""The propane tank on the grill blew up while I was lighting it. It blew the patio door in and
        damaged the back of the house. I was not hurt badly.""",
        inspection="""Inspected 7 Jul 2027. Ruptured 20-lb propane cylinder at the grill (regulator failure per fire
        department). Sliding door shattered and frame bent (door about 12 years old), siding and
        sheathing blown in over about 120 SF, interior drywall cracked. Occupied; accidental.""",
    ))

    out.append(claim(
        "TX-EXPLOSION-102", "explosion",
        "Natural gas built up in the laundry room and ignited when the water heater lit, blowing out a wall.",
        loss="2027-02-17", facts={"cause_as_reported": "Gas explosion", "cause": "explosion", "damaged": ["dwelling"], **OK},
        pol=policy(196000, 78000, wh_pct=2, other=1000),
        estimate=[line("dwelling", "Rebuild exterior wall, laundry room, 80 SF", 5200),
                  line("dwelling", "Replace laundry room door and frame", 780),
                  line("dwelling", "Replace water heater vent and gas connector", 640),
                  line("dwelling", "Drywall and paint, laundry and kitchen", 1600)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 4 (Explosion)"],
        clause_ids=["I.perils.4"],
        reasoning="""An ignition of leaked natural gas is an explosion. The Explosion carve-outs (pipe breakage,
        freezing, water discharge) concern water and steam, not gas, so none applies. Pay ACV less $1,000.""",
        traps=["Reading I.perils.4.a ('breakage of ... pipes') as covering a gas line: it lists water, sewage and steam pipes."],
        insured="Kimberly Vo", address="1903 Sycamore St, Pasadena, TX 77502", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""We smelled gas and then there was a boom from the laundry room. The outside wall of the laundry room
        is pushed out. The gas company shut everything off.""",
        inspection="""Inspected 20 Feb 2027. Loose flare fitting on the water heater gas connector; gas accumulated in
        the laundry room and ignited at the pilot. Exterior wall displaced about 3 in, door frame split,
        drywall cracked in laundry and kitchen. Utility report confirms the leak. Occupied; accidental.""",
    ))

    out.append(claim(
        "TX-AIRCRAFT-101", "aircraft",
        "A crop-dusting plane clipped the roof during a forced landing, tearing off part of the roof and a gutter run.",
        loss="2027-04-27", facts={"cause_as_reported": "Plane hit the roof", "cause": "aircraft", "damaged": ["dwelling"], **OK},
        pol=policy(124000, 50000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace roof decking and covering, 4 squares", 3600, age=8, life=25),
                  line("dwelling", "Replace gutter, 40 LF", 520),
                  line("dwelling", "Repair fascia board, 24 LF", 460)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 5 (Aircraft and Vehicles)"],
        clause_ids=["I.perils.5"],
        reasoning="""Direct damage caused by an aircraft is covered under Aircraft and Vehicles. The occupant
        carve-out speaks only of "any vehicle owned or operated by an occupant", and the plane belonged
        to a crop-dusting company. Pay ACV less $1,000. The insurer may pursue the operator afterwards
        (subrogation).""",
        traps=["Waiting on the aviation company's insurer: the policyholder's own coverage pays now."],
        insured="Frank Delacroix", address="Rural Route 3 Box 112, Wharton, TX 77488", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""A crop duster lost power and came down in the field next to our house. Its wheels hit our roof on
        the way down and tore a hole in it.""",
        inspection="""Inspected 30 Apr 2027. Impact marks and torn roof covering over about 4 squares on the west slope
        (shingles about 8 years old), gutter torn off, fascia cracked. FAA incident number on file.
        Aircraft owned and operated by Gulf Coast Aerial Services. Occupied.""",
    ))

    out.append(claim(
        "TX-RIOT-101", "riot",
        "During a street disturbance after a game, a crowd broke the front windows and damaged the porch.",
        loss="2027-11-02", facts={"cause_as_reported": "Crowd damage", "cause": "riot", "damaged": ["dwelling"], **OK},
        pol=policy(141000, 56000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace two front windows", 1400, age=15, life=30),
                  line("dwelling", "Repair porch railing and posts", 950)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 7 (Riot and Civil Commotion)"],
        clause_ids=["I.perils.7"],
        reasoning="""Damage by a disorderly crowd is Riot and Civil Commotion, a listed peril with no carve-out.
        Pay ACV less $500.""",
        insured="Marisol Fuentes", address="611 Commerce St, San Antonio, TX 78205", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""After the game there was a big crowd in the street fighting and throwing things. They broke our
        front windows and tore up the porch railing.""",
        inspection="""Inspected 5 Nov 2027. Two front windows broken (about 15 years old), porch railing and two posts
        broken. Police report SAPD-27-44102 describes a disturbance of about 200 people on the block.
        Occupied.""",
        extra=[("police-report", """SAN ANTONIO POLICE DEPARTMENT - INCIDENT REPORT SAPD-27-44102
2 Nov 2027, 23:10. Large disturbance (est. 200 persons) on the 600 block of Commerce St.
Property damage to several residences. Multiple arrests.""")]))

    out.append(claim(
        "TX-FIRE-111", "fire",
        "Fire in a back bedroom destroyed the room and damaged the roof above it; the city requires the rebuilt roof framing to meet current code.",
        loss="2027-09-12", facts={"cause_as_reported": "Bedroom fire", "cause": "fire", "damaged": ["dwelling"], "code_upgrade": True, **OK},
        pol=policy(162000, 65000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Rebuild back bedroom (framing, drywall, trim)", 9800),
                  line("dwelling", "Replace roof framing and covering above bedroom, 3 squares", 4700, age=10, life=25),
                  line("dwelling", "Replace bedroom window", 650, age=20, life=30)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Section I, Exclusions, 3.a-3.b (Building Laws: up to $5,000, paid once repairs are done)"],
        clause_ids=["I.perils.1"],
        reasoning="""The fire is covered. The code-required upgrade is handled by I.exclusions.3.a: up to $5,000 of
        increased cost, but under 3.b it is not paid "until the building or structure is actually
        repaired or rebuilt". This estimate is the like-for-like repair, paid now at ACV less $1,000.
        The code upgrade is a later payment once the rebuild is done, capped at $5,000.""",
        traps=["Paying the code upgrade up front: 3.b(3) holds it until the work is done."],
        insured="Vernon Little", address="3118 Ash Ave, Wichita Falls, TX 76308", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""A fire started in the back bedroom and burned through the ceiling. The contractor says the city
        will make us bring the roof framing up to the new code.""",
        inspection="""Inspected 15 Sep 2027. Back bedroom destroyed; roof framing above charred over about 3 squares
        (covering about 10 years old). City building department letter requires engineered rafters and
        hurricane ties for the rebuilt section (estimated upgrade cost $3,400, not included).
        Accidental (heater cord); occupied.""",
    ))

    out.append(claim(
        "TX-FIRE-112", "fire",
        "Small kitchen fire. The total damage is under the all-other-perils deductible.",
        loss="2027-03-30", facts={"cause_as_reported": "Toaster oven fire", "cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(155000, 62000, wh_pct=1, other=1500),
        estimate=[line("dwelling", "Clean and paint kitchen wall and ceiling", 620),
                  line("personal_property", "Toaster oven", 120, age=2, life=6),
                  line("personal_property", "Microwave above counter", 260, age=4, life=8)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 1 (Fire and Lightning)",
                 "TFPA HO Section I, Deductibles, Clause 2"],
        clause_ids=["I.perils.1"],
        reasoning="""Covered fire, but the ACV of the whole loss is less than the $1,500 deductible, so nothing is
        payable. The file closes as covered with no payment, and the letter explains the deductible.""",
        traps=["Writing a denial letter: the loss is covered, it is just below the deductible."],
        insured="Aisha Coleman", address="1416 Orchard Ln, Denton, TX 76201", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""The toaster oven caught fire and it scorched the wall and the microwave above it.""",
        inspection="""Inspected 2 Apr 2027. Toaster oven burned; scorching on the backsplash wall and the underside of
        the over-the-range microwave. Total damage modest. Occupied; accidental.""",
    ))

    return out
