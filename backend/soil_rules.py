
from typing import Optional


def analyse_soil(
    ph: Optional[float] = None,
    ec_ds_m: Optional[float] = None,
    organic_carbon_percent: Optional[float] = None,
    nitrogen_kg_ha: Optional[float] = None,
    phosphorus_kg_ha: Optional[float] = None,
    potassium_kg_ha: Optional[float] = None,
    ec_method: Optional[str] = None,
    npk_reference: Optional[str] = None,
):
    measurements = {
        "pH": ph,
        "EC (dS/m)": ec_ds_m,
        "Organic carbon (%)": organic_carbon_percent,
        "Nitrogen (kg/ha)": nitrogen_kg_ha,
        "Phosphorus (kg/ha)": phosphorus_kg_ha,
        "Potassium (kg/ha)": potassium_kg_ha,
    }

    missing = [
        name for name, value in measurements.items()
        if value is None
    ]
    observations = []

    def add_observation(
        parameter, value, unit, status, finding, impact, solution, reason
    ):
        observations.append({
            "parameter": parameter,
            "value": value,
            "unit": unit,
            "status": status,
            "finding": finding,
            "possible_impact": impact,
            "recommended_solution": solution,
            "reason": reason,
        })

    # pH: preliminary screening only
    if ph is not None:
        if not 0 <= ph <= 14:
            raise ValueError("pH must be between 0 and 14.")

        if ph < 5.5:
            add_observation(
                "Soil pH", ph, "", "acidic",
                "Your soil is acidic according to this preliminary screening.",
                "Strong soil acidity can affect nutrient availability and crop growth.",
                "Confirm the result with a soil-testing laboratory. Ask your local agricultural expert whether a soil amendment is needed and in what quantity.",
                "The right treatment depends on soil type, the degree of acidity and a suitable soil test."
            )
        elif ph <= 7.5:
            add_observation(
                "Soil pH", ph, "", "near-neutral",
                "Your soil pH is near-neutral under this preliminary screening.",
                "This pH result alone does not indicate a need for pH correction.",
                "Do not apply lime or other pH-correcting materials based on this result alone. Review the remaining soil-test results.",
                "Soil suitability also depends on nutrient levels, soil properties and local crop guidance."
            )
        else:
            add_observation(
                "Soil pH", ph, "", "alkaline",
                "Your soil is alkaline according to this preliminary screening.",
                "High soil pH can reduce the availability of certain nutrients.",
                "Confirm the result and consult a local agricultural expert before choosing a soil treatment.",
                "The appropriate action depends on soil properties, the cause of alkalinity and local recommendations."
            )

    # EC: interpretation requires the laboratory method
    if ec_ds_m is not None:
        if ec_ds_m < 0:
            raise ValueError("EC cannot be negative.")

        add_observation(
            "Soil EC", ec_ds_m, "dS/m", "needs-method-context",
            "Your soil electrical conductivity (EC) has been recorded.",
            "EC can help assess soluble salts, but its meaning depends on the testing method.",
            "Check the laboratory method and ask whether the result indicates a salinity concern before taking corrective action.",
            "EC values from different soil-testing methods may not be directly comparable."
        )

    # These values are recorded, not classified without suitable references.
    nutrient_values = [
        (
            "Organic carbon", organic_carbon_percent, "%",
            "Organic carbon helps describe the soil's organic matter condition."
        ),
        (
            "Nitrogen", nitrogen_kg_ha, "kg/ha",
            "Nitrogen supports leafy growth, but the correct interpretation depends on the soil-test method and local reference."
        ),
        (
            "Phosphorus", phosphorus_kg_ha, "kg/ha",
            "Phosphorus supports root development and other plant processes, but this value cannot be classified without a suitable reference."
        ),
        (
            "Potassium", potassium_kg_ha, "kg/ha",
            "Potassium supports plant functions and crop development, but this value cannot be classified without a suitable reference."
        ),
    ]

    for parameter, value, unit, explanation in nutrient_values:
        if value is not None:
            if value < 0:
                raise ValueError(f"{parameter} cannot be negative.")

            add_observation(
                parameter, value, unit, "needs-reference",
                f"{parameter} value recorded: {value} {unit}.",
                explanation,
                "Compare this result with an appropriate laboratory reference and verified chilli recommendations for your region before deciding whether any nutrient input is needed.",
                "A reliable recommendation depends on the test method, units, crop needs and regional agricultural guidance."
            )

    return {
        "crop": "chilli",
        "analysis_type": "preliminary-rule-based-screening",
        "measurements": measurements,
        "missing_parameters": missing,
        "observations": observations,
        "recommendations": [
            "Use a recent soil-test report from a recognised laboratory.",
            "Confirm the testing method and units before interpreting results.",
            "Use verified local chilli recommendations before applying fertilizer or soil amendments.",
            "Do not apply extra nutrients unless the soil results and crop guidance support the decision."
        ],
        "notice": (
            "This is preliminary soil guidance, not a confirmed diagnosis "
            "or a fertilizer prescription."
        ),
    }
