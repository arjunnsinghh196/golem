"""The grounded claims, by group. Each group returns a list of claims built with gen.claim().

Storm facts (county, time, hail size, gust, narrative) are NOAA's; see the NOAA event id quoted
in each file's weather report. Names and street addresses are fictional.
"""

from __future__ import annotations

from gen import CONDO, TENANT, claim, contents_only, ho, line, noaa

OK = {"sudden": True, "vacant_days": 0, "intentional": False}
WATER_OK = {**OK, "below_slab": False, "deterioration": False}

NOAA_NOTE = "A county-wide storm record: it shows the storm, not that this roof was hit. The inspection does that."


# --- A. Hail and wind on real storm days, under the settlement endorsements ----------------------

def hail_wind() -> list[dict]:
    out = []
    out.append(claim(
        "GR-HAIL-101", "hail", "Baseball-size hail in Double Oak broke the composition roof and dented gutters. ACV policy.",
        county="Denton", loss="2024-03-14", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(240000, 96000),
        estimate=[line("dwelling", "Remove and replace laminated shingles, 31 squares", 18600, 8, 30),
                  line("dwelling", "Replace dented aluminium gutters and downspouts, 160 LF", 1920, 8, 25)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1163185"), weather_note=NOAA_NOTE,
        reasoning="NOAA recorded 3.5 in. hail in Double Oak that evening; the inspection found fresh impact "
                  "fractures. Windstorm and Hail (I.perils.3) covers it. No endorsement, so actual cash value "
                  "less the 1% windstorm-or-hail deductible ($2,400).",
        insured="Marisol Venter", address="418 Cedar Elm Ct, Double Oak",
        fnol="Large hail around 5:15 pm broke shingles; water spots on the garage ceiling the next morning.",
        inspection="Fractured shingles, 9-14 impacts per test square on all slopes, dented gutters. Collateral "
                   "damage on the mailbox and AC fins. Roof 8 years old.",
        grounded_in=["NOAA event 1163185"]))
    out.append(claim(
        "GR-HAIL-102", "hail", "Baseball-plus hail in Fort Worth. The policy has HO-802 (dwelling at replacement cost).",
        county="Tarrant", loss="2024-05-27", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(210000, 84000, "ho-802"),
        estimate=[line("dwelling", "Remove and replace 3-tab shingles, 26 squares", 14300, 12, 25),
                  line("dwelling", "Replace hail-split wood siding, south elevation", 3800, 12, 30)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1186553"), weather_note=NOAA_NOTE,
        reasoning="Covered hail. HO-802 settles the dwelling at replacement cost, but only actual cash value "
                  "until the repairs are done (within 545 days). Pay ACV less the $2,100 deductible now; the "
                  "recoverable depreciation follows the invoices.",
        traps=["Paying replacement cost up front: HO-802 pays ACV until the work is complete."],
        insured="Desmond Achebe", address="6120 Wedgmont Cir N, Fort Worth",
        fnol="Hail the size of baseballs. Roof and siding damaged.",
        inspection="Functional hail damage to the roof and the south siding. Roof 12 years old, siding 12.",
        grounded_in=["NOAA event 1186553", "TFPA endorsement HO-802"]))
    out.append(claim(
        "GR-HAIL-103", "hail", "Hail in Lowry Crossing. HO-804: replacement cost, except the roof covering stays at ACV.",
        county="Collin", loss="2024-05-28", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(260000, 104000, "ho-804"),
        estimate=[line("dwelling", "Remove and replace architectural shingles and felt, 34 squares", 20400, 10, 30,
                       roof_covering=True),
                  line("dwelling", "Replace hail-dented garage door", 2600, 10, 20),
                  line("dwelling", "Replace dented window wraps, 12 openings", 1500, 10, 25)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1186647"), weather_note=NOAA_NOTE,
        reasoning="Covered hail. Under HO-804 the shingles, felt and flashings are 'roof covering' and are "
                  "paid at actual cash value for good; the garage door and window wraps are at replacement cost "
                  "once replaced. Pay ACV less the $2,600 deductible now.",
        traps=["Releasing the roof's depreciation later: HO-804 never pays it."],
        insured="Priya Ramaswamy", address="1104 Stone Crossing Ln, Lowry Crossing",
        fnol="Hail before dawn; roof, garage door and window trim damaged.",
        inspection="Hail-fractured roof, dented garage door and window wraps. All 10 years old.",
        grounded_in=["NOAA event 1186647", "TFPA endorsement HO-804"]))
    out.append(claim(
        "GR-HAIL-104", "hail", "Tennis-ball hail in north-west San Antonio. HO-802, but the house is insured for "
                              "less than 80% of its replacement cost.",
        county="Bexar", loss="2024-03-21", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(150000, 60000, "ho-802", rc_dw=250000),
        estimate=[line("dwelling", "Remove and replace laminated shingles, 30 squares", 18000, 9, 30),
                  line("dwelling", "Replace hail-damaged skylight", 2000, 9, 20)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1164357"), weather_note=NOAA_NOTE,
        reasoning="Covered hail. HO-802 4.b(2): Coverage A of $150,000 is under 80% of the $250,000 replacement "
                  "cost ($200,000), so only 150,000/200,000 = 75% of the replacement cost is paid ($15,000 of "
                  "$20,000). ACV now, never more than that share; the rest of the share after the work.",
        traps=["Paying full replacement cost on an underinsured house.",
               "Applying the 80% share to the actual cash value payment."],
        insured="Tomas Villarreal", address="9803 Silvertip Dr, San Antonio",
        fnol="Big hail, one skylight shattered, roof leaking.", inspection="Hail-fractured roof; skylight dome broken.",
        grounded_in=["NOAA event 1164357", "TFPA endorsement HO-802, 4.b(2)"]))
    out.append(claim(
        "GR-HAIL-105", "hail", "Tennis-ball hail near MoPac in Austin. HO-802, insured to value.",
        county="Travis", loss="2024-04-09", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(320000, 128000, "ho-802", rc_dw=380000),
        estimate=[line("dwelling", "Remove and replace standing-seam metal panels, dented, 28 squares", 33600, 6, 50)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1172071"), weather_note=NOAA_NOTE,
        reasoning="Covered hail. Coverage A of $320,000 is at least 80% of the $380,000 replacement cost "
                  "($304,000), so the full replacement cost is owed once replaced. ACV less the $3,200 deductible "
                  "now: $26,368.00, over the $25,000 authority, so a senior signs.",
        escalate=True, escalate_reason="over_authority", triggers=["over_authority"],
        insured="Hannah Lindqvist", address="3510 Far West Blvd, Austin",
        fnol="Hail dented the metal roof all over.", inspection="Panels dented and seams opened on the west slopes.",
        grounded_in=["NOAA event 1172071", "TFPA endorsement HO-802"]))
    out.append(claim(
        "GR-HAIL-106", "hail", "Four-inch hail in Coupland wrecked patio furniture and a grill. HO-803.",
        county="Williamson", loss="2024-05-30", facts={"cause": "hail", "damaged": ["personal_property"], **OK},
        pol=ho(180000, 72000, "ho-803", other=1000, wh_pct=1),
        estimate=[line("personal_property", "Outdoor dining set, aluminium, 7 pieces", 2400, 4, 10),
                  line("personal_property", "Gas grill, stainless", 1100, 3, 10)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1182825"), weather_note=NOAA_NOTE,
        reasoning="Hail is covered for personal property too. HO-803: replacement cost is $3,500, over "
                  "$1,500, so actual cash value now and the rest when replaced. The $1,800 deductible comes off.",
        insured="Leon Brouwer", address="88 CR 460, Coupland",
        fnol="Softball hail smashed the patio furniture and grill.", inspection="Patio set and grill destroyed by hail.",
        grounded_in=["NOAA event 1182825", "TFPA endorsement HO-803"]))
    out.append(claim(
        "GR-HAIL-107", "hail", "Baseball hail in Salado broke a window; rain through it soaked a rug and lamp. HO-803.",
        county="Bell", loss="2024-04-09", facts={"cause": "rain", "wind_opening": True, "damaged": ["personal_property"], **OK},
        pol=ho(150000, 60000, "ho-803", wh_pct=0, other=500) | {"deductibles": {"wind_hail": {"amount": 500},
                                                                               "all_other": {"amount": 500}}},
        estimate=[line("personal_property", "Wool area rug 8x10", 900, 5, 15),
                  line("personal_property", "Floor lamp", 240, 3, 10)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3.b"],
        weather=noaa("1173171"), weather_note=NOAA_NOTE,
        reasoning="Rain is covered because hail first broke the window and the rain came through it "
                  "(I.perils.3.b). HO-803: replacement cost of $1,140 is not more than $1,500, so replacement "
                  "cost is paid now. Less the $500 deductible.",
        traps=["Holding back depreciation on a small contents loss: HO-803 pays it now at or under $1,500."],
        insured="Grace Odum", address="14 Main St, Salado",
        fnol="Hail broke the living room window, rain soaked the rug.", inspection="Broken window glass; wet rug and lamp.",
        grounded_in=["NOAA event 1173171", "TFPA endorsement HO-803"]))
    out.append(claim(
        "GR-WIND-101", "wind", "The 16 May 2024 Houston derecho tore shingles off and flattened a wood fence. HO-802.",
        county="Harris", loss="2024-05-16", facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=ho(230000, 92000, "ho-802"),
        estimate=[line("dwelling", "Replace wind-torn shingles, 9 squares", 5400, 7, 25),
                  line("dwelling", "Replace 6 ft cedar privacy fence, 120 LF", 4200, 7, 15, acv_only=True)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1188414", "1188074", "1167803"), weather_note=NOAA_NOTE,
        reasoning="Covered windstorm; NOAA recorded 90 kt gusts and two tornadoes in Harris County that evening. "
                  "HO-802 pays the roof at replacement cost after repair, but the fence stays at actual cash "
                  "value (HO-802 4.a). Pay ACV less the $2,300 deductible now.",
        traps=["Releasing the fence's depreciation: fences stay at ACV under HO-802."],
        insured="Kwame Mensah", address="12807 Kermier Rd, Houston",
        fnol="The derecho took shingles off and knocked the fence flat.",
        inspection="Creased and missing shingles on the west slope; fence down along the back lot line.",
        grounded_in=["NOAA events 1188414, 1188074, 1167803", "TFPA endorsement HO-802"]))
    out.append(claim(
        "GR-WIND-102", "wind", "Garland straight-line winds (NWS survey, 83 kt) blew a large oak onto the house.",
        county="Dallas", loss="2024-05-28", facts={"cause": "wind", "damaged": ["dwelling", "personal_property"], **OK},
        pol=ho(280000, 112000),
        estimate=[line("dwelling", "Rafters, decking and roof covering, tree impact, 4 bays", 19800, 15, 40),
                  line("dwelling", "Interior drywall, insulation and paint, two bedrooms", 7600, 15, 40),
                  line("personal_property", "Bedroom furniture crushed", 4300, 6, 15)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1186742"), weather_note=NOAA_NOTE,
        reasoning="Wind threw the tree: covered under Windstorm and Hail. ACV less the 1% deductible ($2,800): "
                  "$16,905.00, within the handler's $25,000 authority.",
        traps=["Escalating on the size of the tree: the amount payable is what counts against authority."],
        insured="Ines Kowalczyk", address="2211 Naaman School Rd, Garland",
        fnol="A tree came through the roof in the storm before dawn.",
        inspection="Live oak uprooted by wind, through two bedrooms. Structural repair needed.",
        grounded_in=["NOAA event 1186742"]))
    out.append(claim(
        "GR-HAIL-108", "hail", "Softball hail south of Midland destroyed a metal-and-shingle roof and siding.",
        county="Midland", loss="2024-05-30", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(300000, 120000, wh_pct=2),
        estimate=[line("dwelling", "Remove and replace shingles, 38 squares", 22800, 5, 30),
                  line("dwelling", "Replace vinyl siding, all elevations", 16400, 5, 30),
                  line("dwelling", "Replace windows broken by hail, 7", 6300, 5, 30)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1181840"), weather_note=NOAA_NOTE,
        reasoning="Covered hail, NOAA reports baseball to softball hail. ACV less the 2% deductible ($6,000); over "
                  "authority.",
        escalate=True, escalate_reason="over_authority", triggers=["over_authority"],
        insured="Joaquin Esparza", address="5409 S County Rd 1180, Midland",
        fnol="Huge hail destroyed the roof and siding.", inspection="Roof, siding and seven windows destroyed by hail.",
        grounded_in=["NOAA event 1181840"]))
    out.append(claim(
        "GR-HAIL-109", "hail", "Supplement after the roofer found hail-split decking: Joshua, May 2025.",
        county="Johnson", loss="2025-05-16", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(190000, 76000, effective="2024-12-01"),
        estimate=[line("dwelling", "Remove and replace shingles, 24 squares", 14400, 6, 30),
                  line("dwelling", "Replace hail-split decking found at tear-off, 12 sheets", 1320)],
        prior=9000, ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1262010"), weather_note=NOAA_NOTE,
        reasoning="Same covered hail loss; the supplement adds the decking. Full ACV less the $1,900 deductible, "
                  "less the $9,000 already paid.",
        traps=["Taking the deductible again on the supplement."],
        insured="Bettina Kraus", address="907 Hidden Oaks Dr, Joshua",
        fnol="Supplement: roofer found split decking under the shingles.",
        inspection="Decking split by impact confirmed at tear-off.",
        grounded_in=["NOAA event 1262010"]))
    out.append(claim(
        "GR-HAIL-110", "rain", "Hail in Lubbock cracked a skylight; rain through it damaged the ceiling and a sofa.",
        county="Lubbock", loss="2025-04-29",
        facts={"cause": "rain", "wind_opening": True, "damaged": ["dwelling", "personal_property"], **OK},
        pol=ho(160000, 64000, effective="2024-09-01"),
        estimate=[line("dwelling", "Replace skylight and flashing", 1900, 10, 20),
                  line("dwelling", "Ceiling drywall and paint, living room", 2300, 10, 40),
                  line("personal_property", "Sofa, water stained", 1500, 4, 12)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3.b"],
        weather=noaa("1244411"), weather_note=NOAA_NOTE,
        reasoning="Rain through an opening the hail made is covered (I.perils.3.b). ACV less the $1,600 "
                  "windstorm-or-hail deductible.",
        insured="Ahmad Rahimi", address="4602 98th St, Lubbock",
        fnol="Skylight cracked in the hail; ceiling leaking.", inspection="Hail-cracked skylight; water-stained ceiling and sofa.",
        grounded_in=["NOAA event 1244411"]))
    out.append(claim(
        "GR-WIND-103", "wind", "Kaufman County winds blew part of a roof off near Tarleton Rd. HO-804, roof at ACV.",
        county="Kaufman", loss="2024-05-24", facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=ho(200000, 80000, "ho-804"),
        estimate=[line("dwelling", "Re-deck and re-roof, wind-stripped slope, 14 squares", 9800, 16, 30, roof_covering=True),
                  line("dwelling", "Replace torn soffit and fascia", 1600, 16, 30)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1185620"), weather_note=NOAA_NOTE,
        reasoning="Covered windstorm. Roof covering at ACV under HO-804; soffit and fascia at replacement cost "
                  "after repair. ACV less the $2,000 deductible now.",
        insured="Odette Fairbanks", address="3318 Tarleton Rd, Kaufman",
        fnol="Wind tore off part of the roof.", inspection="Roof stripped to the deck on one slope; soffit torn.",
        grounded_in=["NOAA event 1185620", "TFPA endorsement HO-804"]))
    out.append(claim(
        "GR-HAIL-111", "hail", "Hail on 9 April 2024 near Laredo dented the roof vents and cracked tiles. Loss under the deductible.",
        county="Webb", loss="2024-04-09", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(220000, 88000, wh_pct=2),
        estimate=[line("dwelling", "Replace dented turbine vents, 3", 540, 8, 20),
                  line("dwelling", "Replace cracked clay tiles, 40", 2200, 8, 50)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1172119"), weather_note=NOAA_NOTE,
        reasoning="Covered hail, but the actual cash value is below the 2% deductible ($4,400): nothing is paid.",
        traps=["Applying the $1,000 all-other-perils deductible to a hail loss."],
        insured="Rogelio Benavides", address="1202 Cactus Jack Rd, Laredo",
        fnol="Hail cracked some roof tiles.", inspection="Minor hail damage to vents and 40 tiles.",
        grounded_in=["NOAA event 1172119"]))
    return out


# --- B. The coast: HO-140 takes windstorm and hail out -----------------------------------------

def coastal() -> list[dict]:
    out = []
    out.append(claim(
        "GR-COAST-101", "wind", "Tropical Storm Alberto (June 2024) peeled shingles in Surfside Beach. HO-140 attached.",
        county="Brazoria", loss="2024-06-19", facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=ho(190000, 76000, "ho-140"),
        decision="deny", clause_ids=["HO-140"],
        weather=noaa("1197637"), weather_note=NOAA_NOTE,
        reasoning="The policy carries HO-140: TFPA does not cover windstorm or hail on this coastal property. "
                  "Deny, and refer the policyholder to their Texas Windstorm Insurance Association policy.",
        traps=["Paying under I.perils.3 without reading the endorsements on the declarations page."],
        insured="Neville Achterberg", address="612 Seashore Dr, Surfside Beach",
        fnol="Tropical storm winds took off shingles.", inspection="Wind-lifted shingles on the windward slope.",
        grounded_in=["NOAA event 1197637", "TFPA endorsement HO-140"]))
    out.append(claim(
        "GR-COAST-102", "wind", "Hurricane Beryl (8 July 2024) wind damage in Port Arthur. HO-140 attached.",
        county="Jefferson", loss="2024-07-08", facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=ho(150000, 60000, "ho-140"),
        decision="deny", clause_ids=["HO-140"],
        weather=noaa("1204088"), weather_note=NOAA_NOTE,
        reasoning="Windstorm is taken out by HO-140. Refer to TWIA.",
        insured="Delphine Boudreaux", address="3920 Procter St, Port Arthur",
        fnol="Beryl's winds damaged the roof and carport.", inspection="Wind damage to the roof and carport.",
        grounded_in=["NOAA event 1204088", "TFPA endorsement HO-140"]))
    out.append(claim(
        "GR-COAST-103", "hail", "Hail on Pleasure Island, 28 Dec 2024. HO-140 attached: hail is out too.",
        county="Jefferson", loss="2024-12-28", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(170000, 68000, "ho-140"),
        decision="deny", clause_ids=["HO-140"],
        weather=noaa("1226827"), weather_note=NOAA_NOTE,
        reasoning="HO-140 excludes hail as well as windstorm. Deny; refer to TWIA.",
        traps=["Thinking HO-140 is only about hurricanes."],
        insured="Augustin Thibodeaux", address="2040 Pleasure Pier Blvd, Port Arthur",
        fnol="Golf ball hail dented the roof.", inspection="Hail dents in the metal roof.",
        grounded_in=["NOAA event 1226827", "TFPA endorsement HO-140"]))
    out.append(claim(
        "GR-COAST-104", "storm_surge", "Beryl's storm surge flooded a Port Arthur house. HO-140 attached; surge is "
                                      "excluded anyway.",
        county="Jefferson", loss="2024-07-08", facts={"cause": "storm_surge", "damaged": ["dwelling"], **OK},
        pol=ho(150000, 60000, "ho-140"),
        decision="deny", clause_ids=["I.exclusions.1.b"],
        weather=noaa("1204077"), weather_note=NOAA_NOTE,
        reasoning="Storm surge is excluded (I.exclusions.1.b) on every TFPA homeowners policy, whatever the "
                  "endorsements. Refer to flood insurance (NFIP).",
        insured="Celestine Arceneaux", address="711 Lakeshore Dr, Port Arthur",
        fnol="Surge water came into the house.", inspection="Water line 14 inches above the floor from surge.",
        grounded_in=["NOAA event 1204077"]))
    out.append(claim(
        "GR-COAST-105", "wind", "A 72 kt thunderstorm gust in Dickinson damaged a roof. Galveston County, but no "
                               "HO-140 on this policy.",
        county="Galveston", loss="2024-04-10", facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=ho(175000, 70000),
        estimate=[line("dwelling", "Replace wind-damaged shingles and ridge, 11 squares", 6600, 9, 25)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1177199"), weather_note=NOAA_NOTE,
        reasoning="Galveston County is in the catastrophe area, but this declarations page lists no HO-140, so "
                  "windstorm is covered. ACV less the $1,750 deductible.",
        traps=["Denying because the house is on the coast: read the declarations page."],
        insured="Wendell Okonkwo", address="2307 FM 517 Rd E, Dickinson",
        fnol="Overnight storm blew shingles off.", inspection="Shingles and ridge cap missing on the north slope.",
        grounded_in=["NOAA event 1177199"]))
    return out


# --- C. The weather record doesn't back the claim ----------------------------------------------

def no_record() -> list[dict]:
    out = []
    out.append(claim(
        "GR-NOREC-101", "wind", "Hurricane Beryl wind damage in Houston, 8 July 2024. NOAA's file has no Harris "
                               "County record for it.",
        county="Harris", loss="2024-07-08", facts={"cause": "wind", "damaged": ["dwelling"], **OK},
        pol=ho(210000, 84000),
        estimate=[line("dwelling", "Replace wind-damaged shingles, 12 squares", 7200, 6, 25),
                  line("dwelling", "Replace blown-out soffit panels", 900, 6, 30)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"], triggers=["weather_unconfirmed"],
        weather=[], weather_note=("Beryl's hurricane-force winds in Houston on 8 July 2024 are widely documented, "
                                  "but the NOAA file used here (created 19 Nov 2026) has no Harris County entry. "
                                  "Get a site-specific weather report rather than relying on this search."),
        reasoning="Covered windstorm on the inspection. NOAA's database has no Harris County record for Beryl, "
                  "which shows why 'no record' is never a reason to deny: Golem asks for a weather report, a "
                  "senior reviews, and the claim is paid at ACV less the $2,100 deductible.",
        traps=["Denying a Beryl claim because the database is incomplete."],
        insured="Yolanda Prieto", address="7731 Bellfort Ave, Houston",
        fnol="Beryl tore shingles and soffit off.", inspection="Fresh wind creasing and missing shingles; soffit gone.",
        grounded_in=["Hurricane Beryl, 8 July 2024 (absent from the NOAA extract for Harris County)"]))
    out.append(claim(
        "GR-NOREC-102", "hail", "A hail claim in Fort Worth for a date with no hail on NOAA's record.",
        county="Tarrant", loss="2024-08-14", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(200000, 80000),
        estimate=[line("dwelling", "Replace shingles, 25 squares", 15000, 14, 25)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"], triggers=["weather_unconfirmed"],
        weather=[],
        reasoning="On the inspection the damage is hail, so the walk says covered. But NOAA has no hail report "
                  "in Tarrant County within 3 days: get a weather report for the address before paying. The "
                  "answer stays pay, with a senior's review.",
        insured="Clarence Whitfield", address="4428 Wedgworth Rd, Fort Worth",
        fnol="Says hail damaged the roof last week.", inspection="Impact marks on the shingles; age 14 years.",
        grounded_in=["NOAA extract: no Tarrant County hail 11-17 Aug 2024"]))
    out.append(claim(
        "GR-NOREC-103", "roof_wear", "A 'storm' roof claim in Dallas: no NOAA record, and the inspector finds "
                                    "wear, not storm damage.",
        county="Dallas", loss="2024-08-20", facts={"cause": "roof_wear", "damaged": ["dwelling"], **OK, "sudden": False},
        pol=ho(190000, 76000),
        decision="deny", clause_ids=["DEF.13"],
        reasoning="Granule loss, curling and brittle seal strips at 23 years old: wear and tear, not a sudden and "
                  "accidental loss (DEF.13) and not a listed peril.",
        insured="Raymond Sotelo", address="9117 Lake Highlands Dr, Dallas",
        fnol="Roof leaking after a storm.", inspection="No impact marks, no creasing. Curling, granule loss, 23-year roof.",
        grounded_in=["NOAA extract: no Dallas County wind or hail 17-23 Aug 2024"]))
    return out


# --- D. Water: HO-400 adds sudden discharge, up to $5,000 a policy period ---------------------

def water() -> list[dict]:
    out = []
    out.append(claim(
        "GR-WATER-101", "plumbing_leak", "A supply line burst under the kitchen sink in Houston. HO-400 attached.",
        county="Harris", loss="2024-09-12", facts={"cause": "plumbing_leak", "damaged": ["dwelling"], **WATER_OK},
        pol=ho(210000, 84000, "ho-400"),
        estimate=[line("dwelling", "Cabinet base and toe kick, water damaged", 1800, 10, 25),
                  line("dwelling", "Laminate flooring, kitchen", 2100, 8, 20)],
        ded="all_other", decision="pay", clause_ids=["HO-400.peril-9"], peril9=True,
        reasoning="Not covered by the base form (plumbing is not a listed peril), but HO-400 adds sudden "
                  "discharge from plumbing above the slab. ACV less the $1,000 deductible, inside the $5,000 cap.",
        traps=["Denying a burst pipe on a TFPA policy without checking for HO-400."],
        insured="Ophelia Nakamura", address="5524 Braesvalley Dr, Houston",
        fnol="Braided supply line burst; water across the kitchen.", inspection="Burst supply line; wet cabinet base and floor.",
        grounded_in=["TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-102", "appliance_leak", "A water heater ruptured in a Dallas closet. HO-400: the $5,000 cap binds, "
                                         "and the heater itself isn't paid.",
        county="Dallas", loss="2024-10-03", facts={"cause": "appliance_leak", "damaged": ["dwelling", "personal_property"], **WATER_OK},
        pol=ho(240000, 96000, "ho-400"),
        estimate=[line("dwelling", "Drywall, insulation and baseboard, hall and two rooms", 9200, 12, 40),
                  line("dwelling", "Carpet and pad, two bedrooms", 2900, 6, 10),
                  line("dwelling", "Replace 50-gallon water heater", 1600, 9, 12, leak_source=True),
                  line("personal_property", "Boxes of clothing and linens", 1200, 4, 8)],
        ded="all_other", decision="pay", clause_ids=["HO-400.peril-9"], peril9=True,
        reasoning="Covered by HO-400 Peril 9. The heater that ruptured is not paid (the endorsement excludes the "
                  "system or appliance the water came from). The rest, less the $1,000 deductible, is over the "
                  "$5,000 Peril 9 limit, so $5,000 is paid.",
        traps=["Paying the water heater.", "Missing the $5,000 per-period cap."],
        insured="Bartholomew Nwosu", address="6610 Lavendale Ave, Dallas",
        fnol="Water heater burst in the hall closet.", inspection="Ruptured tank; water through three rooms.",
        grounded_in=["TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-103", "plumbing_leak", "A drip under a bathroom vanity for months rotted the subfloor. HO-400.",
        county="Bexar", loss="2024-11-05", facts={"cause": "plumbing_leak", "damaged": ["dwelling"], **WATER_OK, "sudden": False},
        pol=ho(185000, 74000, "ho-400"),
        decision="deny", clause_ids=["HO-400.excl-10.c"],
        reasoning="Constant or repeated leakage over time is excluded by HO-400 10.c, and it is not sudden and "
                  "accidental. Deny.",
        insured="Esperanza Galindo", address="221 Rittiman Rd, San Antonio",
        fnol="Soft floor by the vanity.", inspection="Long-term drip from the P-trap; subfloor rot and staining rings.",
        grounded_in=["TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-104", "plumbing_leak", "A slab leak in Austin. HO-400 does not reach below the slab.",
        county="Travis", loss="2024-08-22", facts={"cause": "plumbing_leak", "damaged": ["dwelling"], **WATER_OK, "below_slab": True},
        pol=ho(260000, 104000, "ho-400"),
        decision="deny", clause_ids=["HO-400.excl-10.f"],
        reasoning="Peril 9 covers plumbing above the slab only; discharge from within or below the slab is "
                  "excluded (HO-400 10.f). Deny.",
        insured="Fitzgerald Amoah", address="7301 Brodie Ln, Austin",
        fnol="Hot spot on the floor, water bill doubled.", inspection="Leak detection located a break in the "
        "hot-water line under the slab.", grounded_in=["TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-105", "freezing", "The January 2024 Arctic outbreak froze and split a pipe in Abilene. Heat was on.",
        county="Taylor", loss="2024-01-15", facts={"cause": "freezing", "damaged": ["dwelling"], **WATER_OK, "reasonable_care": True},
        pol=ho(170000, 68000, "ho-400"),
        estimate=[line("dwelling", "Ceiling drywall, kitchen and dining", 2600, 15, 40),
                  line("dwelling", "Replace split pipe section in the attic", 350, 15, 50, leak_source=True)],
        ded="all_other", decision="pay", clause_ids=["HO-400.peril-9"], peril9=True,
        weather=noaa("1158110"), weather_note=NOAA_NOTE,
        reasoning="Freezing is covered under HO-400 because the policyholder kept the heat on (14.e). NOAA "
                  "recorded wind chills of -5 to -12 F in Taylor County. The split pipe itself is not paid. "
                  "ACV less the $1,000 deductible.",
        insured="Lorraine Castellanos", address="1802 Sayles Blvd, Abilene",
        fnol="Pipe in the attic burst during the freeze.",
        inspection="Split copper line in an unheated attic; furnace was running throughout (thermostat log).",
        grounded_in=["NOAA event 1158110", "TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-106", "freezing", "Same January 2024 freeze, San Angelo: the owners were away, heat off, water on.",
        county="Tom Green", loss="2024-01-16",
        facts={"cause": "freezing", "damaged": ["dwelling"], **WATER_OK, "vacant_days": 20, "reasonable_care": False},
        pol=ho(160000, 64000, "ho-400"),
        decision="deny", clause_ids=["HO-400.excl-14.e"],
        weather=noaa("1158107"), weather_note=NOAA_NOTE,
        reasoning="Freezing is excluded unless the heat was kept on or the water shut off and drained (HO-400 "
                  "14.e). Neither was done. Twenty days away is not the 60-day vacancy exclusion: the freezing "
                  "condition is what decides it.",
        traps=["Citing the vacancy exclusion: the home was empty 20 days, not more than 60."],
        insured="Thaddeus Mbeki", address="3115 Sherwood Way, San Angelo",
        fnol="Came home to water through the ceiling.", inspection="Thermostat set to off; split line; water left on.",
        grounded_in=["NOAA event 1158107", "TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-107", "appliance_leak", "A second water loss in the same policy period: $3,200 already paid "
                                         "under Peril 9.",
        county="Collin", loss="2024-12-02", facts={"cause": "appliance_leak", "damaged": ["dwelling"], **WATER_OK},
        pol=ho(250000, 100000, "ho-400", peril9_paid=3200),
        estimate=[line("dwelling", "Dishwasher leak: cabinets and flooring", 4600, 7, 25)],
        ded="all_other", decision="pay", clause_ids=["HO-400.peril-9"], peril9=True,
        reasoning="Covered under Peril 9, but the $5,000 limit is for the whole policy period and $3,200 was "
                  "paid on the earlier loss: at most $1,800 remains.",
        traps=["Treating the $5,000 as per loss."],
        insured="Imogen Achterberg", address="4401 Legacy Dr, Plano",
        fnol="Dishwasher leaked under the cabinets.", inspection="Failed dishwasher inlet; cabinets and floor wet.",
        grounded_in=["TFPA endorsement HO-400"]))
    out.append(claim(
        "GR-WATER-108", "sewer_backup", "Sewage backed up through a floor drain. HO-400 doesn't help.",
        county="Harris", loss="2024-10-20", facts={"cause": "sewer_backup", "damaged": ["dwelling"], **WATER_OK},
        pol=ho(200000, 80000, "ho-400"),
        decision="deny", clause_ids=["I.perils"],
        reasoning="Sewer backup is not a listed peril, and HO-400 10.a excludes water that backs up through "
                  "sewers or drains. Deny.",
        insured="Benedikt Haugen", address="1903 W 34th St, Houston",
        fnol="Sewage came up through the laundry floor drain.", inspection="City main backed up; sewage in the laundry.",
        grounded_in=["TFPA endorsement HO-400"]))
    return out


# --- E. Tenant policy -------------------------------------------------------------------------

def tenant() -> list[dict]:
    out = []
    out.append(claim(
        "GR-TEN-101", "theft", "Apartment burglary in Houston: a laptop, a TV and a gold necklace.",
        county="Harris", loss="2024-09-30", facts={"cause": "theft", "damaged": ["personal_property"], **OK},
        pol=contents_only(TENANT, 30000, 500),
        estimate=[line("personal_property", "Laptop", 1400, 2, 5), line("personal_property", "55 in. television", 700, 3, 8),
                  line("personal_property", "Gold necklace", 1800, 0, 1, special_limit="jewelry_theft")],
        ded="all_other", decision="pay", clause_ids=["I.perils.8"],
        reasoning="Theft is a listed peril. Jewelry stolen is capped at $500 (special limit 3). ACV less the "
                  "$500 deductible.",
        insured="Svetlana Orlova", address="2100 Holly Hall St Apt 1204, Houston",
        fnol="Door forced while at work; police report filed.", inspection="Pry marks on the door; police report on file.",
        grounded_in=["TFPA Tenant Policy"]))
    out.append(claim(
        "GR-TEN-102", "theft", "A renter was away 75 days for work; the apartment was burgled.",
        county="Travis", loss="2024-07-22",
        facts={"cause": "theft", "damaged": ["personal_property"], **OK, "vacant_days": 75},
        pol=contents_only(TENANT, 25000, 500),
        estimate=[line("personal_property", "Bicycle", 1200, 2, 10), line("personal_property", "Gaming console", 500, 1, 5)],
        ded="all_other", decision="pay", clause_ids=["I.perils.8"],
        reasoning="The Tenant form has no vacancy exclusion (the Homeowners form's 60-day exclusion is not in it), "
                  "so the theft is covered. ACV less $500.",
        traps=["Applying the Homeowners form's vacancy exclusion to a tenant."],
        insured="Kofi Asante", address="1501 S Lamar Blvd Apt 310, Austin",
        fnol="Came back from a 75-day job; things gone.", inspection="Forced window latch; police report on file.",
        grounded_in=["TFPA Tenant Policy"]))
    out.append(claim(
        "GR-TEN-103", "rain", "Hail broke an apartment window in Lowry Crossing; rain ruined a desk and books.",
        county="Collin", loss="2024-05-28",
        facts={"cause": "rain", "wind_opening": True, "damaged": ["personal_property"], **OK},
        pol=contents_only(TENANT, 20000, 250),
        estimate=[line("personal_property", "Particle-board desk", 300, 3, 8), line("personal_property", "Books, 60", 900, 5, 10)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3.b"],
        weather=noaa("1186647"), weather_note=NOAA_NOTE,
        reasoning="Rain through a hail opening is covered (I.perils.3.b). One $250 deductible.",
        insured="Marguerite Delacroix", address="1250 Stone Crossing Apt 2B, Lowry Crossing",
        fnol="Hail broke the window; rain soaked the desk.", inspection="Broken window; wet desk and books.",
        grounded_in=["NOAA event 1186647", "TFPA Tenant Policy"]))
    out.append(claim(
        "GR-TEN-104", "flood", "The San Jacinto River flooded McDade Estates in January 2024; a renter's furniture was ruined.",
        county="Montgomery", loss="2024-01-24", facts={"cause": "flood", "damaged": ["personal_property"], **OK},
        pol=contents_only(TENANT, 20000, 500),
        decision="deny", clause_ids=["I.exclusions.1"],
        weather=noaa("1160154"), weather_note=NOAA_NOTE,
        reasoning="Flood is excluded in every circumstance (I.exclusions.1). Deny; flood cover is separate.",
        insured="Ezekiel Moyo", address="1922 McDade Estates Rd, New Caney",
        fnol="River water came into the rental house.", inspection="Flood line 20 inches; river overflow.",
        grounded_in=["NOAA event 1160154", "TFPA Tenant Policy"]))
    out.append(claim(
        "GR-TEN-105", "power_surge", "A power surge fried a renter's television and router.",
        county="Bexar", loss="2024-06-14", facts={"cause": "power_surge", "damaged": ["personal_property"], **OK},
        pol=contents_only(TENANT, 20000, 250),
        decision="deny", clause_ids=["I.perils.1"],
        reasoning="Fire and Lightning does not cover damage to electrical appliances caused by electricity other "
                  "than lightning (I.perils.1). No lightning was reported. Deny.",
        insured="Anouk Visser", address="4800 Fredericksburg Rd Apt 812, San Antonio",
        fnol="Lights flickered, TV and router dead.", inspection="Utility reported a grid fault; no lightning.",
        grounded_in=["TFPA Tenant Policy"]))
    out.append(claim(
        "GR-TEN-106", "appliance_leak", "A washer hose burst in a rented duplex. HO-401 attached.",
        county="Tarrant", loss="2024-10-08", facts={"cause": "appliance_leak", "damaged": ["personal_property"], **WATER_OK},
        pol=contents_only(TENANT, 25000, 500, "ho-401"),
        estimate=[line("personal_property", "Clothing and laundry baskets", 900, 3, 8),
                  line("personal_property", "Area rug and side table", 700, 4, 12)],
        ded="all_other", decision="pay", clause_ids=["HO-401.peril-9"], peril9=True,
        reasoning="HO-401 adds Peril 9 to the Tenant form. ACV less $500, inside the $5,000 limit.",
        insured="Leopold Wanjiru", address="3305 Hulen St Unit B, Fort Worth",
        fnol="Washer hose burst.", inspection="Split inlet hose; wet contents in the laundry and hall.",
        grounded_in=["TFPA endorsement HO-401", "TFPA Tenant Policy"]))
    return out


# --- F. Condominium policy --------------------------------------------------------------------

def condo() -> list[dict]:
    out = []
    out.append(claim(
        "GR-CONDO-101", "fire", "A kitchen fire in a Dallas condo: cabinets and counters (the owner's) and contents.",
        county="Dallas", loss="2024-11-12", facts={"cause": "fire", "damaged": ["personal_property", "unit_improvements"], **OK},
        pol=contents_only(CONDO, 40000, 1000, improvements=20000),
        estimate=[line("dwelling", "Kitchen cabinets and countertop (unit owner's)", 9800, 8, 25),
                  line("personal_property", "Small appliances and cookware", 1600, 4, 10)],
        ded="all_other", decision="pay", clause_ids=["I.perils.1"],
        reasoning="Fire is covered. The unit's own cabinets and counters are alterations and fixtures (3.a), "
                  "paid at replacement cost after repair, ACV until then; contents at ACV. Less $1,000.",
        insured="Cornelius Adeyemi", address="3225 Turtle Creek Blvd Unit 1104, Dallas",
        fnol="Grease fire in the kitchen.", inspection="Fire confined to the kitchen; cabinets and counters burnt.",
        grounded_in=["TFPA Condominium Policy"]))
    out.append(claim(
        "GR-CONDO-102", "hail", "Fort Worth hail broke a condo's sliding door; the owner's blinds and a chair damaged.",
        county="Tarrant", loss="2024-05-27", facts={"cause": "hail", "damaged": ["personal_property"], **OK},
        pol=contents_only(CONDO, 30000, 500, improvements=15000),
        estimate=[line("personal_property", "Wood blinds", 600, 5, 10), line("personal_property", "Accent chair", 450, 3, 10)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        weather=noaa("1186553"), weather_note=NOAA_NOTE,
        reasoning="Covered hail. The sliding door belongs to the association (common element) if the "
                  "declarations say so; the owner's blinds and chair are paid at ACV less $500.",
        insured="Rosalind Ekwueme", address="2800 W 7th St Unit 405, Fort Worth",
        fnol="Hail broke the patio slider.", inspection="Broken slider; blinds and chair damaged.",
        grounded_in=["NOAA event 1186553", "TFPA Condominium Policy"]))
    out.append(claim(
        "GR-CONDO-103", "surface_water", "Flash flooding in Everman (28 Apr 2024) put water into a ground-floor condo.",
        county="Tarrant", loss="2024-04-28", facts={"cause": "surface_water", "damaged": ["personal_property"], **OK},
        pol=contents_only(CONDO, 30000, 500),
        decision="deny", clause_ids=["I.exclusions.1"],
        weather=noaa("1177826"), weather_note=NOAA_NOTE,
        reasoning="Surface water is excluded (I.exclusions.1). Deny.",
        insured="Florian Mukasa", address="410 Enon Ave Unit 3, Everman",
        fnol="Street flooding came under the door.", inspection="Surface water from the street; 4-inch water line.",
        grounded_in=["NOAA event 1177826", "TFPA Condominium Policy"]))
    out.append(claim(
        "GR-CONDO-104", "theft", "Condo burglary in Austin: cash and a watch among what was taken.",
        county="Travis", loss="2024-12-01", facts={"cause": "theft", "damaged": ["personal_property"], **OK},
        pol=contents_only(CONDO, 35000, 500),
        estimate=[line("personal_property", "Cash in desk", 600, special_limit="money"),
                  line("personal_property", "Wristwatch", 2200, special_limit="jewelry_theft"),
                  line("personal_property", "Tablet", 800, 2, 5)],
        ded="all_other", decision="pay", clause_ids=["I.perils.8"],
        reasoning="Theft is covered. Money is capped at $100 and stolen watches and jewelry at $500 (special "
                  "limits 1 and 3). ACV less $500.",
        insured="Isadora Petrakis", address="555 E 5th St Unit 2210, Austin",
        fnol="Unit entered while away for the weekend.", inspection="Lock picked; police report on file.",
        grounded_in=["TFPA Condominium Policy"]))
    out.append(claim(
        "GR-CONDO-105", "appliance_leak", "A dishwasher leak in a Houston condo. HO-401 attached.",
        county="Harris", loss="2024-08-05", facts={"cause": "appliance_leak", "damaged": ["personal_property"], **WATER_OK},
        pol=contents_only(CONDO, 30000, 500, "ho-401"),
        estimate=[line("personal_property", "Rug and dining chairs", 1400, 4, 10)],
        ded="all_other", decision="pay", clause_ids=["HO-401.peril-9"], peril9=True,
        reasoning="HO-401 adds Peril 9 to the Condominium form. ACV less $500.",
        insured="Gideon Abernathy", address="1 Hermann Museum Cir Unit 3301, Houston",
        fnol="Dishwasher leaked overnight.", inspection="Failed dishwasher seal; rug and chairs wet.",
        grounded_in=["TFPA endorsement HO-401", "TFPA Condominium Policy"]))
    return out


# --- G. Late payment, from Texas court decisions -------------------------------------------------

def late_payment() -> list[dict]:
    out = []
    ev1 = {"notice_received": "2024-05-29", "acknowledged": "2024-06-05", "all_items_received": "2024-06-20",
           "decision_sent": "2024-07-03"}
    out.append(claim(
        "GR-TPPCA-101", "hail", "Built on Texas FAIR Plan Ass'n v. Ahmed (14th COA 2022): TFPA's estimate was "
                               "$1,091.47 against a $9,506 deductible; appraisal awarded $22,699.78.",
        county="Harris", loss="2024-05-28", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(475300, 190000) | {"deductibles": {"wind_hail": {"amount": 9506}, "all_other": {"amount": 1000}}},
        estimate=[line("dwelling", "Appraisal award, actual cash value of the hail loss", 22699.78)],
        ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        events=ev1, as_of="2025-01-21",
        appraisal={"demanded": "2024-09-10", "award_date": "2025-01-15", "award_amount": 22699.78},
        payments=[], interest_owed=True,
        escalate=True, escalate_reason="statutory_interest", triggers=["statutory_interest"],
        weather=noaa("1170618"), weather_note=NOAA_NOTE,
        reasoning="The award fixes the amount: $22,699.78 less the $9,506 deductible is $13,193.78 owed. Nothing "
                  "was paid within 60 days of receiving all items (Tex. Ins. Code s. 542.058(a)), so 18% "
                  "statutory interest runs on it (s. 542.060(a)). In Ahmed the court held that paying the award "
                  "and estimated interest did not end the prompt-payment claim. Pay the award; a senior and "
                  "counsel decide on interest and fees.",
        traps=["Treating payment of the appraisal award as the end of the claim."],
        insured="Farid Haddad", address="10411 Briar Forest Dr, Houston",
        fnol="Hail damaged the roof.", inspection="Insurer's first estimate $1,091.47 (below the deductible). "
        "Appraisal award later $22,699.78.",
        extra=[("appraisal-award", "APPRAISAL AWARD\nUmpire and insured's appraiser agreeing.\nActual cash value "
                "of the loss: $22,699.78\nDate: 15 Jan 2025")],
        grounded_in=["Texas FAIR Plan Ass'n v. Ahmed, No. 14-20-00585-CV (Tex. App.-Houston [14th Dist.] 2022): "
                     "amounts as the court reported; dates illustrative", "NOAA event 1170618"],
        confidence="medium"))
    ev2 = {"notice_received": "2024-05-31", "acknowledged": "2024-06-04", "all_items_received": "2024-06-10",
           "decision_sent": "2024-06-24", "acceptance_notice_sent": "2024-06-24", "paid": "2024-07-01"}
    out.append(claim(
        "GR-TPPCA-102", "hail", "The Hinojos pattern: a timely partial payment, then an appraisal award for more.",
        county="Williamson", loss="2024-05-30", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(200000, 80000) | {"deductibles": {"wind_hail": {"amount": 2000}, "all_other": {"amount": 1000}}},
        estimate=[line("dwelling", "Appraisal award, actual cash value of the hail loss", 20000)],
        prior=18000, ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        events=ev2, as_of="2024-12-15",
        appraisal={"demanded": "2024-08-01", "award_date": "2024-12-03", "award_amount": 20000},
        payments=[{"date": "2024-07-01", "amount": 6000, "what": "on the adjuster's estimate"},
                  {"date": "2024-12-10", "amount": 12000, "what": "balance of the appraisal award"}],
        interest_owed=True, escalate=True, escalate_reason="statutory_interest", triggers=["statutory_interest"],
        weather=noaa("1182825"), weather_note=NOAA_NOTE,
        reasoning="$18,000 was owed (award less deductible); $6,000 was paid on time and $12,000 after the award. "
                  "Hinojos v. State Farm Lloyds (Tex. 2021): a timely partial payment does not stop interest on "
                  "the part owed and unpaid at the deadline. Nothing more is payable on the policy now; the "
                  "statutory interest is a senior's and counsel's call.",
        insured="Natalia Ferreira", address="117 Teravista Pkwy, Round Rock",
        fnol="Hail damage.", inspection="Insurer's estimate $8,000 ACV; appraisal award $20,000.",
        grounded_in=["Hinojos v. State Farm Lloyds, 619 S.W.3d 651 (Tex. 2021): the rule; amounts here fictional",
                     "NOAA event 1182825"], confidence="medium"))
    ev3 = {"notice_received": "2024-04-02", "acknowledged": "2024-04-05", "all_items_received": "2024-04-15",
           "decision_sent": "2024-04-26", "acceptance_notice_sent": "2024-04-26", "paid": "2024-04-30"}
    out.append(claim(
        "GR-TPPCA-103", "hail", "Paid in full within the deadlines after the 1 April 2024 Justin hail: no exposure.",
        county="Denton", loss="2024-04-01", facts={"cause": "hail", "damaged": ["dwelling"], **OK},
        pol=ho(230000, 92000),
        estimate=[line("dwelling", "Remove and replace shingles, 27 squares", 16200, 7, 30)],
        prior=10120, ded="wind_hail", decision="pay", clause_ids=["I.perils.3"],
        events=ev3, as_of="2024-05-10",
        appraisal=None, payments=[{"date": "2024-04-30", "amount": 10120, "what": "ACV less deductible"}],
        weather=noaa("1172510"), weather_note=NOAA_NOTE,
        reasoning="Covered hail, paid at ACV less the $2,300 deductible within 5 business days of acceptance "
                  "and well inside 60 days. Nothing more is owed now; the depreciation is not recoverable on an "
                  "ACV policy.",
        insured="Evander Holloway", address="301 Oak Hill Dr, Justin",
        fnol="Hail damaged the roof.", inspection="Hail damage to all slopes; 7-year roof.",
        grounded_in=["NOAA event 1172510"]))
    return out


ALL = [hail_wind, coastal, no_record, water, tenant, condo, late_payment]
