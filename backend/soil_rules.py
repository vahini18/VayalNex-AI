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
    """
    Preliminary rule-based soil screening for chilli cultivation.
    Returns a 5-part farmer-friendly explanation for each reported parameter:
      1. meaning
      2. concern
      3. chilli_impact
      4. next_step
      5. lab_advice
    Also retains legacy keys (finding, possible_impact, recommended_solution, reason)
    for seamless frontend backward compatibility.
    """
    measurements = {
        "pH": ph,
        "EC (dS/m)": ec_ds_m,
        "Organic carbon (%)": organic_carbon_percent,
        "Nitrogen (kg/ha)": nitrogen_kg_ha,
        "Phosphorus (kg/ha)": phosphorus_kg_ha,
        "Potassium (kg/ha)": potassium_kg_ha,
    }

    missing = [name for name, value in measurements.items() if value is None]
    observations = []

    def add_observation(
        parameter: str,
        value: float,
        unit: str,
        status: str,
        meaning: str,
        concern: str,
        chilli_impact: str,
        next_step: str,
        lab_advice: str,
    ):
        observations.append({
            "parameter": parameter,
            "value": value,
            "unit": unit,
            "status": status,
            # New 5-part farmer-friendly structure
            "meaning": meaning,
            "concern": concern,
            "chilli_impact": chilli_impact,
            "next_step": next_step,
            "lab_advice": lab_advice,
            # Backward-compatible keys for existing React UI
            "finding": meaning,
            "possible_impact": chilli_impact,
            "recommended_solution": next_step,
            "reason": lab_advice,
        })

    # 1. Soil pH (ideal general range for chilli: ~6.0–7.5)
    if ph is not None:
        if not 0 <= ph <= 14:
            raise ValueError("pH must be between 0 and 14.")

        if ph < 5.5:
            add_observation(
                "Soil pH", ph, "", "low-acidic",
                f"Soil pH {ph} is strongly acidic.",
                "High concern: soil acidity can restrict nutrient uptake.",
                "In acidic soil, chilli roots may struggle to absorb phosphorus, calcium, and magnesium, leading to stunted growth.",
                "Avoid applying extra chemical fertilizers right away. Collect a fresh soil sample and ask your local agricultural officer whether liming is appropriate.",
                "Required: confirm acidity and exact soil-amendment quantity using a laboratory lime-requirement test."
            )
        elif ph < 6.0:
            add_observation(
                "Soil pH", ph, "", "slightly-acidic",
                f"Soil pH {ph} is slightly acidic.",
                "Mild concern: borderline for chilli cultivation.",
                "Most chilli varieties tolerate slightly acidic soil, though nutrient availability may dip slightly below pH 6.0.",
                "Monitor crop vigour and incorporate well-decomposed organic matter as per local guidance.",
                "Recommended: re-check pH during your next routine soil test before making any pH corrections."
            )
        elif ph <= 7.5:
            add_observation(
                "Soil pH", ph, "", "optimal",
                f"Soil pH {ph} is near-neutral.",
                "No immediate pH concern.",
                "Your soil pH is within a generally suitable range for chilli cultivation, supporting healthy root nutrient uptake.",
                "No pH correction is indicated. Maintain regular soil testing and review your remaining nutrient values.",
                "Routine testing once per cropping season or year is sufficient unless crop symptoms appear."
            )
        else:
            add_observation(
                "Soil pH", ph, "", "high-alkaline",
                f"Soil pH {ph} is alkaline.",
                "Moderate to high concern: alkalinity can lock up key nutrients.",
                "Chilli plants in alkaline soil often show yellowing leaves due to reduced iron and zinc availability.",
                "Avoid applying alkaline soil inputs. Focus on drainage and consult your local agricultural office about organic matter or gypsum options.",
                "Required: confirm the cause of alkalinity and salt levels with a recognised soil-testing laboratory."
            )

    # 2. Electrical Conductivity (EC) — general preliminary screening (method matters)
    if ec_ds_m is not None:
        if ec_ds_m < 0:
            raise ValueError("EC cannot be negative.")

        method_note = f" (method noted: {ec_method})" if ec_method else ""
        if ec_ds_m <= 1.0:
            add_observation(
                "Soil EC", ec_ds_m, "dS/m", "normal",
                f"EC is {ec_ds_m} dS/m{method_note}, indicating low soluble salts under general screening.",
                "No immediate salinity concern.",
                "Low salinity is generally favourable for chilli seed germination and root health.",
                "Continue good irrigation and drainage practices to prevent salt buildup over time.",
                "Verify the laboratory testing method (e.g., 1:2 soil-water vs. saturation paste) when comparing reports."
            )
        elif ec_ds_m <= 2.0:
            add_observation(
                "Soil EC", ec_ds_m, "dS/m", "moderate",
                f"EC is {ec_ds_m} dS/m{method_note}, indicating moderate soluble salts.",
                "Mild concern: chilli is moderately sensitive to salinity.",
                "Slightly elevated salts can slow early growth and reduce fruit yield if soil dries out between irrigations.",
                "Ensure adequate drainage, test irrigation water quality, and avoid over-applying soluble fertilizers.",
                "Confirm with your lab which EC extraction method was used, as thresholds vary by method."
            )
        else:
            add_observation(
                "Soil EC", ec_ds_m, "dS/m", "high-saline",
                f"EC is {ec_ds_m} dS/m{method_note}, indicating elevated salinity.",
                "High concern: salt stress risk.",
                "High soil salinity can cause root stress, leaf scorching, flower drop, and noticeably lower chilli yields.",
                "Stop heavy fertilizer applications temporarily and check irrigation water salinity with your local agricultural extension office.",
                "Required: request a full salinity/sodicity and irrigation-water test before taking reclamation steps."
            )

    # 3. Organic Carbon (%) — general Indian soil fertility screening bands
    if organic_carbon_percent is not None:
        if organic_carbon_percent < 0:
            raise ValueError("Organic carbon cannot be negative.")

        if organic_carbon_percent < 0.5:
            add_observation(
                "Organic carbon", organic_carbon_percent, "%", "low",
                f"Organic carbon is {organic_carbon_percent}%, which is generally classified as low.",
                "Moderate concern: low soil organic matter.",
                "Low organic carbon reduces moisture retention and soil microbe activity, making chilli more sensitive to heat stress.",
                "Plan to incorporate well-decomposed FYM/compost before the next sowing cycle following local crop recommendations.",
                "Confirm with a recognised soil-testing lab and track changes seasonally."
            )
        elif organic_carbon_percent <= 0.75:
            add_observation(
                "Organic carbon", organic_carbon_percent, "%", "medium",
                f"Organic carbon is {organic_carbon_percent}%, which is generally classified as medium.",
                "Low concern: acceptable baseline.",
                "Provides moderate soil structure and moisture-holding support for chilli roots.",
                "Maintain soil health by continuing regular organic matter additions and crop rotation.",
                "Routine annual testing is sufficient."
            )
        else:
            add_observation(
                "Organic carbon", organic_carbon_percent, "%", "high",
                f"Organic carbon is {organic_carbon_percent}%, which is generally classified as high.",
                "No concern: strong organic matter level.",
                "Healthy organic carbon supports strong root aeration, water retention, and nutrient cycling in chilli.",
                "Maintain current soil management practices and avoid unnecessary excess organic dumping.",
                "Verify lab units (%) if this value is unexpectedly high (e.g., > 2%)."
            )

    # 4. NPK — general Indian soil-test reference bands (preliminary only)
    npk_rules = [
        ("Nitrogen", nitrogen_kg_ha, 280.0, 560.0, "leafy growth and canopy development"),
        ("Phosphorus", phosphorus_kg_ha, 10.0, 25.0, "root development, flowering, and fruit set"),
        ("Potassium", potassium_kg_ha, 108.0, 280.0, "disease tolerance, fruit quality, and water balance"),
    ]

    for name, value, low_cutoff, high_cutoff, role in npk_rules:
        if value is None:
            continue
        if value < 0:
            raise ValueError(f"{name} cannot be negative.")

        ref_note = f" (reference: {npk_reference})" if npk_reference else ""
        if value < low_cutoff:
            status = "low"
            meaning = f"{name} is {value} kg/ha{ref_note}, preliminarily in the low range."
            concern = f"Moderate concern: low {name.lower()} can limit chilli productivity."
            chilli_impact = f"Deficiency may restrict {role}."
            next_step = (
                f"Do not guess a fertilizer dose. Ask your local agricultural officer or "
                f"verified regional guide for a chilli-specific {name.lower()} plan."
            )
        elif value <= high_cutoff:
            status = "medium"
            meaning = f"{name} is {value} kg/ha{ref_note}, preliminarily in the medium range."
            concern = "Low concern: baseline availability appears reasonable."
            chilli_impact = f"Supports normal {role} under balanced cultivation practices."
            next_step = "Follow standard regional chilli nutrient guidelines without over-applying."
        else:
            status = "high"
            meaning = f"{name} is {value} kg/ha{ref_note}, preliminarily in the high range."
            concern = f"Watch out: excess {name.lower()} can cause nutrient imbalance or unnecessary cost."
            chilli_impact = f"High levels may not improve {role} and can sometimes stress crop balance."
            next_step = f"Hold off on extra {name.lower()} inputs until confirmed by your local agricultural advisor."

        add_observation(
            name, value, "kg/ha", status,
            meaning, concern, chilli_impact, next_step,
            "Thresholds vary by soil-test method (e.g., Olsen vs. Bray for Phosphorus). Always confirm with your lab report and local university/extension guidelines."
        )

    return {
        "crop": "chilli",
        "analysis_type": "preliminary-rule-based-screening",
        "measurements": measurements,
        "missing_parameters": missing,
        "observations": observations,
        "recommendations": [
            "Use a recent soil-test report from a recognised laboratory.",
            "Confirm the testing method and units (especially for EC and Phosphorus) before acting.",
            "Follow verified local chilli cultivation recommendations before applying fertilizers or soil amendments.",
            "Combine soil results with crop-stage guidance and leaf-disease monitoring for better decisions.",
        ],
        "notice": (
            "This is preliminary rule-based screening using general reference bands, "
            "not a confirmed laboratory diagnosis or a fertilizer prescription."
        ),
    }