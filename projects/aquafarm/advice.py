from dataclasses import dataclass


@dataclass(frozen=True)
class FieldEstimate:
    soil_status: str
    water_mm: float
    yield_kg: float


def estimate(area_m2, moisture, target_moisture, root_depth_mm, forecast_rain_mm,
             expected_yield_kg_per_ha, harvest_fraction):
    if not (0 <= moisture <= 100 and 0 <= target_moisture <= 100):
        raise ValueError("Moisture percentages must be between 0 and 100")
    if (area_m2 < 0 or root_depth_mm < 0 or forecast_rain_mm < 0 or
            expected_yield_kg_per_ha < 0 or not 0 <= harvest_fraction <= 1):
        raise ValueError("Invalid field dimensions or harvest assumptions")
    deficit = root_depth_mm * (target_moisture - moisture) / 100
    soil = "Below target" if deficit > 0 else "At or above target"
    net_water = max(0, deficit - forecast_rain_mm)
    harvest = area_m2 / 10_000 * expected_yield_kg_per_ha * harvest_fraction
    return FieldEstimate(soil, net_water, harvest)
