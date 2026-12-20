from datetime import date, timedelta
from typing import Literal, Optional


STAGES = [
    {
        "stage_id": "nursery",
        "name": "Nursery / Establishment",
        "day_start": 0,
        "day_end": 30,
        "focus": "Seed germination, strong seedling roots, and damping-off prevention.",
        "checklist": [
            "Keep nursery beds/trays moist but never waterlogged.",
            "Provide partial shade during harsh midday sun if raising seedlings.",
            "Inspect young stems and leaves daily for wilting or early sucking pests.",
            "Harden seedlings (reduce water slightly) 4–5 days before transplanting.",
        ],
        "red_flags": [
            "Seedlings falling over at the soil line (possible damping-off).",
            "Curling or crinkled young leaves (check for thrips/mites).",
        ],
    },
    {
        "stage_id": "vegetative",
        "name": "Vegetative Growth",
        "day_start": 31,
        "day_end": 55,
        "focus": "Root expansion, branching, and building a healthy leaf canopy.",
        "checklist": [
            "Ensure uniform irrigation and avoid standing water around the collar region.",
            "Keep rows weed-free to reduce competition for moisture and nutrients.",
            "Monitor undersides of leaves for aphids, thrips, or whiteflies.",
            "Follow your local agricultural office schedule for any top-dressing.",
        ],
        "red_flags": [
            "Yellowing lower leaves or slow branching (check soil test / drainage).",
            "Upward or downward leaf curl across multiple plants.",
        ],
    },
    {
        "stage_id": "flowering",
        "name": "Flowering & Bud Initiation",
        "day_start": 56,
        "day_end": 75,
        "focus": "Protecting flower retention and preventing heat or moisture stress.",
        "checklist": [
            "Maintain steady soil moisture — sudden dry-wet cycles trigger flower drop.",
            "Avoid unnecessary heavy nitrogen applications that push leaves over flowers.",
            "Check flowers gently for thrips or bud mites.",
            "Run a quick leaf scan in VayalNex AI Disease Detection if spots appear.",
        ],
        "red_flags": [
            "Heavy flower drop after hot winds or missed irrigation.",
            "Dark sunken spots on stems or early buds.",
        ],
    },
    {
        "stage_id": "fruiting",
        "name": "Fruiting & Pod Development",
        "day_start": 76,
        "day_end": 100,
        "focus": "Pod sizing, color development, and reducing fruit rot risk.",
        "checklist": [
            "Avoid overhead watering late in the evening to reduce fungal humidity.",
            "Support heavy branches if needed so pods do not touch wet soil.",
            "Watch for fruit borer entry holes or anthracnose (die-back) lesions.",
            "Prepare clean crates/baskets and shade for upcoming picking.",
        ],
        "red_flags": [
            "Soft, dark, or sunken patches on developing pods.",
            "Sudden wilting of isolated branches.",
        ],
    },
    {
        "stage_id": "harvest",
        "name": "Harvest & Post-Harvest Window",
        "day_start": 101,
        "day_end": 180,
        "focus": "Timely picking, grading, and moisture management for better market price.",
        "checklist": [
            "Pick during cool morning hours to preserve freshness and pod weight.",
            "Separate damaged, discoloured, or diseased pods before packing.",
            "Avoid piling damp pods in closed sacks to prevent heating and rot.",
            "Check VayalNex AI Market Intelligence before deciding to sell immediately or store (for dry chilli).",
        ],
        "red_flags": [
            "Over-mature pods left on the plant (slows down new flush production).",
            "White/black fungal growth during storage or drying.",
        ],
    },
]


def build_cultivation_plan(
    sowing_date: date,
    variety_type: Literal["green", "dry"] = "green",
    reference_date: Optional[date] = None,
    soil_status_summary: Optional[str] = None,
):
    today = reference_date or date.today()
    days_since_sowing = (today - sowing_date).days

    if days_since_sowing < 0:
        days_until_sowing = abs(days_since_sowing)
        current_stage = {
            "stage_id": "pre_sowing",
            "name": "Pre-Sowing Preparation",
            "day_start": -30,
            "day_end": -1,
            "focus": f"Sowing is planned in {days_until_sowing} day(s). Focus on soil readiness and seed selection.",
            "checklist": [
                "Complete a soil test and review it in VayalNex AI Soil Intelligence.",
                "Plough and incorporate well-decomposed organic matter as per regional guidance.",
                "Arrange good drainage channels and certified, disease-tolerant chilli seeds.",
            ],
            "red_flags": [
                "Skipping soil testing before applying basal inputs.",
                "Using unverified seeds with unknown germination history.",
            ],
        }
    else:
        current_stage = STAGES[-1]
        for stage in STAGES:
            if stage["day_start"] <= days_since_sowing <= stage["day_end"]:
                current_stage = stage
                break

    # Approximate harvest windows from sowing date (varies by variety & climate)
    if variety_type == "green":
        harvest_start_days = 75
        harvest_end_days = 95
        maturity_signs = [
            "Pods reach full variety-specific length and firm glossy green colour.",
            "Seeds inside are developing cleanly without woody skin.",
            "Stems snap cleanly during morning harvest.",
        ]
        storage_tip = "Keep harvested green chillies cool, shaded, and well-ventilated; sell quickly for best freshness."
    else:
        harvest_start_days = 105
        harvest_end_days = 135
        maturity_signs = [
            "Pods turn deep uniform red and begin slight natural wrinkling.",
            "Pods feel crisp as moisture drops during late ripening.",
            "Easy separation from the plant with minimal tearing.",
        ]
        storage_tip = "Dry uniformly on clean tarpaulins/racks away from soil contact; store in dry, airtight bags only after thorough drying."

    harvest_window_start = sowing_date + timedelta(days=harvest_start_days)
    harvest_window_end = sowing_date + timedelta(days=harvest_end_days)

    soil_note = (
        f"Linked soil note: {soil_status_summary}"
        if soil_status_summary
        else "Tip: Complete a Soil Intelligence check to tailor field preparation to your lab values."
    )

    return {
        "crop": "chilli",
        "variety_type": variety_type,
        "sowing_date": sowing_date.isoformat(),
        "reference_date": today.isoformat(),
        "days_since_sowing": days_since_sowing,
        "current_stage": current_stage,
        "harvest_plan": {
            "estimated_start_date": harvest_window_start.isoformat(),
            "estimated_end_date": harvest_window_end.isoformat(),
            "maturity_indicators": maturity_signs,
            "post_harvest_tip": storage_tip,
        },
        "timeline": [
            {
                "stage_id": s["stage_id"],
                "name": s["name"],
                "day_range": f"Day {s['day_start']}–{s['day_end']}",
                "is_current": s["stage_id"] == current_stage["stage_id"],
            }
            for s in STAGES
        ],
        "soil_integration_note": soil_note,
        "notice": (
            "Stage timelines and harvest windows are indicative planning guides. "
            "Actual durations vary by chilli variety, transplanting date, weather, "
            "and local management practices."
        ),
    }