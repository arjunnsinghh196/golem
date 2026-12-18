"""Theft (from the residence premises), vandalism by non-residents, and vehicles not driven by occupants."""

from gen_common import claim, line, policy

OK = {"sudden": True, "vacant_days": 0, "intentional": False}
THEFT = ["TFPA HO Section I, Perils Insured Against, 8 (Theft)"]


def police(no: str, body: str) -> tuple[str, str]:
    return ("police-report", f"POLICE INCIDENT REPORT {no}\n{body}")


def scenarios():
    out = []

    out.append(claim(
        "TX-THEFT-101", "theft",
        "Daytime burglary through a forced back door. TV, laptop and a game console taken.",
        loss="2027-02-24", facts={"cause_as_reported": "Burglary", "cause": "theft", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(146000, 58000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace back entry door, frame and lockset", 1150, age=9, life=30),
                  line("personal_property", "55-inch television", 650, age=2, life=7),
                  line("personal_property", "Laptop computer", 1100, age=1, life=5),
                  line("personal_property", "Game console and controllers", 550, age=2, life=6)],
        decision="pay", ded="all_other",
        clauses=THEFT, clause_ids=["I.perils.8"],
        reasoning="""Theft from the residence premises, with a police report and forced entry. None of the theft
        carve-outs (property at another residence, left in an unlocked vehicle, building materials away
        from the premises) applies. The broken door is direct loss to the dwelling from the theft.
        Pay ACV less $1,000.""",
        insured="Jamal Whitley", address="3920 Prairie Dove Ln, Fort Worth, TX 76123", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""We came home from work and the back door was kicked in. The TV, my laptop and the PlayStation were
        gone. We called the police.""",
        inspection="""Inspected 26 Feb 2027. Back door split at the strike, frame broken (door about 9 years old).
        Mounting bracket on the living room wall empty. Police report FWPD-27-08811. Receipts provided
        for the laptop and console. Occupied.""",
        extra=[police("FWPD-27-08811", "24 Feb 2027. Residential burglary, forced entry at rear door. Items reported stolen: TV, laptop, game console. No suspects.")]))

    out.append(claim(
        "TX-THEFT-102", "theft",
        "Burglary while the family was at church. Jewelry, cash and a tablet taken; a bedroom window was broken to get in.",
        loss="2027-03-21", facts={"cause_as_reported": "Burglary", "cause": "theft", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(188000, 75000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace broken bedroom window", 620, age=11, life=30),
                  line("personal_property", "Gold necklace, wedding ring set, two watches", 6800, special="jewelry_theft"),
                  line("personal_property", "Cash kept in the dresser", 400, special="money"),
                  line("personal_property", "Tablet", 480, age=2, life=5)],
        decision="pay", ded="all_other",
        clauses=THEFT + ["TFPA HO Coverage B, Special Limits of Liability, 1 (money $100) and 3 (jewelry, watches, furs by theft $500)"],
        clause_ids=["I.perils.8"],
        reasoning="""A covered theft from the home. But Coverage B's special limits cap two categories for "each loss":
        jewelry and watches stolen are limited to $500 total (special limit 3) and money to $100
        (special limit 1). So $6,800 of jewelry pays $500 and $400 cash pays $100. The window and the
        tablet are paid at ACV. The $500 deductible comes off the total.""",
        traps=["Paying the full $6,800 of jewelry: TFPA caps theft of jewelry and watches at $500.",
               "Paying the full $400 cash: money is capped at $100."],
        insured="Yolanda Pierce", address="1517 Hackberry St, Longview, TX 75604", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""Someone broke the bedroom window while we were at church and took my jewelry box, the money in the
        dresser and the kids' tablet.""",
        inspection="""Inspected 24 Mar 2027. Bedroom window broken from outside (about 11 years old). Jewelry box and
        dresser drawer emptied. Appraisal copies provided for the necklace and ring set; total jewelry
        and watches claimed $6,800. Cash claimed $400. Police report LPD-27-1932. Occupied.""",
        extra=[police("LPD-27-1932", "21 Mar 2027, 10:00-13:00. Burglary of a residence via a broken window. Reported stolen: jewelry, watches, cash, tablet.")]))

    out.append(claim(
        "TX-THEFT-103", "theft",
        "Tools stolen from the attached garage after someone pried the side door.",
        loss="2027-05-05", facts={"cause_as_reported": "Tools stolen from garage", "cause": "theft", "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(162000, 65000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace garage side door and jamb", 780, age=15, life=30),
                  line("personal_property", "Cordless tool set (drill, saw, impact driver)", 900, age=3, life=8),
                  line("personal_property", "Table saw", 1100, age=5, life=15),
                  line("personal_property", "Rolling tool chest and hand tools", 1300, age=6, life=20)],
        decision="pay", ded="all_other",
        clauses=THEFT, clause_ids=["I.perils.8"],
        reasoning="""Theft from the attached garage is theft from the residence premises. The tools are household
        personal property (the insured is not a contractor), so the business property limit doesn't
        apply. Pay ACV less $1,000.""",
        traps=["Applying the $2,500 business property limit to a hobbyist's tools."],
        insured="Dwayne Mercer", address="66 Redbud Ct, Georgetown, TX 78626", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""Somebody pried open the garage side door overnight and took my power tools and the table saw.""",
        inspection="""Inspected 7 May 2027. Pry marks on the side door; jamb split. Tool wall and bench emptied. The
        insured works as a schoolteacher; tools are for home projects. Police report GPD-27-5521. Occupied.""",
        extra=[police("GPD-27-5521", "5 May 2027. Burglary of an attached garage; forced side door. Reported stolen: power tools, table saw, tool chest.")]))

    out.append(claim(
        "TX-THEFT-104", "theft",
        "Two bicycles taken from the back porch of the home.",
        loss="2027-06-19", facts={"cause_as_reported": "Bikes stolen", "cause": "theft", "damaged": ["personal_property"], **OK},
        pol=policy(119000, 48000, wh_pct=1, other=500),
        estimate=[line("personal_property", "Adult mountain bike", 900, age=3, life=10),
                  line("personal_property", "Child's bicycle", 260, age=1, life=5)],
        decision="pay", ded="all_other",
        clauses=THEFT, clause_ids=["I.perils.8"],
        reasoning="""Bicycles taken from the porch of the residence premises: theft, covered. Pay ACV less $500.""",
        insured="Courtney Ellis", address="208 Pinecone Way, Huntsville, TX 77340", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""Both of our bikes were stolen off the back porch last night.""",
        inspection="""Inspected 21 Jun 2027 (by phone and photos). Bikes kept on the screened back porch; screen door
        latch broken. Police report HPD-27-3307. Purchase receipts provided. Occupied.""",
        extra=[police("HPD-27-3307", "19 Jun 2027. Theft of two bicycles from a residential porch.")]))

    out.append(claim(
        "TX-THEFT-105", "theft",
        "A home-based photographer's camera gear and business laptop stolen in a burglary.",
        loss="2027-07-08", facts={"cause_as_reported": "Burglary - camera equipment", "cause": "theft", "damaged": ["personal_property"], **OK},
        pol=policy(175000, 70000, wh_pct=1, other=1000),
        estimate=[line("personal_property", "Professional camera bodies and lenses (business use)", 5200, age=2, life=6, special="business"),
                  line("personal_property", "Business laptop", 1400, age=1, life=5, special="business"),
                  line("personal_property", "Family television", 800, age=3, life=7)],
        decision="pay", ded="all_other",
        clauses=THEFT + ["TFPA HO Coverage B, Special Limits of Liability, 4 (business property $2,500)"],
        clause_ids=["I.perils.8"],
        reasoning="""A covered theft from the home. The camera gear and laptop are used in the insured's photography
        business, so special limit 4 caps "business property" at $2,500 for the loss, and their ACV
        (about $4,587) pays $2,500. The family TV is ordinary personal property at ACV. Less the $1,000
        deductible.""",
        traps=["Paying the business equipment in full.",
               "Denying the business equipment outright: it is covered, only limited (it was on the premises and is not stock for sale)."],
        insured="Natalie Brennan", address="1012 Gardenia Dr, Sugar Land, TX 77479", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""Somebody broke in and took all my camera equipment, my work laptop and the TV. I'm a wedding
        photographer and I work from home.""",
        inspection="""Inspected 10 Jul 2027. Forced entry at the front door (repaired by the insured, not claimed).
        Home office used for the insured's photography business; camera bodies, lenses and laptop
        listed on the business's depreciation schedule. Police report SLPD-27-2204. Occupied.""",
        extra=[police("SLPD-27-2204", "8 Jul 2027. Residential burglary. Reported stolen: camera equipment, laptop, television.")]))

    out.append(claim(
        "TX-VANDAL-101", "vandalism",
        "Unknown teenagers spray-painted the front of the house and broke two windows overnight.",
        loss="2027-10-31", facts={"cause_as_reported": "Vandalism", "cause": "vandalism", "by_resident": False, "damaged": ["dwelling"], **OK},
        pol=policy(132000, 53000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Remove graffiti and repaint front elevation", 1450),
                  line("dwelling", "Replace two front windows", 1300, age=18, life=30)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 6 (Vandalism and Malicious Mischief)"],
        clause_ids=["I.perils.6"],
        reasoning="""Vandalism by strangers is covered. The carve-out applies only to damage by "you, a roomer,
        tenant, or any other person regularly staying at the residence premises" for more than 30 days.
        Pay ACV less $500.""",
        insured="Irma Salinas", address="725 Juniper St, Laredo, TX 78040", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""On Halloween night someone spray-painted the front of our house and broke two windows.""",
        inspection="""Inspected 3 Nov 2027. Spray paint across the front siding and door; two front windows broken
        (about 18 years old). Police report LPD-27-9910; suspects unknown juveniles. Occupied.""",
        extra=[police("LPD-27-9910", "31 Oct 2027. Criminal mischief to a residence: graffiti and broken windows. Suspects: unknown juveniles.")]))

    out.append(claim(
        "TX-VANDAL-102", "vandalism",
        "An ex-partner who never lived at the home smashed the front door glass and a window after an argument.",
        loss="2027-08-14", facts={"cause_as_reported": "Ex-boyfriend broke windows", "cause": "vandalism", "by_resident": False, "damaged": ["dwelling"], **OK},
        pol=policy(124000, 50000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace front door glass insert", 640),
                  line("dwelling", "Replace living room window", 720, age=10, life=30)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 6 (Vandalism and Malicious Mischief)"],
        clause_ids=["I.perils.6"],
        reasoning="""Malicious damage by someone who does not live at the home and never stayed there for over 30
        days. The resident carve-out doesn't apply, so it's covered. Pay ACV less $500.""",
        traps=["Treating the ex-partner as a resident without checking: he never lived there (lease and statement)."],
        insured="Shonda Graves", address="40 Rosewood Ct, Texarkana, TX 75503", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""My ex came by and when I wouldn't let him in he smashed the glass in the front door and the window.""",
        inspection="""Inspected 16 Aug 2027. Door glass insert and one window broken from outside. The insured lives
        alone (lease in her name only); the ex-partner has his own address per the police report.
        Police report TPD-27-6034. Occupied.""",
        extra=[police("TPD-27-6034", "14 Aug 2027. Criminal mischief; suspect identified, resides at a separate address in Texarkana. Damage: front door glass, window.")]))

    out.append(claim(
        "TX-VANDAL-103", "vandalism",
        "Someone shot out three windows with a pellet gun from the street.",
        loss="2027-09-03", facts={"cause_as_reported": "Windows shot out", "cause": "vandalism", "by_resident": False, "damaged": ["dwelling"], **OK},
        pol=policy(143000, 57000, wh_pct=1, other=500),
        estimate=[line("dwelling", "Replace three windows", 1950, age=12, life=30)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 6 (Vandalism and Malicious Mischief)"],
        clause_ids=["I.perils.6"],
        reasoning="""Malicious mischief by an unknown person. Covered. Pay ACV less $500.""",
        insured="Ronald Becerra", address="1880 Palo Verde Dr, El Paso, TX 79936", adjuster="Priya Raman (licensed adjuster, practice)",
        fnol="""Three of our windows have little holes and cracks. Police think it was a pellet gun from a car.""",
        inspection="""Inspected 6 Sep 2027. Three windows with pellet impact holes and radial cracks (about 12 years
        old). Similar damage reported on the same street. Police report EPPD-27-7120. Occupied.""",
        extra=[police("EPPD-27-7120", "3 Sep 2027. Criminal mischief, several residences; windows damaged by pellet gun fired from a vehicle.")]))

    out.append(claim(
        "TX-VEHICLE-101", "vehicle",
        "A neighbor's car rolled out of their driveway and into the insured's garage door.",
        loss="2027-01-30", facts={"cause_as_reported": "Neighbor's car hit garage", "cause": "vehicle", "vehicle_of_occupant": False, "damaged": ["dwelling"], **OK},
        pol=policy(155000, 62000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Replace overhead garage door", 1800, age=8, life=20),
                  line("dwelling", "Repair door jamb and brick return", 900)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 5 (Aircraft and Vehicles)"],
        clause_ids=["I.perils.5"],
        reasoning="""Vehicle damage is covered unless the vehicle is "owned or operated by an occupant of the
        residence premises". The neighbor does not live here. Pay ACV less $1,000; subrogate against the
        neighbor's auto insurer.""",
        insured="Phyllis Kaminski", address="512 Briar Patch Ln, Cedar Park, TX 78613", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""My neighbor's car rolled down his driveway, across the street and into my garage door.""",
        inspection="""Inspected 2 Feb 2027. Garage door panels caved in (door about 8 years old), jamb and brick return
        cracked. Vehicle owned by the neighbor at 515 Briar Patch Ln. Occupied.""",
    ))

    out.append(claim(
        "TX-VEHICLE-102", "vehicle",
        "A delivery truck backed into the corner of the house, crushing the eave and cracking the brick.",
        loss="2027-04-19", facts={"cause_as_reported": "Delivery truck hit house", "cause": "vehicle", "vehicle_of_occupant": False, "damaged": ["dwelling"], **OK},
        pol=policy(168000, 67000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Rebuild brick corner, 40 SF", 2600),
                  line("dwelling", "Repair eave framing, soffit and fascia", 1400),
                  line("dwelling", "Gutter section", 260, age=10, life=25)],
        decision="pay", ded="all_other",
        clauses=["TFPA HO Section I, Perils Insured Against, 5 (Aircraft and Vehicles)"],
        clause_ids=["I.perils.5"],
        reasoning="""A third party's vehicle hit the dwelling: covered under Aircraft and Vehicles. Pay ACV less
        $1,000 and subrogate against the delivery company.""",
        insured="Anthony Russo", address="2290 Copper Creek Dr, Leander, TX 78641", adjuster="Marcus Hale (licensed adjuster, practice)",
        fnol="""A box truck delivering to the house next door backed into the corner of my house.""",
        inspection="""Inspected 21 Apr 2027. Brick veneer displaced at the northeast corner (about 40 SF), eave framing
        crushed, gutter bent. Driver's company and plate recorded in the police report CPPD-27-1180.
        Occupied.""",
        extra=[police("CPPD-27-1180", "19 Apr 2027. Commercial vehicle (box truck) struck a residence while reversing. Driver cited.")]))

    out.append(claim(
        "TX-VEHICLE-103", "vehicle",
        "A drunk driver crashed through the front wall into the living room. Structural repair to the front of the house.",
        loss="2027-11-20", facts={"cause_as_reported": "Car drove into house", "cause": "vehicle", "vehicle_of_occupant": False, "damaged": ["dwelling", "personal_property"], **OK},
        pol=policy(214000, 86000, wh_pct=1, other=1000),
        estimate=[line("dwelling", "Shore and rebuild front wall framing, 18 LF", 11800),
                  line("dwelling", "Brick veneer, front elevation", 7400),
                  line("dwelling", "Replace front window and door assembly", 3900, age=14, life=30),
                  line("dwelling", "Interior drywall, flooring and paint, living room", 6200),
                  line("personal_property", "Sofa, coffee table, bookshelf", 2600, age=6, life=15)],
        decision="pay", ded="all_other", escalate=True,
        escalate_reason="The payment is over the $25,000 junior authority.",
        clauses=["TFPA HO Section I, Perils Insured Against, 5 (Aircraft and Vehicles)"],
        clause_ids=["I.perils.5"],
        reasoning="""A stranger's vehicle hit the house, so it's covered under Aircraft and Vehicles. ACV less $1,000
        is over the junior authority, so a senior signs off. Subrogate against the driver's auto carrier.""",
        insured="Marjorie Tellez", address="3 Fairway Cir, New Braunfels, TX 78130", adjuster="Lena Okafor (licensed adjuster, practice)",
        fnol="""A car came off the road and crashed right through the front of our house into the living room. The
        police arrested the driver for DWI.""",
        inspection="""Inspected 23 Nov 2027. Vehicle entered through the front wall: 18 LF of wall framing broken, brick
        veneer collapsed, window and door assembly destroyed, living room finishes and furniture
        damaged. Structural engineer letter on file. Driver not a resident. Occupied.""",
        extra=[police("NBPD-27-8890", "20 Nov 2027, 01:35. Single-vehicle crash into a residence. Driver arrested for DWI. Driver's address: San Antonio.")]))

    return out
