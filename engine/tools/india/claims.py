"""The Indian claims, by group. Amounts are worked by tools/india/arith.py; the reasoning is mine,
from the Bharat Griha Raksha wording and the IRDAI 2024 Master Circular."""

from __future__ import annotations

from datetime import date

import arith
from gen import OK, THEFT_OK, bgr, claim, line, timeline

MICHAUNG = "2023-12-04"
BIPARJOY = "2023-06-16"


def michaung() -> list[dict]:
    out = []
    out.append(claim(
        "IN-FLOOD-101", "flood", "Michaung floodwater stood a metre deep in a ground-floor flat in Velachery for two days.",
        district="Chennai", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=4000000),
        estimate=[line("dwelling", "Re-plaster and repaint walls to 1.2 m, three rooms", 145000),
                  line("dwelling", "Replace swollen teak doors and frames (4)", 96000),
                  line("dwelling", "Architect's inspection and certificate", 11000, special_limit="professional_fees"),
                  line("personal_property", "Refrigerator, washing machine, sofa set", 118000)],
        decision="pay", clause_ids=["B.5", "D.2.b"],
        reasoning="""Flood and inundation are insured events (B.5), unlike on a US homeowners form. The building is
          paid at repair cost with no depreciation and no excess (C.5.a); the architect's fee is within 5% of the
          Rs 2,41,000 building claim (C.5.f.i). No contents sum insured was declared, so the built-in contents cover
          of 20% of the building sum insured applies (D.2.b). Rs 4,70,000 in all.""",
        events=timeline("2023-12-06", report=12), as_of="2024-01-10",
        insured="Lakshmi Narayanan", address="Flat G2, 14 Vijaya Nagar 3rd Main Road, Velachery",
        intimation="Floodwater entered the flat on the night of 3 December and stood about a metre deep until the "
                   "6th. Walls, doors and the furniture and appliances on the floor are damaged.",
        survey="Water line at 1.1 m on all walls. Plaster delaminated, doors swollen and jammed, appliances "
               "water-logged and beyond economical repair. Damage consistent with inundation; no pre-existing defects.",
        imd=("IMD-2023-MICHAUNG-CHN-R",),
        traps=["Applying a US flood exclusion: flood is an insured event under B.5.",
               "Taking depreciation or an excess: Bharat Griha Raksha has neither."]))
    out.append(claim(
        "IN-FLOOD-102", "flood", "Michaung flood in Madipakkam: car in the stilt parking and the ground floor damaged.",
        district="Chennai", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=3500000, contents=500000),
        estimate=[line("dwelling", "Ground-floor flooring and skirting, re-lay vitrified tiles", 168000),
                  line("dwelling", "Electrical rewiring to 1.5 m", 54000),
                  line("dwelling", "Debris and silt removal", 6000, special_limit="debris_removal"),
                  line("personal_property", "Hatchback car in stilt parking, engine flooded", 310000,
                       special_limit="excluded_property"),
                  line("personal_property", "Beds, wardrobe, television", 92000)],
        decision="pay", clause_ids=["B.5", "F.6", "C.5.f.ii"],
        reasoning="""Flood is covered (B.5). Vehicles are excluded property (F.6): the car belongs on a motor policy, so
          nothing is paid for it here. Debris removal is capped at 2% of the Rs 2,22,000 building claim, Rs 4,440
          (C.5.f.ii). Pay Rs 2,22,000 + Rs 4,440 + Rs 92,000 = Rs 3,18,440.""",
        events=timeline("2023-12-07", report=11), as_of="2024-01-12",
        insured="Arvind Subramaniam", address="Plot 22, Ram Nagar North Extension, Madipakkam",
        intimation="The ground floor and the stilt parking flooded on 4 December. The car would not start; "
                   "flooring, wiring and furniture are damaged.",
        survey="Silt deposit across the ground floor; tiles hollow; wiring below 1.5 m shorted. The car was in "
               "the stilt parking: a motor-policy matter. Debris removal invoiced at Rs 6,000.",
        imd=("IMD-2023-MICHAUNG-CHN-R",),
        traps=["Paying the car: vehicles are excluded property under F.6.",
               "Paying debris removal in full: it is capped at 2% of the claim (C.5.f.ii)."]))
    out.append(claim(
        "IN-FLOOD-103", "flood", "Michaung flood in Avadi: gold jewellery lost with the steel almirah; no Valuable Contents cover.",
        district="Tiruvallur", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["personal_property"], **OK},
        pol=bgr(building=2800000),
        estimate=[line("personal_property", "Steel almirah, cot, mattresses, mixer-grinder", 64000),
                  line("personal_property", "Gold chain and bangles, 48 g", 290000, special_limit="valuables")],
        decision="pay", clause_ids=["B.5", "D.1"],
        reasoning="""Flood is covered (B.5) and the household contents are paid. Jewellery is Valuable Contents, covered
          only under the optional cover (D.1, E.1.a), which was not bought: nothing is paid for it. Pay Rs 64,000.""",
        events=timeline("2023-12-06", report=9, decide=4), as_of="2024-01-05",
        insured="Selvi Murugan", address="No. 7, Kamaraj Street, Avadi",
        intimation="The house flooded on 4 December. The almirah fell and the jewellery box inside was lost in "
                   "the water.",
        survey="Contents damaged by flood water to 0.9 m. Insured states 48 g of gold jewellery was lost; no "
               "Valuable Contents cover on the schedule.",
        imd=("IMD-2023-MICHAUNG-TVL-R",),
        traps=["Paying jewellery under General Contents: it is Valuable Contents (D.1)."]))
    out.append(claim(
        "IN-FLOOD-104", "flood", "Michaung flood in Ponneri: silverware damaged; Valuable Contents cover of Rs 2 lakh.",
        district="Tiruvallur", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["personal_property"], **OK},
        pol=bgr(building=3000000, valuables=200000),
        estimate=[line("personal_property", "Wooden furniture, dining set", 88000),
                  line("personal_property", "Silver pooja vessels and lamps, repair and replacement", 236000,
                       special_limit="valuables")],
        decision="pay", clause_ids=["B.5", "E.1.a"],
        reasoning="""Flood is covered (B.5). The silver is Valuable Contents, covered here at the agreed value of
          Rs 2,00,000 (E.1.a); the Rs 36,000 above it is not paid. Pay Rs 88,000 + Rs 2,00,000 = Rs 2,88,000.""",
        events=timeline("2023-12-05", report=8, decide=5), as_of="2024-01-03",
        insured="Padmini Raghavan", address="12 Thiruvottiyur High Road, Ponneri",
        intimation="Flood water entered on 4 December; furniture and the silver pooja items are damaged.",
        survey="Silver tarnished and dented by debris in the flood; valuation certificate on file for Rs 2 lakh.",
        imd=("IMD-2023-MICHAUNG-TVL-R",)))
    out.append(claim(
        "IN-FLOOD-105", "theft", "Looting in Tambaram two days after Michaung, while the family was evacuated.",
        district="Chengalpattu", region="Tamil Nadu", loss="2023-12-06",
        facts={"cause": "theft", "damaged": ["personal_property"], "theft_after_insured_event": True, **THEFT_OK, **OK},
        pol=bgr(building=2500000, contents=400000),
        estimate=[line("personal_property", "LED television, laptop, gas stove", 96000)],
        decision="pay", clause_ids=["B.14"],
        reasoning="""Theft is an insured event only within 7 days of, and caused by, an insured event (B.14). The house
          was flooded on 4 December and left empty when the family was evacuated; the theft on the 6th followed
          from the flood. Pay Rs 96,000.""",
        events=timeline("2023-12-08", report=10, decide=5), as_of="2024-01-05",
        insured="Karthik Rajan", address="5 Gandhi Road, West Tambaram",
        intimation="We left the house on 4 December when the water rose. On the 6th the neighbours saw the door "
                   "broken open. Police complaint given.",
        survey="Forced entry through the flooded rear door; FIR registered on 7 Dec 2023. The theft followed the "
               "evacuation forced by the flood.",
        imd=("IMD-2023-MICHAUNG-CGL-R",),
        extra_docs={"05-fir.txt": "FIRST INFORMATION REPORT (practice copy)\nPolice station: Tambaram (fictional entry)\n"
                                  "Date: 07 Dec 2023\nHouse broken into while the occupants were evacuated during the "
                                  "floods; television, laptop and gas stove stolen."},
        traps=["Denying as a plain burglary: theft within 7 days of the flood, caused by it, is covered (B.14)."]))
    out.append(claim(
        "IN-FLOOD-106", "theft", "A burglary in Pallikaranai three weeks after Michaung: not tied to the flood.",
        district="Chennai", region="Tamil Nadu", loss="2023-12-27",
        facts={"cause": "theft", "damaged": ["personal_property"], "theft_after_insured_event": False, **THEFT_OK, **OK},
        pol=bgr(building=3200000, contents=600000),
        estimate=[line("personal_property", "Laptop, camera, cash Rs 20,000", 150000)],
        decision="deny", clause_ids=["B.14"],
        reasoning="""Theft is covered only within 7 days of, and caused by, an insured event (B.14). This burglary was
          23 days after the flood and had nothing to do with it. A plain burglary needs a separate burglary
          cover. Deny, citing B.14.""",
        events=timeline("2023-12-28", report=8, decide=4, pay=None), as_of="2024-01-20",
        insured="Deepa Krishnan", address="31 Sabari Salai, Pallikaranai",
        intimation="Burglars entered through the balcony while we were away for the weekend.",
        survey="Burglary on 27 Dec 2023. The flat was dry and occupied after the floods; no link to the flood.",
        flags={"claim_rejected": True},
        traps=["Paying because the policy 'covers theft': only theft after an insured event (B.14)."]))
    out.append(claim(
        "IN-FLOOD-107", "flood", "Michaung flood in Kancheepuram: a contents claim settled late, with a late survey report.",
        district="Kancheepuram", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["personal_property"], **OK},
        pol=bgr(contents=300000),
        estimate=[line("personal_property", "Cots, mattresses, refrigerator, books", 160000)],
        decision="pay", clause_ids=["B.5"],
        reasoning=f"""Flood is covered (B.5): pay Rs 1,60,000. The surveyor, appointed 7 Dec, reported on 5 Jan, 14 days
          past the 15-day limit: Rs 500 a day, Rs 7,000, is payable to the claimant (V.4.4). The decision was due
          7 days after the 15th day from appointment, 29 Dec, but went out on 20 Jan and payment on 10 Feb, so
          interest at the Bank Rate (6.75%) plus 2% runs from intimation on 6 Dec to payment:
          Rs {arith.interest(date(2023, 12, 6), date(2024, 2, 10), 160000)} (V.3.ii). Both are owed without being
          asked; a senior confirms them.""",
        events={"notice_received": "2023-12-06", "surveyor_appointed": "2023-12-07",
                "survey_report_received": "2024-01-05", "decision_sent": "2024-01-20", "paid": "2024-02-10"},
        as_of="2024-02-15", insured="Meenakshi Sundaram (tenant)", address="Door 9, Gandhi Nagar, Kancheepuram",
        intimation="Flood water entered our rented house on 4 December and damaged our things.",
        survey="Contents damaged by flood water to 0.6 m; assessed at Rs 1,60,000. Report delayed by surveyor workload.",
        imd=("IMD-2023-MICHAUNG-KPM-R",), escalate=True, triggers=["missed_deadline", "statutory_interest"],
        delay_money=arith.survey_penalty(date(2023, 12, 7), date(2024, 1, 5))
        + arith.interest(date(2023, 12, 6), date(2024, 2, 10), 160000),
        grounded_in=["IRDAI Master Circular 2024, Part C, V.3.ii and V.4.4"],
        traps=["Waiting for the policyholder to ask for interest: IRDAI requires it paid suo motu."]))
    out.append(claim(
        "IN-FLOOD-108", "flood", "An ECR beach house near Mahabalipuram, used at weekends, flooded in Michaung.",
        district="Chengalpattu", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["dwelling"], **{**OK, "use": "holiday_home"}},
        pol=bgr(building=6000000),
        estimate=[line("dwelling", "Flooring, doors and plaster, ground floor", 410000)],
        decision="deny", clause_ids=["C.3.b.i"],
        reasoning="""Flood is an insured event, but the policy pays only for a home used as a residence; it will not pay
          if the building is used as a holiday home (C.3.b.i). The owners live in Bengaluru and use the house at
          weekends. Deny, citing C.3.b.i.""",
        events=timeline("2023-12-08", report=12, decide=None), as_of="2024-01-02",
        insured="Rohan Mehta", address="Plot 4, ECR, Kovalam (Chengalpattu)",
        intimation="Our beach house on ECR flooded during the cyclone. We visit at weekends.",
        survey="Unoccupied weekend house; owners resident in Bengaluru. Flood damage to the ground floor.",
        imd=("IMD-2023-MICHAUNG-CGL-R",), flags={"claim_rejected": True},
        traps=["Paying because flood is covered: the home must be a residence (C.3)."]))
    out.append(claim(
        "IN-FLOOD-109", "flood", "Michaung flood in Saidapet: the building is insured well below its value; underinsurance is waived.",
        district="Chennai", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["dwelling", "other_structures"], **OK},
        pol=bgr(building=1500000),
        estimate=[line("dwelling", "Ground-floor plaster, flooring and doors", 285000),
                  line("dwelling", "Compound wall section collapsed", 62000)],
        decision="pay", clause_ids=["B.5", "I", "C.2.b.ii"],
        reasoning="""Flood is covered (B.5); the compound wall is part of the building (C.2.b.ii). The surveyor values the
          house at about Rs 45 lakh against a Rs 15 lakh sum insured, but underinsurance does not apply to this
          policy (Clause I): the partial loss is paid in full. Pay Rs 3,47,000.""",
        events=timeline("2023-12-06", report=11, decide=None), as_of="2024-01-08",
        insured="Shanthi Gopal", address="44 Jones Road, Saidapet",
        intimation="Floodwater from the Adyar river entered the house; part of the compound wall fell.",
        survey="Construction value about Rs 45 lakh against a sum insured of Rs 15 lakh. Damage assessed at "
               "Rs 3,47,000 including the compound wall.",
        imd=("IMD-2023-MICHAUNG-CHN-R",),
        traps=["Applying average (15/45 of the loss): Clause I waives underinsurance."]))
    out.append(claim(
        "IN-FLOOD-110", "flood", "Michaung flood in Mudichur: a large loss above the building sum insured.",
        district="Chengalpattu", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["dwelling"], **OK},
        pol=bgr(building=1000000),
        estimate=[line("dwelling", "Structural repairs, flooring, doors, wiring and plaster, whole ground floor", 1240000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""Flood is covered (B.5). The repair cost of Rs 12,40,000 is above the Rs 10,00,000 building sum
          insured, which is the most the policy pays (C.5.c). Rs 10,00,000 is over the handler's Rs 5 lakh
          authority, so a senior signs it.""",
        events=timeline("2023-12-06", report=13, decide=None), as_of="2024-01-10",
        insured="Vijay Anand", address="18 Lakshmi Nagar, Mudichur",
        intimation="Water stood 1.5 m deep for four days; the ground floor needs rebuilding.",
        survey="Severe damage to the ground floor; repair estimate Rs 12,40,000 against a Rs 10 lakh sum insured.",
        imd=("IMD-2023-MICHAUNG-CGL-R",), escalate=True, triggers=["over_authority"]))
    out.append(claim(
        "IN-FLOOD-111", "flood", "Michaung flood reported three months late; the delay did not add to the loss.",
        district="Chennai", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["dwelling"], **OK},
        pol=bgr(building=2200000),
        estimate=[line("dwelling", "Plaster and paint to 1 m, kitchen platform re-tiling", 132000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""Flood is covered (B.5). The policyholder reported in March, away for a family emergency. The circular
          bars rejecting a claim for delayed intimation (V.1.ii) or for a delay that did not increase the loss
          (V.4.6); the surveyor finds it did not. Pay Rs 1,32,000.""",
        events=timeline("2024-03-04", report=9, decide=None), as_of="2024-03-25",
        insured="Farida Begum", address="3 Thirumalai Street, Kodambakkam",
        intimation="I was in Hyderabad with my mother from November to March. Neighbours told me the house flooded.",
        survey="Old water line at 0.9 m; damage consistent with the December floods; the delay has not worsened it.",
        imd=("IMD-2023-MICHAUNG-CHN-R",),
        grounded_in=["IRDAI Master Circular 2024, Part C, V.1.ii and V.4.6"],
        traps=["Rejecting for late intimation: IRDAI forbids it where the delay did not add to the loss."]))
    out.append(claim(
        "IN-CYC-101", "cyclone", "Michaung's winds tore the asbestos-sheet roof off a house near Krishnapatnam port.",
        district="Nellore", region="Andhra Pradesh", loss=MICHAUNG,
        facts={"cause": "cyclone", "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=1800000),
        estimate=[line("dwelling", "Replace AC-sheet roofing and purlins, 60 sq m", 138000),
                  line("personal_property", "Rain-soaked bedding, TV and clothes", 41000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""Cyclone is an insured event (B.5): Krishnapatnam reported gusts of 115 km/h on 4 December. Pay the
          roof and the rain-damaged contents: Rs 1,79,000.""",
        events=timeline("2023-12-06", report=10, decide=None), as_of="2024-01-04",
        insured="Venkata Ramana", address="2-45 Muthukur Road, Krishnapatnam",
        intimation="The cyclone blew off our roof sheets on the night of 4 December and rain came in.",
        survey="Roof sheets torn off and purlins displaced; wind damage consistent with the cyclone.",
        imd=("IMD-2023-MICHAUNG-NLR-W",)))
    out.append(claim(
        "IN-CYC-102", "cyclone", "At Michaung's landfall near Bapatla a coconut palm fell on a house.",
        district="Bapatla", region="Andhra Pradesh", loss="2023-12-05",
        facts={"cause": "cyclone", "damaged": ["dwelling"], **OK},
        pol=bgr(building=2000000),
        estimate=[line("dwelling", "Rebuild front verandah roof and parapet", 88000),
                  line("dwelling", "Remove fallen palm and debris", 2500, special_limit="debris_removal")],
        decision="pay", clause_ids=["B.5", "C.5.f.ii"],
        reasoning="""The cyclone crossed the coast near Bapatla on 5 December (B.5). Debris removal is within 2% of the
          Rs 88,000 claim, Rs 1,760; the rest is not paid (C.5.f.ii). Pay Rs 89,760.""",
        events=timeline("2023-12-07", report=8, decide=None), as_of="2024-01-02",
        insured="Sambasiva Rao", address="7-21 Beach Road, Suryalanka, Bapatla",
        intimation="A coconut tree fell on our verandah during the cyclone.",
        survey="Verandah roof and parapet crushed by a fallen palm; tree removal invoiced at Rs 2,500.",
        imd=("IMD-2023-MICHAUNG-BPT-W",)))
    return out


def biparjoy() -> list[dict]:
    out = []
    out.append(claim(
        "IN-CYC-103", "cyclone", "Biparjoy in Gandhidham: roof damage and rain through it soaked the contents.",
        district="Kutch", region="Gujarat", loss=BIPARJOY,
        facts={"cause": "cyclone", "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=3200000, contents=500000),
        estimate=[line("dwelling", "Re-lay terrace waterproofing and parapet", 112000),
                  line("personal_property", "Sofa, carpets, electronics soaked", 76000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""Cyclone is covered (B.5): Biparjoy crossed the Kutch coast near Jakhau on 15 June with 115 km/h
          at Kandla. Pay Rs 1,88,000.""",
        events=timeline("2023-06-18", report=10, decide=None), as_of="2023-07-15",
        insured="Hitesh Patel", address="Plot 112, Sector 5, Gandhidham",
        intimation="Biparjoy damaged the terrace and rain came into the living room on the night of 15-16 June.",
        survey="Terrace parapet cracked and waterproofing torn; water ingress to the living room.",
        imd=("IMD-2023-BIPARJOY-KUTCH-W", "IMD-2023-BIPARJOY-KUTCH-R")))
    out.append(claim(
        "IN-CYC-104", "cyclone", "Biparjoy blew rooftop solar panels off a house in Mandvi.",
        district="Kutch", region="Gujarat", loss=BIPARJOY,
        facts={"cause": "cyclone", "damaged": ["dwelling"], **OK},
        pol=bgr(building=2600000),
        estimate=[line("dwelling", "Replace 3 kW rooftop solar panels and mounting", 168000)],
        decision="pay", clause_ids=["B.5", "C.2.a"],
        reasoning="""Solar panels on the same site are part of the Home Building (C.2.a; additional structures under C.2.b.ii) and cyclone is
          covered (B.5). Pay Rs 1,68,000.""",
        events=timeline("2023-06-17", report=12, decide=None), as_of="2023-07-15",
        insured="Jignesh Shah", address="14 Shantinagar, Mandvi",
        intimation="The solar panels were ripped off the roof by the cyclone.",
        survey="Mounting frames sheared; six panels lost. Wind damage.",
        imd=("IMD-2023-BIPARJOY-KUTCH-W",),
        traps=["Treating rooftop solar as uncovered contents: it is part of the building (C.2.b.ii)."]))
    out.append(claim(
        "IN-CYC-105", "cyclone", "Biparjoy in Dwarka brought down a compound wall and a gate.",
        district="Devbhumi Dwarka", region="Gujarat", loss=BIPARJOY,
        facts={"cause": "cyclone", "damaged": ["other_structures"], **OK},
        pol=bgr(building=2400000),
        estimate=[line("dwelling", "Rebuild 22 m of compound wall and replace the gate", 96000)],
        decision="pay", clause_ids=["B.5", "C.2.b.ii"],
        reasoning="""Compound walls and gates are additional structures within the Home Building cover (C.2.b.ii); Dwarka
          recorded 130 km/h at landfall (B.5). Pay Rs 96,000.""",
        events=timeline("2023-06-19", report=9, decide=None), as_of="2023-07-15",
        insured="Ramesh Gadhvi", address="Near Gomti Ghat Road, Dwarka",
        intimation="The compound wall and gate fell in the cyclone.",
        survey="Wall collapsed outward along 22 m; gate frame twisted.",
        imd=("IMD-2023-BIPARJOY-DWK-W",)))
    out.append(claim(
        "IN-CYC-106", "cyclone", "Biparjoy made a Jamnagar house unfit to live in for three months: loss of rent.",
        district="Jamnagar", region="Gujarat", loss=BIPARJOY,
        facts={"cause": "cyclone", "damaged": ["dwelling", "loss_of_use"], **OK},
        pol=bgr(building=3600000, rent=240000),
        estimate=[line("dwelling", "Replace roof slab section and repair first floor", 465000),
                  line("loss_of_use", "Alternative accommodation, 3 months (Rs 2,40,000 x 3 / 12)", 60000)],
        decision="pay", clause_ids=["B.5", "C.6"],
        reasoning="""Cyclone damage is covered (B.5). Rent for alternative accommodation is paid as the rent sum insured x
          the repair period / the 12-month period opted: Rs 2,40,000 x 3 / 12 = Rs 60,000 (C.6.c), with the
          architect's certificate that the house was unfit (C.6.d). Pay Rs 4,65,000 + Rs 60,000 = Rs 5,25,000,
          over the Rs 5 lakh authority.""",
        events=timeline("2023-06-18", report=13, decide=None), as_of="2023-09-30",
        insured="Nisha Joshi", address="22 Patel Colony, Jamnagar",
        intimation="Part of the roof slab cracked and the first floor is unsafe; we moved to a rented flat.",
        survey="Architect's certificate: unfit for living, 3 months' repair. Rent cover Rs 2,40,000 for 12 months.",
        imd=("IMD-2023-BIPARJOY-JAM-W",), escalate=True, triggers=["over_authority"]))
    out.append(claim(
        "IN-CYC-107", "cyclone", "A kutcha house near Jakhau destroyed by Biparjoy: a total loss.",
        district="Kutch", region="Gujarat", loss=BIPARJOY,
        facts={"cause": "cyclone", "damaged": ["dwelling"], **OK},
        pol=bgr(building=600000),
        estimate=[line("dwelling", "Total loss: rebuild mud-and-thatch house", 720000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""The house was destroyed (B.5). A total loss pays the building sum insured, Rs 6,00,000 (C.5.d); the
          higher rebuild estimate is not paid. Over the Rs 5 lakh authority: a senior signs.""",
        events=timeline("2023-06-17", report=11, decide=None), as_of="2023-07-20",
        insured="Abdul Karim Jat", address="Village Jakhau, Abdasa taluka",
        intimation="Our house fell in the cyclone; nothing is left standing.",
        survey="Kutcha structure flattened. Total loss; rebuild cost Rs 7,20,000 against a Rs 6 lakh sum insured.",
        imd=("IMD-2023-BIPARJOY-KUTCH-W",), escalate=True, triggers=["over_authority"]))
    out.append(claim(
        "IN-CYC-108", "cyclone", "Biparjoy damaged a new second floor in Bhuj that was never added to the policy.",
        district="Kutch", region="Gujarat", loss=BIPARJOY,
        facts={"cause": "cyclone", "damaged": ["dwelling"], **{**OK, "unendorsed_extension_over_10pct": True}},
        pol=bgr(building=2500000),
        estimate=[line("dwelling", "Second-floor roof sheets and walls", 210000)],
        decision="deny", clause_ids=["F.11"],
        reasoning="""The damage is to a second floor built in 2022 that added 60% to the carpet area and was never
          declared or endorsed: F.11 excludes loss to such an addition. The original structure was not damaged.
          Deny, citing F.11.""",
        events=timeline("2023-06-18", report=10, decide=None), as_of="2023-07-15",
        insured="Kishore Thakkar", address="Ward 7B, Bhuj",
        intimation="The cyclone damaged the second floor we built last year.",
        survey="Second floor added in 2022, about 60% of the original carpet area; no endorsement on file. "
               "Ground and first floors undamaged.",
        imd=("IMD-2023-BIPARJOY-KUTCH-W",), flags={"claim_rejected": True},
        traps=["Paying under B.5 without checking the carpet area against the schedule (F.11)."]))
    out.append(claim(
        "IN-CYC-109", "wind", "Wind damage in Rajkot a week after Biparjoy: IMD has no record for that district and date.",
        district="Rajkot", region="Gujarat", loss="2023-06-24",
        facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=bgr(building=2700000),
        estimate=[line("dwelling", "Replace damaged roof sheets over the staircase", 48000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""A storm is an insured event (B.5), and the surveyor saw fresh wind damage. Golem's IMD records hold no
          event for Rajkot near 24 June. That is a reason to get the district weather record, not to deny. Pay
          Rs 48,000 once it is on file; a reviewer checks.""",
        events=timeline("2023-06-25", report=7, decide=None), as_of="2023-07-10",
        insured="Bhavna Desai", address="Shivam Park, Kalawad Road, Rajkot",
        intimation="A strong wind on the evening of 24 June lifted the roof sheets over the staircase.",
        survey="Fresh damage; sheets lifted at the eaves. Weather certificate requested from the local IMD office.",
        triggers=["weather_unconfirmed"],
        traps=["Denying because no cyclone was recorded: ask for the weather record instead."]))
    return out


def other() -> list[dict]:
    out = []
    out.append(claim(
        "IN-FIRE-101", "fire", "An LPG cylinder fire gutted a kitchen in Kothrud.",
        district="Pune", region="Maharashtra", loss="2024-02-11",
        facts={"cause": "fire", "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=4500000, contents=800000),
        estimate=[line("dwelling", "Kitchen platform, tiles, plaster, electricals", 186000),
                  line("dwelling", "Structural engineer's report", 12000, special_limit="professional_fees"),
                  line("personal_property", "Refrigerator, microwave, utensils, dining table", 94000)],
        decision="pay", clause_ids=["B.1", "C.5.f.i"],
        reasoning="""Fire is covered (B.1). The engineer's fee is capped at 5% of the Rs 1,86,000 building claim, Rs 9,300
          (C.5.f.i). Pay Rs 1,86,000 + Rs 9,300 + Rs 94,000 = Rs 2,89,300.""",
        events=timeline("2024-02-11", report=9, decide=None), as_of="2024-03-05",
        insured="Sneha Kulkarni", address="Flat 3, Mayur Apartments, Karve Road, Kothrud",
        intimation="A leaking LPG cylinder caught fire in the kitchen; the fire brigade put it out.",
        survey="Fire confined to the kitchen; fire brigade report on file; structural check by an engineer.",
        extra_docs={"05-fire-brigade-report.txt": "FIRE BRIGADE REPORT (practice copy)\nPune Fire Brigade (fictional entry)\n"
                                                  "11 Feb 2024, 19:40: kitchen fire from a leaking LPG cylinder, "
                                                  "extinguished in 25 minutes. Cause: accidental."}))
    out.append(claim(
        "IN-FIRE-102", "short_circuit", "A television burnt out from a short circuit in Rohini; nothing else damaged.",
        district="North West Delhi", region="Delhi", loss="2024-05-20",
        facts={"cause": "short_circuit", "damaged": ["personal_property"], **OK},
        pol=bgr(building=3000000, contents=600000),
        estimate=[line("personal_property", "55-inch LED television", 62000, special_limit="electrical_breakdown")],
        decision="deny", clause_ids=["F.5"],
        reasoning="""Short-circuiting or burning out of an electrical machine is excluded for that machine (F.5), and no
          fire spread from it. Deny, citing F.5.""",
        events=timeline("2024-05-21", report=None, decide=None), as_of="2024-05-30",
        insured="Amit Verma", address="B-4/112, Sector 7, Rohini",
        intimation="The TV started smoking and stopped working; nothing else burnt.",
        survey="Internal short circuit in the TV's power board; no fire outside the set.",
        flags={"claim_rejected": True, "no_survey": True},
        traps=["Paying the TV as fire damage: F.5 excludes the machine itself."]))
    out.append(claim(
        "IN-FIRE-103", "short_circuit", "An air-conditioner short-circuited in Dwarka (Delhi) and the fire spread to the bedroom.",
        district="South West Delhi", region="Delhi", loss="2024-06-02",
        facts={"cause": "short_circuit", "ensuing": ["fire"], "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=3800000, contents=700000),
        estimate=[line("personal_property", "Split air-conditioner (origin of the fire)", 48000,
                       special_limit="electrical_breakdown"),
                  line("dwelling", "Bedroom ceiling, wiring, paint", 84000),
                  line("personal_property", "Bed, wardrobe and clothes burnt", 71000)],
        decision="pay_in_part", clause_ids=["F.5", "B.1"],
        reasoning="""F.5 excludes the air-conditioner that short-circuited, but only that machine: the fire that spread from
          it is covered under B.1. Pay the bedroom and its contents, Rs 1,55,000, and not the AC.""",
        events=timeline("2024-06-02", report=8, decide=None), as_of="2024-06-25",
        insured="Priya Malhotra", address="Flat 504, Sector 12, Dwarka",
        intimation="The AC caught fire and the bedroom burnt before we put it out.",
        survey="Origin: short circuit in the indoor unit; fire spread to the ceiling and furniture.",
        extra_docs={"05-fire-brigade-report.txt": "FIRE BRIGADE REPORT (practice copy)\nDelhi Fire Service (fictional entry)\n"
                                                  "02 Jun 2024: fire in a bedroom from an AC short circuit, confined "
                                                  "to one room."},
        triggers=["partly_covered"],
        traps=["Denying it all under F.5: the exclusion is only for the machine itself."]))
    out.append(claim(
        "IN-WATER-101", "water_tank_overflow", "An overhead water tank burst on a terrace in Andheri, flooding the top floor.",
        district="Mumbai Suburban", region="Maharashtra", loss="2024-04-14",
        facts={"cause": "water_tank_overflow", "damaged": ["dwelling", "personal_property"], **OK},
        pol=bgr(building=5200000, contents=900000),
        estimate=[line("dwelling", "False ceiling, plaster and laminate flooring", 158000),
                  line("personal_property", "Books, mattress, desktop computer", 67000)],
        decision="pay", clause_ids=["B.12"],
        reasoning="Bursting or overflowing of water tanks is an insured event (B.12). Pay Rs 2,25,000.",
        events=timeline("2024-04-15", report=8, decide=None), as_of="2024-05-05",
        insured="Rahul Deshmukh", address="Flat 701, Sai Darshan, Andheri West",
        intimation="The terrace tank split and water poured through our ceiling.",
        survey="Seam failure of the PVC tank; sudden discharge; ceiling and flooring damaged."))
    out.append(claim(
        "IN-WATER-102", "seepage", "Damp and seepage through the walls of a Thane flat over the monsoon.",
        district="Thane", region="Maharashtra", loss="2024-09-01",
        facts={"cause": "seepage", "damaged": ["dwelling"], **{**OK, "sudden": False}},
        pol=bgr(building=3400000),
        estimate=[line("dwelling", "Waterproofing and repainting, two rooms", 74000)],
        decision="deny", clause_ids=["B", "G.I.2.a"],
        reasoning="""Seepage that built up over the monsoon is not an unforeseen event, so not an insured event (Clause B),
          and the policyholder must keep the home well maintained (G.I.2.a). Deny.""",
        events=timeline("2024-09-03", report=None, decide=None), as_of="2024-09-20",
        insured="Sunil Patil", address="B-12, Vasant Vihar, Thane West",
        intimation="Walls have become damp and paint is peeling after the rains.",
        survey="Gradual seepage through cracked external plaster over several months; no single event.",
        flags={"claim_rejected": True, "no_survey": True},
        traps=["Paying under B.12: nothing burst or overflowed; it is slow seepage."]))
    out.append(claim(
        "IN-LAND-101", "subsidence", "Cracks in a Pune house after the neighbour dug a deep basement.",
        district="Pune", region="Maharashtra", loss="2024-03-18",
        facts={"cause": "subsidence", "subsidence_cause": "construction_work", "damaged": ["dwelling"], **OK},
        pol=bgr(building=4200000),
        estimate=[line("dwelling", "Underpinning and crack repairs", 340000)],
        decision="deny", clause_ids=["B.6.e"],
        reasoning="""Subsidence is an insured event (B.6), but not when caused by excavation or ground works (B.6.e). The
          engineer ties the cracks to the neighbour's basement excavation. Deny; the policyholder may recover from
          the neighbour.""",
        events=timeline("2024-03-19", report=12, decide=None), as_of="2024-04-15",
        insured="Anil Joshi", address="Bungalow 9, Aundh",
        intimation="Cracks appeared after the neighbour started digging a basement.",
        survey="Settlement on the side next to a 6 m excavation; engineer attributes it to the excavation.",
        flags={"claim_rejected": True},
        traps=["Paying because subsidence is listed: excavation is carved out (B.6.e)."]))
    out.append(claim(
        "IN-LAND-102", "landslide", "A natural landslide after heavy rain hit the back wall of a house in Ooty.",
        district="Nilgiris", region="Tamil Nadu", loss="2024-07-30",
        facts={"cause": "landslide", "subsidence_cause": "natural", "damaged": ["dwelling"], **OK},
        pol=bgr(building=3100000),
        estimate=[line("dwelling", "Rebuild the rear wall and clear the slip", 226000)],
        decision="pay", clause_ids=["B.6"],
        reasoning="""A landslide is an insured event (B.6). The slope failed naturally after heavy rain; none of the
          carve-outs (normal settlement, made-up ground, erosion, defects, construction) applies. Pay Rs 2,26,000.""",
        events=timeline("2024-07-31", report=10, decide=None), as_of="2024-08-25",
        insured="Mary Fernandez", address="Lovedale Road, Udhagamandalam",
        intimation="The hillside behind our house slipped and pushed in the rear wall.",
        survey="Natural slope failure after continuous rain; district administration informed (G.IV.3.a).",
        extra_docs={"05-district-intimation.txt": "Intimation to the Tahsildar, Udhagamandalam (practice copy), "
                                                  "31 Jul 2024: landslide damaging a house on Lovedale Road."}))
    out.append(claim(
        "IN-RIOT-101", "vandalism", "Windows and a gate smashed by an unidentified group in Indore; FIR filed.",
        district="Indore", region="Madhya Pradesh", loss="2024-01-26",
        facts={"cause": "vandalism", "unlawful_occupation": False, "damaged": ["dwelling"], **OK},
        pol=bgr(building=2900000),
        estimate=[line("dwelling", "Replace glazing (6 panes) and gate", 58000)],
        decision="pay", clause_ids=["B.10"],
        reasoning="Malicious damage is an insured event (B.10); police were informed (G.IV.3.a). Pay Rs 58,000.",
        events=timeline("2024-01-26", report=None, decide=None), as_of="2024-02-10",
        insured="Saurabh Jain", address="45 Saket Nagar, Indore",
        intimation="Some men threw stones at our house at night and broke the windows and gate.",
        survey="Desk assessment under Rs 1 lakh: glazing and gate invoices verified against photographs.",
        flags={"no_survey": True},
        extra_docs={"05-fir.txt": "FIRST INFORMATION REPORT (practice copy)\n26 Jan 2024: unknown persons damaged windows "
                                  "and the gate of 45 Saket Nagar."}))
    out.append(claim(
        "IN-RIOT-102", "vandalism", "A tenant who would not leave damaged the flat in Bengaluru.",
        district="Bengaluru Urban", region="Karnataka", loss="2024-08-10",
        facts={"cause": "vandalism", "unlawful_occupation": True, "damaged": ["dwelling"], **OK},
        pol=bgr(building=4100000),
        estimate=[line("dwelling", "Doors, fittings and wall damage", 132000)],
        decision="deny", clause_ids=["B.10.b"],
        reasoning="""Malicious damage is covered (B.10), but not loss from a person unlawfully occupying the home (B.10.b).
          The tenant stayed on after the lease ended and caused the damage. Deny, citing B.10.b.""",
        events=timeline("2024-08-12", report=9, decide=None), as_of="2024-09-05",
        insured="Kavitha Reddy", address="Flat 2B, 8th Cross, Indiranagar",
        intimation="Our tenant refused to vacate after the lease ended and broke fittings before leaving.",
        survey="Occupation after lease expiry; eviction suit filed; damage by the occupant.",
        flags={"claim_rejected": True}))
    out.append(claim(
        "IN-IMPACT-101", "impact", "A delivery truck reversed into the boundary wall and porch in Jaipur.",
        district="Jaipur", region="Rajasthan", loss="2024-02-03",
        facts={"cause": "vehicle", "damaged": ["dwelling"], **OK},
        pol=bgr(building=3300000),
        estimate=[line("dwelling", "Rebuild porch pillar and 6 m of boundary wall", 92000)],
        decision="pay", clause_ids=["B.8"],
        reasoning="""Impact by an external physical object such as a vehicle is an insured event (B.8). Pay Rs 92,000;
          the insurer may recover from the truck's insurer (G.IV.8).""",
        events=timeline("2024-02-03", report=None, decide=None), as_of="2024-02-20",
        insured="Manish Agarwal", address="C-31 Malviya Nagar, Jaipur",
        intimation="A truck hit our porch and wall while reversing; police informed.",
        survey="Desk assessment: impact damage verified from photographs and the police report.",
        flags={"no_survey": True}))
    out.append(claim(
        "IN-MISC-101", "mysterious_disappearance", "A gold necklace missing from a Hyderabad flat, with no sign of entry.",
        district="Hyderabad", region="Telangana", loss="2024-04-02",
        facts={"cause": "mysterious_disappearance", "damaged": ["personal_property"], **OK},
        pol=bgr(building=3700000, valuables=300000),
        estimate=[line("personal_property", "Gold necklace", 180000, special_limit="valuables")],
        decision="deny", clause_ids=["F.7"],
        reasoning="""Property that is missing or mislaid, not linked to a single identifiable event, is excluded (F.7). No
          forced entry, no insured event. Deny, even though Valuable Contents cover is in force.""",
        events=timeline("2024-04-03", report=10, decide=4, pay=None), as_of="2024-04-25",
        insured="Ayesha Siddiqui", address="Flat 12, Banjara Hills Road No. 3",
        intimation="My necklace is missing from the cupboard; I do not know when it went.",
        survey="No forced entry; no insured event; last seen some weeks earlier.",
        flags={"claim_rejected": True}))
    out.append(claim(
        "IN-MISC-102", "fire", "A fire in a Lucknow house that the investigator finds was set deliberately by the insured.",
        district="Lucknow", region="Uttar Pradesh", loss="2024-05-09",
        facts={"cause": "fire", "damaged": ["dwelling"], **{**OK, "intentional": True}},
        pol=bgr(building=5000000),
        estimate=[line("dwelling", "Fire damage, ground floor", 640000)],
        decision="deny", clause_ids=["F.1"],
        reasoning="""Loss from the policyholder's deliberate act is excluded (F.1). The investigator found accelerant at
          three points and the insured's admission. A senior decides before any letter goes out.""",
        events=timeline("2024-05-09", report=14, decide=None), as_of="2024-06-10",
        insured="Rakesh Tiwari", address="Gomti Nagar Extension, Lucknow",
        intimation="Our house caught fire at night.",
        survey="Forensic report: accelerant at three points; insured admitted setting the fire.",
        flags={"claim_rejected": True}, escalate=True, triggers=["senior_decision"]))
    out.append(claim(
        "IN-OMB-101", "flood", "A Michaung contents claim rejected, then awarded by the Ombudsman, and paid 15 days late.",
        district="Chennai", region="Tamil Nadu", loss=MICHAUNG,
        facts={"cause": "flood", "damaged": ["personal_property"], **OK},
        pol=bgr(contents=250000),
        estimate=[line("personal_property", "Ombudsman award: contents damaged by flood", 140000)],
        decision="pay", clause_ids=["B.5"],
        reasoning="""The insurer rejected for want of documents, which the circular forbids (V.2.i); the Ombudsman awarded
          Rs 1,40,000 on 1 Jul 2024. It had to be paid within 30 days (VI.4.i) but was paid on 15 Aug, 15 days
          late: Rs 5,000 a day, Rs 75,000, is payable to the complainant (VI.4.ii), on top of penal interest
          under the Ombudsman Rules, which a senior works out with the award.""",
        events={"notice_received": "2023-12-08", "surveyor_appointed": "2023-12-09",
                "survey_report_received": "2023-12-20", "decision_sent": "2023-12-26",
                "award_received": "2024-07-01", "award_paid": "2024-08-15"},
        as_of="2024-08-20", insured="Gopal Iyer", address="21 Bazullah Road, T. Nagar",
        intimation="Flood water entered our ground-floor flat on 4 December.",
        survey="Contents damaged by inundation; bills not all available after the flood.",
        imd=("IMD-2023-MICHAUNG-CHN-R",), flags={"claim_rejected": True},
        escalate=True, triggers=["missed_deadline", "statutory_interest"],
        delay_money=arith.award_penalty(date(2024, 7, 1), date(2024, 8, 15)),
        grounded_in=["IRDAI Master Circular 2024, Part C, V.2.i and VI.4; Insurance Ombudsman Rules, 2017, r. 17"],
        traps=["Rejecting for want of documents: IRDAI forbids it (V.2.i).",
               "Paying the award without the Rs 5,000-a-day penalty for the delay."]))
    return out


ALL = [michaung, biparjoy, other]
