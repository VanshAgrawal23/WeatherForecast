"""
Intelligent, location-aware outdoor activity recommendation engine.
Evaluates multi-variable meteorological data and geographical context to generate
realistic, safety-conscious activity suggestions without inventing attractions.
"""

from typing import Any, Dict, List, Optional


def _is_polar_location(city_name: str, lat: Optional[float], country: Optional[str]) -> bool:
    """Detect polar / ice-cap regions (Antarctica / high Arctic) from coordinates or name."""
    if lat is not None and (lat <= -60.0 or lat >= 75.0):
        return True
    haystack = f"{city_name} {country or ''}".lower()
    polar_keywords = [
        "antarctica", "amundsen", "mcmurdo", "vostok", "south pole", "north pole",
        "svalbard", "greenland", "novolazarevskaya", "concordia", "davis station",
        "mawson station", "casey station", "esperanza station"
    ]
    return any(keyword in haystack for keyword in polar_keywords)


def _safe_float(val: Any) -> Optional[float]:
    try:
        if val is None:
            return None
        return float(val)
    except (ValueError, TypeError):
        return None


def _safe_int(val: Any) -> Optional[int]:
    try:
        if val is None:
            return None
        return int(val)
    except (ValueError, TypeError):
        return None


def get_activity_recommendations(
    city_name: str = "",
    temperature: Optional[float] = None,
    apparent_temperature: Optional[float] = None,
    weather_code: Optional[int] = None,
    wind_speed: Optional[float] = None,
    humidity: Optional[float] = None,
    precipitation: Optional[float] = None,
    precipitation_probability: Optional[float] = None,
    aqi: Optional[float] = None,
    uv_index: Optional[float] = None,
    is_day: Optional[int] = 1,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    country: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Evaluates weather conditions and location to return dynamic, context-aware activity recommendations.
    Always returns exactly 4 contextual activity recommendations with concrete rationales.
    """
    temp_c = _safe_float(temperature)
    feels_c = _safe_float(apparent_temperature)
    if feels_c is None:
        feels_c = temp_c
    code = _safe_int(weather_code)
    wind = _safe_float(wind_speed)
    precip = _safe_float(precipitation) or 0.0
    pop = _safe_float(precipitation_probability) or 0.0
    aqi_val = _safe_float(aqi)
    lat_val = _safe_float(lat)
    city_clean = (city_name or "").strip()

    # 1. SPECIAL CASE: Polar / Antarctic environment
    if _is_polar_location(city_clean, lat_val, country):
        temp_str = f"{temp_c:.1f}°C" if temp_c is not None else "sub-zero"
        return {
            "environment_type": "polar",
            "overall_badge": "Specialist Polar Environment",
            "overall_state": "unsafe",
            "recommendations": [
                {
                    "id": "polar_station",
                    "title": "Station Research & Base Operations",
                    "icon": "🔬",
                    "badge": "Sheltered / Base Only",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"Current temperature is {temp_str}. Polar environments have no municipal infrastructure; "
                        "sheltered station modules provide safe climate-controlled operations and life-support."
                    ),
                },
                {
                    "id": "polar_expedition",
                    "title": "Supervised Polar Expedition",
                    "icon": "🥾",
                    "badge": "Authorised Crew Only",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Outdoor movement requires certified polar guides, insulated survival gear, and active radio check-ins. "
                        "Casual independent exploration is strictly prohibited."
                    ),
                },
                {
                    "id": "polar_photography",
                    "title": "Base Ice & Wildlife Photography",
                    "icon": "📸",
                    "badge": "Brief Window Only",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Brief outdoor observation near heated shelter during clear visibility windows. "
                        "Keep all exposed skin and camera batteries shielded against severe frostbite."
                    ),
                },
                {
                    "id": "polar_indoor",
                    "title": "Indoor Conditioning & Stretching",
                    "icon": "🏠",
                    "badge": "Safe Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Stationary indoor workouts, mobility stretching, and wellness routines inside living quarters "
                        "sustain cardiovascular conditioning without hypothermia risk."
                    ),
                },
            ],
        }

    # 2. MISSING DATA FALLBACK: Conservative guidance
    if temp_c is None and code is None:
        return {
            "environment_type": "unknown",
            "overall_badge": "Weather Data Incomplete",
            "overall_state": "caution",
            "recommendations": [
                {
                    "id": "unknown_indoor_fitness",
                    "title": "Indoor Fitness & Core Mobility",
                    "icon": "🏋️",
                    "badge": "Safe Baseline",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "When live meteorological metrics are unverified, indoor exercise provides a controlled, "
                        "safe workout environment free of weather risks."
                    ),
                },
                {
                    "id": "unknown_cultural",
                    "title": "Indoor Cultural Venues & Reading",
                    "icon": "🏛️",
                    "badge": "Safe Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Sheltered indoor activities such as libraries, museums, or relaxation remain enjoyable "
                        "regardless of external atmospheric conditions."
                    ),
                },
                {
                    "id": "unknown_walking",
                    "title": "Cautious Neighborhood Walk",
                    "icon": "🚶",
                    "badge": "Check Outdoors First",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "A short walk near familiar shelter is possible; visually assess sky cover, rain, and road grip "
                        "before committing to longer routes."
                    ),
                },
                {
                    "id": "unknown_cycling",
                    "title": "Recreational Cycling",
                    "icon": "🚴",
                    "badge": "Inspect Roadway",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Confirm dry road surface, adequate daylight, and manageable wind speeds before cycling."
                    ),
                },
            ],
        }

    # Identify weather conditions
    is_storm = code is not None and code >= 95
    is_snow = (code is not None and ((71 <= code <= 77) or code in (85, 86))) or (temp_c is not None and temp_c <= 0 and (precip > 0 or (code is not None and 50 <= code <= 86)))
    is_rain = not is_snow and (((code is not None and ((51 <= code <= 67) or (80 <= code <= 82)))) or precip >= 1.5 or pop >= 60)
    is_high_wind = wind is not None and wind >= 38.0
    is_poor_air = aqi_val is not None and aqi_val > 120.0
    is_extreme_heat = (temp_c is not None and temp_c >= 38.0) or (feels_c is not None and feels_c >= 41.0)
    is_severe_cold = temp_c is not None and temp_c <= -10.0
    is_hot = (temp_c is not None and temp_c >= 33.0) and not is_extreme_heat

    # 3. EXTREME HEAT (e.g. Ahmedabad summer >= 38°C)
    if is_extreme_heat:
        temp_val_str = f"{temp_c:.1f}°C" if temp_c is not None else "over 38°C"
        return {
            "environment_type": "extreme_heat",
            "overall_badge": "Extreme Heat — Indoor Priority",
            "overall_state": "unsafe",
            "recommendations": [
                {
                    "id": "heat_indoor_venues",
                    "title": "Air-Conditioned Spaces & Cultural Venues",
                    "icon": "🏛️",
                    "badge": "Highly Recommended",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"At {temp_val_str}, high thermal stress poses severe heatstroke risk. "
                        "Climate-controlled indoor spaces, galleries, or libraries keep you completely protected."
                    ),
                },
                {
                    "id": "heat_early_stroll",
                    "title": "Early Dawn or Late Evening Stroll",
                    "icon": "🌅",
                    "badge": "Cooler Hours Only",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Midday sun is hazardous. Limit outdoor walking strictly to dawn (before 7:00 AM) or after sunset "
                        "when solar radiation dissipates; carry water."
                    ),
                },
                {
                    "id": "heat_indoor_fitness",
                    "title": "Indoor Gym Fitness & Pool Swimming",
                    "icon": "🏊",
                    "badge": "Safe Active Choice",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Indoor gym training, yoga, or indoor swimming allows full physical exertion "
                        "without triggering heat exhaustion or dangerous dehydration."
                    ),
                },
                {
                    "id": "heat_running_cycling",
                    "title": "Outdoor Running & Midday Cycling",
                    "icon": "🏃",
                    "badge": "Avoid Outdoors",
                    "badge_class": "badge-unsafe",
                    "status": "avoid",
                    "description": (
                        f"Vigorous aerobic exercise under {temp_val_str} ambient heat can quickly overwhelm body thermal regulation. "
                        "Choose indoor treadmill or stationary cycling instead."
                    ),
                },
            ],
        }

    # 4. THUNDERSTORM / SEVERE WEATHER (Lightning, high winds)
    if is_storm or (is_high_wind and (is_rain or is_snow)):
        hazard = "Thunderstorm with lightning" if is_storm else "High wind gale with precipitation"
        return {
            "environment_type": "storm",
            "overall_badge": "Severe Weather Alert — Stay Indoors",
            "overall_state": "unsafe",
            "recommendations": [
                {
                    "id": "storm_indoor_home",
                    "title": "Indoor Home Fitness & Yoga",
                    "icon": "🏠",
                    "badge": "Safe Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"{hazard} present outside. Indoor yoga, pilates, or bodyweight exercises keep you active "
                        "safely away from electrical and falling-debris hazards."
                    ),
                },
                {
                    "id": "storm_indoor_leisure",
                    "title": "Indoor Reading & Cultural Leisure",
                    "icon": "📚",
                    "badge": "Recommended",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Remain sheltered indoors away from large glass panes, trees, and metallic infrastructure."
                    ),
                },
                {
                    "id": "storm_cycling",
                    "title": "Cycling & Road Commuting",
                    "icon": "🚴",
                    "badge": "Strictly Avoid",
                    "badge_class": "badge-unsafe",
                    "status": "avoid",
                    "description": (
                        "Wet tarmac, gusting crosswinds, and lightning make road bicycling extremely hazardous."
                    ),
                },
                {
                    "id": "storm_running_walking",
                    "title": "Outdoor Running & Park Walking",
                    "icon": "🏃",
                    "badge": "Postpone Outdoors",
                    "badge_class": "badge-unsafe",
                    "status": "avoid",
                    "description": (
                        "Open parks and athletic tracks expose individuals to lightning strikes and falling tree limbs. "
                        "Delay until the storm clears."
                    ),
                },
            ],
        }

    # 5. POOR AIR QUALITY (High AQI)
    if is_poor_air:
        return {
            "environment_type": "poor_air",
            "overall_badge": f"Elevated AQI ({int(aqi_val)}) — Indoor Priority",
            "overall_state": "unsafe",
            "recommendations": [
                {
                    "id": "air_indoor_gym",
                    "title": "Air-Filtered Indoor Training",
                    "icon": "🏋️",
                    "badge": "Filtered Air Only",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"At AQI {int(aqi_val)}, fine particulate pollution (PM2.5) is elevated. "
                        "Indoor facilities with air purifiers safeguard your respiratory tract."
                    ),
                },
                {
                    "id": "air_indoor_yoga",
                    "title": "Restorative Indoor Yoga & Meditation",
                    "icon": "🧘",
                    "badge": "Safe Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Low-ventilation mindfulness and gentle stretching minimize deep inhalation of ambient pollutants."
                    ),
                },
                {
                    "id": "air_essential_walking",
                    "title": "Essential Walking with N95 Mask",
                    "icon": "🚶",
                    "badge": "N95 Mask Advised",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Keep outdoor exposure brief and use a well-fitted respirator mask; avoid high-traffic corridors."
                    ),
                },
                {
                    "id": "air_aerobic",
                    "title": "Vigorous Outdoor Running & Cycling",
                    "icon": "🏃",
                    "badge": "Avoid Outdoors",
                    "badge_class": "badge-unsafe",
                    "status": "avoid",
                    "description": (
                        "Strenuous outdoor cardio forces unfiltered particulates deep into lung alveoli. "
                        "Use indoor stationary equipment."
                    ),
                },
            ],
        }

    # 6. RAIN / WET WEATHER
    if is_rain:
        precip_str = f"{precip:.1f} mm rain" if precip > 0 else f"{int(pop)}% rain chance"
        return {
            "environment_type": "rain",
            "overall_badge": "Rainy Weather — Covered & Indoor Options",
            "overall_state": "caution",
            "recommendations": [
                {
                    "id": "rain_museums",
                    "title": "Indoor Museums, Galleries & Sightseeing",
                    "icon": "🏛️",
                    "badge": "Recommended Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"Wet weather ({precip_str}) makes covered cultural exploration, art exhibits, and cafes ideal."
                    ),
                },
                {
                    "id": "rain_indoor_workout",
                    "title": "Indoor Studio Yoga & Gym Fitness",
                    "icon": "🧘",
                    "badge": "Safe Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Stay active without wet footwear or slip dangers on slick pavement."
                    ),
                },
                {
                    "id": "rain_covered_walk",
                    "title": "Covered Walk with Rain Gear",
                    "icon": "🚶",
                    "badge": "Rain Gear Advised",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "A casual walk is pleasant with a solid umbrella and waterproof shoes; avoid muddy unpaved trails."
                    ),
                },
                {
                    "id": "rain_road_cycling",
                    "title": "Road Cycling & Commuting",
                    "icon": "🚴",
                    "badge": "Caution / Slick Roads",
                    "badge_class": "badge-caution" if pop < 70 else "badge-unsafe",
                    "status": "caution" if pop < 70 else "avoid",
                    "description": (
                        "Wet tarmac reduces braking distance and tire grip. If cycling is necessary, use mudguards and reduced speed."
                    ),
                },
            ],
        }

    # 7. SNOW / FREEZING WINTER CONDITIONS
    if is_snow or is_severe_cold:
        temp_disp = f"{temp_c:.1f}°C" if temp_c is not None else "sub-zero"
        return {
            "environment_type": "snow",
            "overall_badge": f"Cold / Snow Conditions ({temp_disp})",
            "overall_state": "caution",
            "recommendations": [
                {
                    "id": "snow_indoor_wellness",
                    "title": "Warm Indoor Yoga & Strength Training",
                    "icon": "🏠",
                    "badge": "Comfortable Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"At {temp_disp}, indoor stretching stimulates circulation without exposing airways to freezing air."
                    ),
                },
                {
                    "id": "snow_supervised_sports",
                    "title": "Supervised Winter Sports / Snowshoeing",
                    "icon": "🎿",
                    "badge": "Equipped & Supervised",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Feasible in designated winter areas with thermal layering, goggles, and winter safety equipment."
                    ),
                },
                {
                    "id": "snow_cleared_walk",
                    "title": "Cleared Path Winter Walking",
                    "icon": "🚶",
                    "badge": "Traction Footwear",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Stick strictly to gritted, cleared footpaths wearing insulated boots with rubber lugs to prevent black-ice slips."
                    ),
                },
                {
                    "id": "snow_standard_cycling",
                    "title": "Standard Road Cycling",
                    "icon": "🚴",
                    "badge": "Not Advised",
                    "badge_class": "badge-unsafe",
                    "status": "avoid",
                    "description": (
                        "Freezing moisture and ice patches make standard road and city bikes unstable and prone to skidding."
                    ),
                },
            ],
        }

    # 8. HIGH WIND (Dry, but gusts >= 38 km/h)
    if is_high_wind:
        wind_str = f"{wind:.0f} km/h" if wind is not None else "strong"
        return {
            "environment_type": "high_wind",
            "overall_badge": f"Brisk Winds ({wind_str}) — Sheltered Recommended",
            "overall_state": "caution",
            "recommendations": [
                {
                    "id": "wind_sheltered_walk",
                    "title": "Sheltered Urban or Wooded Walk",
                    "icon": "🚶",
                    "badge": "Sheltered Routes",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"Winds at {wind_str}. Walk along tree-lined streets or buildings that buffer gusts; wear wind-resistant clothing."
                    ),
                },
                {
                    "id": "wind_indoor_fitness",
                    "title": "Indoor Fitness, Gym & Yoga",
                    "icon": "🏋️",
                    "badge": "Comfortable Indoors",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Indoor facilities eliminate gust resistance and dust exposure."
                    ),
                },
                {
                    "id": "wind_running",
                    "title": "Outdoor Jogging",
                    "icon": "🏃",
                    "badge": "Moderate Resistance",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Expect elevated cardiovascular exertion when running into headwinds; keep eyes protected against airborne dust."
                    ),
                },
                {
                    "id": "wind_cycling",
                    "title": "Open Road Cycling",
                    "icon": "🚴",
                    "badge": "Use Caution",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Sudden crosswinds can push bicycles sideways on open roads or bridges. Maintain firm handlebar grip."
                    ),
                },
            ],
        }

    # 9. HOT WEATHER (33°C to 37°C)
    if is_hot:
        temp_str = f"{temp_c:.1f}°C"
        return {
            "environment_type": "hot",
            "overall_badge": f"Warm / Hot ({temp_str}) — Hydrate & Choose Shade",
            "overall_state": "caution",
            "recommendations": [
                {
                    "id": "hot_morning_walk",
                    "title": "Morning or Evening Park Walk",
                    "icon": "🚶",
                    "badge": "Optimal in Shade",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        f"At {temp_str}, prioritize shaded park trails during earlier or later hours; wear a sunhat and hydrate."
                    ),
                },
                {
                    "id": "hot_indoor_gym",
                    "title": "Indoor Gym Fitness & Yoga",
                    "icon": "🏋️",
                    "badge": "Climate-Controlled",
                    "badge_class": "badge-safe",
                    "status": "recommended",
                    "description": (
                        "Air-conditioned gym or studio environments prevent heat fatigue during intense workouts."
                    ),
                },
                {
                    "id": "hot_cycling",
                    "title": "Early Morning Cycling",
                    "icon": "🚴",
                    "badge": "Early Hours",
                    "badge_class": "badge-caution",
                    "status": "caution",
                    "description": (
                        "Cycle during cooler hours before midday sun heats the asphalt; carry extra electrolytes."
                    ),
                },
                {
                    "id": "hot_afternoon_run",
                    "title": "Midday Outdoor Running",
                    "icon": "🏃",
                    "badge": "Reschedule",
                    "badge_class": "badge-unsafe",
                    "status": "avoid",
                    "description": (
                        "Direct solar exposure and heat load elevate core body temperature. Reschedule for dusk or train indoors."
                    ),
                },
            ],
        }

    # 10. PLEASANT / FAVOURABLE / MILD WEATHER (Default optimal conditions)
    temp_disp = f"{temp_c:.1f}°C" if temp_c is not None else "pleasant"
    return {
        "environment_type": "pleasant",
        "overall_badge": f"Favourable Weather ({temp_disp}) — Great for Outdoors",
        "overall_state": "safe",
        "recommendations": [
            {
                "id": "pleasant_walking",
                "title": "Park Walking & Sightseeing",
                "icon": "🚶",
                "badge": "Optimal Conditions",
                "badge_class": "badge-safe",
                "status": "recommended",
                "description": (
                    f"Mild temperature ({temp_disp}), clear air, and calm conditions make park walks, "
                    "historic strolls, and outdoor outings exceptionally comfortable."
                ),
            },
            {
                "id": "pleasant_cycling",
                "title": "Cycling & City Commuting",
                "icon": "🚴",
                "badge": "Highly Suitable",
                "badge_class": "badge-safe",
                "status": "recommended",
                "description": (
                    "Dry roadways, excellent visibility, and gentle breezes ensure smooth, safe, and pleasant bicycling."
                ),
            },
            {
                "id": "pleasant_running",
                "title": "Outdoor Running & Cardio Fitness",
                "icon": "🏃",
                "badge": "Favourable",
                "badge_class": "badge-safe",
                "status": "recommended",
                "description": (
                    "Minimal thermal strain allows optimal aerobic endurance and comfortable breathing during tempo or distance runs."
                ),
            },
            {
                "id": "pleasant_yoga",
                "title": "Open-Air Yoga & Park Meditation",
                "icon": "🧘",
                "badge": "Fresh & Calming",
                "badge_class": "badge-safe",
                "status": "recommended",
                "description": (
                    "Gentle ambient air and tranquil conditions provide a serene setting for outdoor mindfulness and breathwork."
                ),
            },
        ],
    }
