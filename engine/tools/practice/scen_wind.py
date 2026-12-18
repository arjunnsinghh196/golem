"""Windstorm and hail, and rain that came in through a wind-made opening. Deductible Clause 1."""

from gen_common import claim, line, policy

OK = {"sudden": True, "vacant_days": 0, "intentional": False}
WIND = ["TFPA HO Section I, Perils Insured Against, 3 (Windstorm and Hail)",
        "TFPA HO Section I, Deductibles, Clause 1 (windstorm or hail)"]


def nws(day: str, gust: int, hail: str | None = None) -> tuple[str, str]:
    body = f"NATIONAL WEATHER SERVICE - STORM DATA SUMMARY for the property's ZIP code\nDate: {day}\nMaximum measured wind gust: {gust} mph."
    if hail:
        body += f"\nHail reports within 1 mile: {hail}."
    return ("weather-report", body)


def scenarios():
    out = []

    out.append(claim(
        "TX-HAIL-101", "hail",
        "Spring hailstorm with golf-ball hail. Roof covering bruised and fractured across all slopes; gutters dented.",
        loss="2027-04-14", facts={"cause_as_reported": "Hail", "cause": "hail", "damaged": ["dwelling"], **OK},
        pol=policy(180000, 72000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Tear off and replace laminated shingle roof, 24 squares", 14400, age=7, life=30),
                  line("dwelling", "Replace dented gutters and downspouts, 160 LF", 1600, age=7, life=25)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Hail is a listed peril (Windstorm and Hail). Deductible Clause 1 applies to loss "that results
        from windstorm or hail": 1% of the $180,000 Coverage A, so $1,800. Pay ACV less $1,800.""",
        traps=["Taking the $1,000 all-other-perils deductible instead of the 1% windstorm-or-hail deductible."],
        insured="Gregory Haskins", address="5102 Prairie View Dr, Plano, TX 75093", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""We had a big hailstorm yesterday afternoon, hail the size of golf balls. The roofer who came by
        says the roof is ruined and the gutters are all dented.""",
        inspection="""Inspected 17 Apr 2027. Functional hail damage on all slopes: 14-22 hits per 10x10 test square,
        fractured mats and granule loss (shingles about 7 years old). Gutters and downspouts dented
        throughout. Collateral hail marks on the AC fins and the mailbox. Occupied.""",
        extra=[nws("14 Apr 2027", 48, "1.75 in (golf ball) at 15:20, 0.4 mi from the property")]))

    out.append(claim(
        "TX-HAIL-102", "hail",
        "Hail broke two skylights and the rain that followed came in through them, soaking the living room ceiling and rug.",
        loss="2027-05-02", facts={"cause_as_reported": "Hail broke skylights", "cause": "hail", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(220000, 88000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace two skylights with flashing kits", 3800, age=12, life=25),
                  line("dwelling", "Replace water-damaged ceiling drywall, 140 SF", 1260),
                  line("dwelling", "Paint living room", 980),
                  line("personal_property", "Wool area rug", 1500, age=6, life=15)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Hail broke the skylights: covered under Windstorm and Hail. The rain carve-out (I.perils.3.b)
        doesn't bar the water damage here, because hail made the opening and the rain came in through
        it. That is exactly the exception the clause allows. Deductible Clause 1 at 1% of $220,000 is
        $2,200. Pay ACV less $2,200.""",
        traps=["Excluding the interior water damage as 'rain': hail made the opening."],
        insured="Melissa Ortega", address="909 Canyon Rim, Frisco, TX 75034", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""Hail smashed both skylights in the living room and then it poured. The ceiling is stained and the
        rug got soaked.""",
        inspection="""Inspected 5 May 2027. Both skylight domes shattered by hail (units about 12 years old); impact
        marks on the roof around them. Ceiling drywall saturated below; rug water-stained. Hail
        confirmed by the storm report. Occupied.""",
        extra=[nws("2 May 2027", 52, "1.25 in at 17:05, 0.3 mi from the property")]))

    out.append(claim(
        "TX-HAIL-103", "hail",
        "Hail damaged the vinyl siding on the north and west walls and cracked three windows.",
        loss="2027-06-01", facts={"cause_as_reported": "Hail damage to siding and windows", "cause": "hail", "damaged": ["dwelling"], **OK},
        pol=policy(160000, 64000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace vinyl siding, north and west elevations, 1,100 SF", 6600, age=10, life=30),
                  line("dwelling", "Replace three double-hung windows", 2400, age=10, life=30)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Hail damage to siding and windows is covered under Windstorm and Hail. Deductible Clause 1 at 1%
        of $160,000 is $1,600. Pay ACV less $1,600.""",
        insured="Raymond Kessler", address="1402 Wheatfield Rd, Midland, TX 79705", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""The hail punched holes in the siding on two sides of the house and cracked some windows.""",
        inspection="""Inspected 4 Jun 2027. Vinyl siding cracked and holed on the north and west elevations
        (installed about 2017); three window sashes cracked. Directional pattern consistent with a storm
        from the northwest. Occupied.""",
        extra=[nws("1 Jun 2027", 55, "1.50 in at 19:40, 0.2 mi from the property")]))

    out.append(claim(
        "TX-HAIL-104", "hail",
        "Pea-size hail. The roof shows only cosmetic granule loss, but the AC condenser fins were flattened.",
        loss="2027-03-22", facts={"cause_as_reported": "Hail", "cause": "hail", "damaged": ["dwelling"], **OK},
        pol=policy(150000, 60000, wh_pct=2, other=1000),
        estimate=[line("dwelling", "Comb and straighten AC condenser fins", 420),
                  line("dwelling", "Replace two dented gutter sections", 380, age=6, life=25)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""The hail damage is covered, but it is small: ACV about $709 against a 2% windstorm-or-hail
        deductible of $3,000. Nothing is payable. The file closes as covered, below the deductible.""",
        traps=["Including cosmetic granule loss as roof replacement.",
               "Using the $1,000 all-other-perils deductible, which would make $0 look like a payment owed."],
        insured="Joan Whitaker", address="76 Elm Grove, Sherman, TX 75090", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""We had hail last night. I don't see much damage but the AC unit looks banged up.""",
        inspection="""Inspected 25 Mar 2027. Small hail (under 0.5 in). Roof: scattered granule displacement only, no
        fractured mats; no functional roof damage. AC condenser fins flattened on the north face; two
        gutter sections dented. Occupied.""",
        extra=[nws("22 Mar 2027", 41, "0.25-0.50 in at 21:15")]))

    out.append(claim(
        "TX-HAIL-105", "hail",
        "Severe hail on a large house: full roof, all siding, windows and the patio cover. A big loss.",
        loss="2027-04-28", facts={"cause_as_reported": "Severe hail", "cause": "hail", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(320000, 128000, wh_pct=1, other=1500),
        estimate=[line("dwelling", "Tear off and replace roof, 42 squares", 29400, age=5, life=30),
                  line("dwelling", "Replace fiber-cement siding, damaged elevations, 2,200 SF", 15400, age=5, life=40),
                  line("dwelling", "Replace eight windows", 7200, age=5, life=30),
                  line("dwelling", "Replace patio cover roof panels", 3100),
                  line("personal_property", "Patio furniture", 1800, age=3, life=10)],
        decision="pay", ded="wind_hail", escalate=True,
        escalate_reason="The payment is over the $25,000 junior authority.",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""A clear hail loss, covered under Windstorm and Hail, with the 1% Clause 1 deductible ($3,200).
        The ACV payment is far above the junior authority, so it goes to a senior for sign-off.""",
        insured="Christopher and Dana Malone", address="24 Stonegate Ct, McKinney, TX 75071", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""Baseball-size hail. The roof, the siding, windows, the patio cover. It's everything.""",
        inspection="""Inspected 1 May 2027. Severe hail: roof mats fractured throughout (5-year-old roof), fiber-cement
        siding cracked and spalled on three elevations, eight windows broken, patio cover panels holed.
        Occupied.""",
        extra=[nws("28 Apr 2027", 61, "2.75 in (baseball) at 16:45, 0.1 mi from the property")]))

    out.append(claim(
        "TX-WIND-101", "wind",
        "Straight-line winds peeled shingles off the south slope; no water got in.",
        loss="2027-05-18", facts={"cause_as_reported": "Wind blew shingles off", "cause": "wind", "damaged": ["dwelling"], **OK},
        pol=policy(140000, 56000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace shingles, south slope, 9 squares", 5400, age=8, life=25),
                  line("dwelling", "Replace ridge cap, 30 LF", 360)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Wind damage to the roof covering is covered under Windstorm and Hail. Deductible Clause 1 at 1% of
        $140,000 is $1,400. Pay ACV less $1,400.""",
        insured="Luis Cardenas", address="1220 Mockingbird Ln, Brownwood, TX 76801", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""The wind was terrible yesterday and a bunch of shingles blew off the back of the house.""",
        inspection="""Inspected 21 May 2027. South slope: about 40% of tabs creased or missing, sealant strips torn
        (shingles about 8 years old); ridge cap lifted. Decking intact; no interior leak. Occupied.""",
        extra=[nws("18 May 2027", 68)]))

    out.append(claim(
        "TX-WIND-102", "wind",
        "Wind uprooted a pecan tree, which fell across the back of the house and broke through the roof of a bedroom.",
        loss="2027-06-09", facts={"cause_as_reported": "Tree blown onto house", "cause": "wind", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(198000, 79000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace broken rafters and decking, 3 squares", 4900),
                  line("dwelling", "Roof covering, affected slope, 7 squares", 4200, age=9, life=25),
                  line("dwelling", "Bedroom ceiling drywall and insulation, 200 SF", 1900),
                  line("personal_property", "Dresser and nightstand", 900, age=10, life=15)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""The wind caused the tree to fall, so the loss results from windstorm, a listed peril, and Clause 1
        applies (1% of $198,000 is $1,980). Rain that came in through the hole made by the wind-thrown
        tree would also be covered under the 3.b exception. Pay ACV less $1,980.""",
        traps=["Looking for a 'falling objects' peril: this form has none, but the wind is the cause."],
        insured="Patricia Lindgren", address="44 Live Oak Bend, Bastrop, TX 78602", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""The storm knocked over the big pecan tree in the back yard and it came down on the house. There is a
        hole in the roof over the back bedroom.""",
        inspection="""Inspected 12 Jun 2027. Healthy pecan (no rot at the root plate) uprooted by wind and resting on
        the rear roof. Three rafters broken, decking punctured over about 3 squares, roof covering
        (about 9 years old) damaged across the slope. Bedroom ceiling broken through. Occupied.""",
        extra=[nws("9 Jun 2027", 74)]))

    out.append(claim(
        "TX-WIND-103", "wind",
        "High winds ripped the roof off the front porch and threw it into the yard.",
        loss="2027-03-06", facts={"cause_as_reported": "Porch roof blew off", "cause": "wind", "damaged": ["dwelling"], **OK},
        pol=policy(116000, 46000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Rebuild porch roof framing and decking", 3600),
                  line("dwelling", "Porch roof covering, 3 squares", 1500, age=14, life=25),
                  line("dwelling", "Replace porch ceiling beadboard", 700)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Wind tore off part of the dwelling: covered under Windstorm and Hail. Clause 1 at 1% of $116,000
        is $1,160. Pay ACV less $1,160.""",
        insured="Clarence Dupree", address="317 Oak St, Orange, TX 77630", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""The wind took the whole roof off the front porch. It's lying in the yard.""",
        inspection="""Inspected 9 Mar 2027. Porch roof structure separated at the ledger and thrown about 30 ft. Framing
        sound but needs rebuilding; covering about 14 years old. Main roof undamaged. Occupied.""",
        extra=[nws("6 Mar 2027", 71)]))

    out.append(claim(
        "TX-WIND-104", "wind",
        "Wind-driven debris broke the large front picture window and a sliding door.",
        loss="2027-08-25", facts={"cause_as_reported": "Windows broken in storm", "cause": "wind", "damaged": ["dwelling"], **OK},
        pol=policy(176000, 70000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace picture window, 8 ft", 2900, age=16, life=30),
                  line("dwelling", "Replace sliding glass door", 2600, age=16, life=30)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Wind threw debris through the glass. That is direct loss from windstorm, so it's covered, and
        Clause 1 applies (1% of $176,000 is $1,760). Pay ACV less $1,760.""",
        insured="Tamara Nguyen", address="2601 Bayou Dr, Port Arthur, TX 77640", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""During the storm a piece of somebody's fence came flying and broke our front window and the patio door.""",
        inspection="""Inspected 28 Aug 2027. Picture window and sliding door glass broken; fence boards found inside.
        Units about 16 years old. No water damage beyond wet carpet, which dried. Occupied.""",
        extra=[nws("25 Aug 2027", 66)]))

    out.append(claim(
        "TX-WIND-105", "wind",
        "Wind lifted and tore the soffit and fascia along the front of the house.",
        loss="2027-10-12", facts={"cause_as_reported": "Soffit and fascia torn", "cause": "wind", "damaged": ["dwelling"], **OK},
        pol=policy(128000, 51000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace aluminum soffit, 60 LF", 1500, age=12, life=30),
                  line("dwelling", "Replace fascia board and wrap, 60 LF", 1380, age=12, life=30)],
        decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Wind damage to the dwelling. Covered. Clause 1 at 1% of $128,000 is $1,280. Pay ACV less $1,280.""",
        insured="Bettye Harlan", address="58 Sunset Blvd, Lufkin, TX 75901", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""The wind tore the trim off the front of the house under the roof.""",
        inspection="""Inspected 15 Oct 2027. Soffit panels blown out and fascia wrap peeled along the front eave (60 LF),
        about 12 years old. Fresh tears; nails pulled. Occupied.""",
        extra=[nws("12 Oct 2027", 63)]))

    out.append(claim(
        "TX-WIND-106", "wind",
        "Hurricane-force winds stripped much of the roof and broke windows; rain then poured in through the openings.",
        loss="2027-08-30", facts={"cause_as_reported": "Hurricane wind", "cause": "wind", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(210000, 84000, wh_pct=2, other=1000),
        estimate=[line("dwelling", "Replace roof decking and covering, 30 squares", 21000, age=6, life=25),
                  line("dwelling", "Replace six windows", 4800, age=6, life=30),
                  line("dwelling", "Interior drywall, insulation, paint (rain through openings)", 9600),
                  line("personal_property", "Furniture and electronics (rain through openings)", 6000, age=5, life=10)],
        decision="pay", ded="wind_hail", escalate=True,
        escalate_reason="The payment is over the $25,000 junior authority.",
        clauses=WIND + ["TFPA HO Section I, Perils Insured Against, 3.b (rain through a wind-made opening)"],
        clause_ids=["I.perils.3"],
        reasoning="""Wind stripped the roof and broke windows; the rain that came in through those wind-made openings
        is covered under the 3.b exception. Clause 1 at 2% of $210,000 is $4,200. The payment is over
        the junior authority, so it is escalated. (Storm surge or flooding would be a separate,
        excluded loss; the adjuster found no surge water here.)""",
        traps=["Excluding the interior rain damage.", "Paying without authority."],
        insured="Edgar Robichaux", address="15 Seawall Ct, Rockport, TX 78382", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""The hurricane took most of the roof and broke the windows. The rain came in everywhere.""",
        inspection="""Inspected 4 Sep 2027. About 30 squares of roof covering and decking stripped by wind (roof about 6
        years old); six windows broken by wind pressure and debris. Interior rain damage directly below
        the openings. No surge or flood line on the walls or the contents; the lot sits 22 ft above
        mean sea level. Occupied.""",
        extra=[nws("30 Aug 2027", 104)]))

    out.append(claim(
        "TX-RAIN-101", "rain",
        "Wind tore a section of shingles and underlayment off; rain came through the opening and stained the kitchen ceiling.",
        loss="2027-04-03", facts={"cause_as_reported": "Roof leak after storm", "cause": "rain", "wind_opening": True, "damaged": ["dwelling"], **OK},
        pol=policy(152000, 61000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Repair roof decking and covering, 2 squares", 1800, age=10, life=25),
                  line("dwelling", "Replace kitchen ceiling drywall, 120 SF", 1080),
                  line("dwelling", "Paint kitchen ceiling", 420)],
        decision="pay", ded="wind_hail",
        clauses=WIND + ["TFPA HO Section I, Perils Insured Against, 3.b"],
        clause_ids=["I.perils.3", "I.perils.3.b"],
        reasoning="""Rain is covered only when "the direct force of wind or hail makes an opening in the roof or wall"
        and the rain comes in through it. Here the inspector found fresh, wind-torn shingles and
        underlayment directly above the stain. Covered under Windstorm and Hail, Clause 1 (1% of
        $152,000 is $1,520). Pay ACV less $1,520.""",
        insured="Diane Kowalski", address="830 Ridgeway Dr, Kerrville, TX 78028", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""After the storm the kitchen ceiling started dripping. There's a brown stain now.""",
        inspection="""Inspected 6 Apr 2027. Section of shingles and underlayment (about 2 squares) torn away on the north
        slope, fresh tear lines, decking exposed. Kitchen ceiling stained and soft directly below.
        Wind created the opening; rain entered through it. Occupied.""",
        extra=[nws("3 Apr 2027", 64)]))

    out.append(claim(
        "TX-RAIN-102", "rain",
        "A wind-blown branch punched a hole in the wall siding; rain blew in and damaged the interior wall and carpet.",
        loss="2027-05-27", facts={"cause_as_reported": "Rain came in through hole in wall", "cause": "rain", "wind_opening": True, "damaged": ["dwelling"], **OK},
        pol=policy(134000, 54000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Repair siding and sheathing, 20 SF", 650),
                  line("dwelling", "Replace wet drywall and insulation, 60 SF", 720),
                  line("dwelling", "Replace carpet and pad, 160 SF", 1440, age=5, life=10)],
        decision="pay", ded="wind_hail",
        clauses=WIND + ["TFPA HO Section I, Perils Insured Against, 3.b"],
        clause_ids=["I.perils.3", "I.perils.3.b"],
        reasoning="""Wind threw the branch that made the opening in the wall, and rain came in through it. That is
        the 3.b exception, so the loss is covered with the Clause 1 deductible (1% of $134,000 is
        $1,340). Pay ACV less $1,340.""",
        insured="Stanley Opara", address="2715 Glenwood Ave, Bryan, TX 77803", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""A branch came through the side of the house in the storm and the rain blew in all night.""",
        inspection="""Inspected 30 May 2027. Branch-sized hole through the siding and sheathing on the west wall; wet
        drywall and insulation behind it and a saturated carpet below (carpet about 5 years old).
        Occupied.""",
        extra=[nws("27 May 2027", 58)]))

    out.append(claim(
        "TX-RAIN-103", "rain",
        "Hail cracked a roof vent boot; rain ran down through the crack into the hall closet and ceiling.",
        loss="2027-06-15", facts={"cause_as_reported": "Leak after hailstorm", "cause": "rain", "wind_opening": True, "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(148000, 59000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace three vent boots and surrounding shingles", 900),
                  line("dwelling", "Replace hall ceiling drywall, 80 SF", 760),
                  line("dwelling", "Paint hall", 350),
                  line("personal_property", "Linens and stored clothing, hall closet", 600, age=3, life=6)],
        decision="pay", ded="wind_hail",
        clauses=WIND + ["TFPA HO Section I, Perils Insured Against, 3.b"],
        clause_ids=["I.perils.3", "I.perils.3.b"],
        reasoning="""The 3.b exception covers rain through an opening made by "wind or hail", so a hail-cracked vent
        boot counts. Covered with the Clause 1 deductible (1% of $148,000 is $1,480). The ACV of the loss
        is about $2,310, so about $830 is payable.""",
        traps=["Reading 3.b as wind-only: it says wind or hail."],
        insured="Maribel Acosta", address="401 Cottonwood Dr, Odessa, TX 79761", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""Since the hail last week water has been coming through the ceiling in the hallway closet.""",
        inspection="""Inspected 18 Jun 2027. Three plastic vent boots cracked with fresh hail impact marks; water
        tracking down the vent pipe into the hall ceiling and closet. Hail on 15 Jun confirmed by storm
        report. Occupied.""",
        extra=[nws("15 Jun 2027", 47, "1.00 in at 18:30, 0.5 mi from the property")]))

    out.append(claim(
        "TX-HAIL-106", "hail",
        "Hail damaged the roof; a supplemental claim after the roofer found more damaged decking. An earlier payment was already made.",
        loss="2027-04-14", facts={"cause_as_reported": "Hail - supplement", "cause": "hail", "damaged": ["dwelling"], **OK},
        pol=policy(170000, 68000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Tear off and replace shingle roof, 22 squares", 13200, age=6, life=30),
                  line("dwelling", "Replace hail-split decking found at tear-off, 10 sheets", 1100)],
        prior=8000, decision="pay", ded="wind_hail",
        clauses=WIND, clause_ids=["I.perils.3"],
        reasoning="""Same covered hail loss, now with the hidden decking damage added. The full ACV is $11,660; less
        the 1% Clause 1 deductible ($1,700) that is $9,960. $8,000 was paid on the first estimate, so
        the supplement owes $1,960.""",
        traps=["Taking the deductible a second time on the supplement.", "Paying the full amount again without crediting the $8,000."],
        insured="Howard Pruett", address="7 Meadowlark Ln, Allen, TX 75002", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""Supplement request: when the roofer tore off the old shingles he found split decking boards.""",
        inspection="""Re-inspected 3 May 2027 during the tear-off. Ten sheets of decking split by hail impacts, visible
        only once the shingles came off. Original payment $8,000 issued 26 Apr 2027. Occupied.""",
        events={"notice_received": "2027-04-15", "acknowledged": "2027-04-18", "_as_of": "2027-05-05"}))

    return out
