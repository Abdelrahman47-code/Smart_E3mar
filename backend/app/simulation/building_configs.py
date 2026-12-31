"""Configurable 3D building layouts and RC thermal parameters.

Keeping geometry and thermal metadata declarative makes the 3D digital twin
and simulation engine reusable across multiple commercial buildings
(including unseen test buildings for generalization experiments).
"""

from typing import Any, Dict, List


def _make_zone(
    code: str,
    name: str,
    floor: int,
    zone_type: str,
    x: float,
    z: float,
    width: float,
    depth: float,
    max_occupancy: int,
    c_kj_k: float,
    r_k_kw: float,
    windows: List[Dict[str, Any]],
    doors: List[Dict[str, Any]],
    adjacent: List[str],
    floor_height: float = 3.6,
) -> Dict[str, Any]:
    y = (floor - 1) * floor_height
    sensors = [
        {
            "id": f"{code}_temp_hum",
            "kind": "temp_humidity",
            "position": [round(x, 2), round(y + 2.4, 2), round(z, 2)],
        },
        {
            "id": f"{code}_occ",
            "kind": "occupancy",
            "position": [round(x + width * 0.15, 2), round(y + floor_height - 0.15, 2), round(z, 2)],
        },
        {
            "id": f"{code}_pwr",
            "kind": "power_meter",
            "position": [round(x - width * 0.25, 2), round(y + 1.5, 2), round(z + depth * 0.25, 2)],
        },
    ]
    return {
        "code": code,
        "name": name,
        "floor": floor,
        "zone_type": zone_type,
        "area_m2": round(width * depth, 1),
        "max_occupancy": max_occupancy,
        "thermal_capacitance_kj_k": c_kj_k,
        "thermal_resistance_k_kw": r_k_kw,
        "geometry_json": {
            "x": x,
            "y": y,
            "z": z,
            "width": width,
            "height": floor_height,
            "depth": depth,
            "windows": windows,
            "doors": doors,
            "sensors": sensors,
            "adjacent_zones": adjacent,
        },
    }


def build_nexus_hq_config() -> Dict[str, Any]:
    """Primary 3-floor commercial office building (24 configurable zones)."""
    zones: List[Dict[str, Any]] = []

    floor_templates = {
        1: [
            ("F1_RECEPT", "Main Reception & Lobby", "reception", -8.5, 5.5, 11.0, 7.0, 24, 2400.0, 5.0,
             [{"wall": "south", "offset": 0.0, "width": 7.0}, {"wall": "west", "offset": 0.0, "width": 4.0}],
             [{"wall": "north", "offset": 0.0, "width": 1.8}], ["F1_HALL", "F1_OFF_S"]),
            ("F1_OFF_S", "South Client Office", "office", 1.5, 5.5, 9.0, 7.0, 16, 1950.0, 6.2,
             [{"wall": "south", "offset": 0.0, "width": 5.5}],
             [{"wall": "north", "offset": 0.0, "width": 1.1}], ["F1_HALL", "F1_RECEPT", "F1_CONF_1B"]),
            ("F1_CONF_1B", "Conference Room 1B", "conference", 10.0, 5.5, 8.0, 7.0, 20, 1850.0, 6.4,
             [{"wall": "south", "offset": 0.0, "width": 4.5}, {"wall": "east", "offset": 0.0, "width": 4.0}],
             [{"wall": "north", "offset": -1.0, "width": 1.2}], ["F1_HALL", "F1_OFF_S"]),
            ("F1_HALL", "Floor 1 Central Hallway", "hallway", -2.0, 0.0, 24.0, 4.0, 12, 2200.0, 9.5,
             [{"wall": "west", "offset": 0.0, "width": 2.4}],
             [], ["F1_RECEPT", "F1_OFF_S", "F1_CONF_1B", "F1_OFF_N", "F1_MEET_1A", "F1_OFF_NE", "F1_HVAC"]),
            ("F1_HVAC", "F1 Mechanical & AHU Plant", "hvac_plant", 12.0, 0.0, 4.0, 4.0, 2, 1600.0, 7.0,
             [], [{"wall": "west", "offset": 0.0, "width": 1.1}], ["F1_HALL"]),
            ("F1_OFF_N", "North Operations Office", "office", -9.0, -5.5, 10.0, 7.0, 18, 2100.0, 6.0,
             [{"wall": "north", "offset": 0.0, "width": 6.0}, {"wall": "west", "offset": 0.0, "width": 3.5}],
             [{"wall": "south", "offset": 0.0, "width": 1.1}], ["F1_HALL", "F1_MEET_1A"]),
            ("F1_MEET_1A", "Meeting Room 1A", "meeting", 0.5, -5.5, 9.0, 7.0, 12, 1750.0, 6.8,
             [{"wall": "north", "offset": 0.0, "width": 5.0}],
             [{"wall": "south", "offset": 0.0, "width": 1.1}], ["F1_HALL", "F1_OFF_N", "F1_OFF_NE"]),
            ("F1_OFF_NE", "Support & Operations Suite", "office", 9.5, -5.5, 9.0, 7.0, 14, 1900.0, 6.1,
             [{"wall": "north", "offset": 0.0, "width": 5.0}, {"wall": "east", "offset": 0.0, "width": 3.5}],
             [{"wall": "south", "offset": -1.0, "width": 1.1}], ["F1_HALL", "F1_MEET_1A"]),
        ],
        2: [
            ("F2_ENG_W", "Engineering Open Office", "office", -8.5, 5.5, 11.0, 7.0, 22, 2250.0, 5.8,
             [{"wall": "south", "offset": 0.0, "width": 6.5}, {"wall": "west", "offset": 0.0, "width": 3.8}],
             [{"wall": "north", "offset": 0.0, "width": 1.2}], ["F2_HALL", "F2_MEET_2A"]),
            ("F2_MEET_2A", "Meeting Room 2A", "meeting", 1.5, 5.5, 9.0, 7.0, 12, 1750.0, 6.9,
             [{"wall": "south", "offset": 0.0, "width": 4.8}],
             [{"wall": "north", "offset": 0.0, "width": 1.1}], ["F2_HALL", "F2_ENG_W", "F2_CONF_2B"]),
            ("F2_CONF_2B", "Conference Room 2B", "conference", 10.0, 5.5, 8.0, 7.0, 18, 1850.0, 6.3,
             [{"wall": "south", "offset": 0.0, "width": 4.5}, {"wall": "east", "offset": 0.0, "width": 3.8}],
             [{"wall": "north", "offset": -1.0, "width": 1.2}], ["F2_HALL", "F2_MEET_2A"]),
            ("F2_HALL", "Floor 2 Central Hallway", "hallway", -2.0, 0.0, 24.0, 4.0, 10, 2200.0, 9.5,
             [{"wall": "west", "offset": 0.0, "width": 2.4}],
             [], ["F2_ENG_W", "F2_MEET_2A", "F2_CONF_2B", "F2_EXEC_N", "F2_COLLAB", "F2_OFF_NE", "F2_HVAC"]),
            ("F2_HVAC", "F2 VAV & Chiller Sub-Plant", "hvac_plant", 12.0, 0.0, 4.0, 4.0, 2, 1550.0, 7.2,
             [], [{"wall": "west", "offset": 0.0, "width": 1.1}], ["F2_HALL"]),
            ("F2_EXEC_N", "Executive Offices", "office", -9.0, -5.5, 10.0, 7.0, 10, 2050.0, 6.4,
             [{"wall": "north", "offset": 0.0, "width": 5.5}, {"wall": "west", "offset": 0.0, "width": 3.5}],
             [{"wall": "south", "offset": 0.0, "width": 1.1}], ["F2_HALL", "F2_COLLAB"]),
            ("F2_COLLAB", "Design & Collaboration Studio", "office", 0.5, -5.5, 9.0, 7.0, 16, 1950.0, 6.2,
             [{"wall": "north", "offset": 0.0, "width": 5.2}],
             [{"wall": "south", "offset": 0.0, "width": 1.1}], ["F2_HALL", "F2_EXEC_N", "F2_OFF_NE"]),
            ("F2_OFF_NE", "Product Strategy Office", "office", 9.5, -5.5, 9.0, 7.0, 14, 1900.0, 6.1,
             [{"wall": "north", "offset": 0.0, "width": 5.0}, {"wall": "east", "offset": 0.0, "width": 3.5}],
             [{"wall": "south", "offset": -1.0, "width": 1.1}], ["F2_HALL", "F2_COLLAB"]),
        ],
        3: [
            ("F3_AI_LAB", "AI & Simulation Research Office", "office", -8.5, 5.5, 11.0, 7.0, 20, 2150.0, 5.4,
             [{"wall": "south", "offset": 0.0, "width": 6.5}, {"wall": "west", "offset": 0.0, "width": 3.8}],
             [{"wall": "north", "offset": 0.0, "width": 1.2}], ["F3_HALL", "F3_ANALYTICS"]),
            ("F3_ANALYTICS", "Data Analytics Office", "office", 1.5, 5.5, 9.0, 7.0, 16, 1950.0, 5.7,
             [{"wall": "south", "offset": 0.0, "width": 5.0}],
             [{"wall": "north", "offset": 0.0, "width": 1.1}], ["F3_HALL", "F3_AI_LAB", "F3_BOARD"]),
            ("F3_BOARD", "Executive Board Conference", "conference", 10.0, 5.5, 8.0, 7.0, 22, 1900.0, 5.6,
             [{"wall": "south", "offset": 0.0, "width": 4.8}, {"wall": "east", "offset": 0.0, "width": 4.0}],
             [{"wall": "north", "offset": -1.0, "width": 1.2}], ["F3_HALL", "F3_ANALYTICS"]),
            ("F3_HALL", "Floor 3 Central Hallway", "hallway", -2.0, 0.0, 24.0, 4.0, 8, 2150.0, 8.8,
             [{"wall": "west", "offset": 0.0, "width": 2.4}],
             [], ["F3_AI_LAB", "F3_ANALYTICS", "F3_BOARD", "F3_QUIET", "F3_MEET_3A", "F3_SYS_OFF", "F3_HVAC"]),
            ("F3_HVAC", "Penthouse HVAC & Heat Recovery", "hvac_plant", 12.0, 0.0, 4.0, 4.0, 2, 1500.0, 6.8,
             [], [{"wall": "west", "offset": 0.0, "width": 1.1}], ["F3_HALL"]),
            ("F3_QUIET", "Quiet Focus Office Suite", "office", -9.0, -5.5, 10.0, 7.0, 12, 2000.0, 5.8,
             [{"wall": "north", "offset": 0.0, "width": 5.5}, {"wall": "west", "offset": 0.0, "width": 3.5}],
             [{"wall": "south", "offset": 0.0, "width": 1.1}], ["F3_HALL", "F3_MEET_3A"]),
            ("F3_MEET_3A", "Meeting Room 3A", "meeting", 0.5, -5.5, 9.0, 7.0, 10, 1700.0, 6.2,
             [{"wall": "north", "offset": 0.0, "width": 4.5}],
             [{"wall": "south", "offset": 0.0, "width": 1.1}], ["F3_HALL", "F3_QUIET", "F3_SYS_OFF"]),
            ("F3_SYS_OFF", "Building Controls Office", "office", 9.5, -5.5, 9.0, 7.0, 12, 1850.0, 5.7,
             [{"wall": "north", "offset": 0.0, "width": 5.0}, {"wall": "east", "offset": 0.0, "width": 3.5}],
             [{"wall": "south", "offset": -1.0, "width": 1.1}], ["F3_HALL", "F3_MEET_3A"]),
        ],
    }

    for floor_num, defs in floor_templates.items():
        for item in defs:
            zones.append(_make_zone(
                code=item[0], name=item[1], floor=floor_num, zone_type=item[2],
                x=item[3], z=item[4], width=item[5], depth=item[6],
                max_occupancy=item[7], c_kj_k=item[8], r_k_kw=item[9],
                windows=item[10], doors=item[11], adjacent=item[12],
            ))

    return {
        "code": "nexus_hq",
        "name": "Nexus Commercial Tower",
        "description": "Primary 3-floor commercial research & office building (24 configurable thermal zones).",
        "floors": 3,
        "total_area_m2": round(sum(z["area_m2"] for z in zones), 1),
        "climate_zone": "4A Mixed-Humid",
        "is_unseen_test": False,
        "config_json": {
            "footprint": {"width": 28.0, "depth": 18.0, "floor_height": 3.6},
            "rooftop_hvac": {"x": 8.0, "y": 10.8, "z": 0.0, "width": 6.0, "height": 1.8, "depth": 4.0},
            "glazing_u_value": 1.8,
            "infiltration_ach": 0.35,
        },
        "zones": zones,
    }


def build_meridian_annex_config() -> Dict[str, Any]:
    """Unseen 3-floor commercial annex with lighter thermal mass and higher solar gain."""
    zones: List[Dict[str, Any]] = []
    floor_templates = {
        1: [
            ("M1_RECEPT", "Annex Reception Atrium", "reception", -6.0, 4.5, 12.0, 6.0, 20, 1700.0, 4.4,
             [{"wall": "south", "offset": 0.0, "width": 8.0}], [{"wall": "north", "offset": 0.0, "width": 1.6}], ["M1_HALL"]),
            ("M1_CONF", "Annex Seminar Conference", "conference", 6.0, 4.5, 12.0, 6.0, 24, 1650.0, 4.6,
             [{"wall": "south", "offset": 0.0, "width": 7.0}, {"wall": "east", "offset": 0.0, "width": 3.5}],
             [{"wall": "north", "offset": 0.0, "width": 1.2}], ["M1_HALL"]),
            ("M1_HALL", "Annex F1 Corridor", "hallway", -1.5, 0.0, 21.0, 3.0, 8, 1750.0, 7.8,
             [], [], ["M1_RECEPT", "M1_CONF", "M1_OFF_A", "M1_MEET", "M1_HVAC"]),
            ("M1_HVAC", "Annex F1 Mechanical", "hvac_plant", 10.5, 0.0, 3.0, 3.0, 2, 1300.0, 6.2,
             [], [{"wall": "west", "offset": 0.0, "width": 1.0}], ["M1_HALL"]),
            ("M1_OFF_A", "North Flex Workspace", "office", -5.0, -4.5, 14.0, 6.0, 20, 1750.0, 4.8,
             [{"wall": "north", "offset": 0.0, "width": 8.0}], [{"wall": "south", "offset": 0.0, "width": 1.2}], ["M1_HALL", "M1_MEET"]),
            ("M1_MEET", "Meeting Pod 1", "meeting", 7.0, -4.5, 10.0, 6.0, 10, 1500.0, 5.1,
             [{"wall": "north", "offset": 0.0, "width": 5.0}], [{"wall": "south", "offset": 0.0, "width": 1.1}], ["M1_HALL", "M1_OFF_A"]),
        ],
        2: [
            ("M2_OFF_S", "South Innovation Office", "office", -6.0, 4.5, 12.0, 6.0, 18, 1650.0, 4.5,
             [{"wall": "south", "offset": 0.0, "width": 7.5}], [{"wall": "north", "offset": 0.0, "width": 1.2}], ["M2_HALL"]),
            ("M2_MEET", "Meeting Pod 2", "meeting", 6.0, 4.5, 12.0, 6.0, 14, 1550.0, 4.9,
             [{"wall": "south", "offset": 0.0, "width": 6.0}], [{"wall": "north", "offset": 0.0, "width": 1.1}], ["M2_HALL"]),
            ("M2_HALL", "Annex F2 Corridor", "hallway", -1.5, 0.0, 21.0, 3.0, 8, 1750.0, 7.8,
             [], [], ["M2_OFF_S", "M2_MEET", "M2_OFF_N", "M2_CONF", "M2_HVAC"]),
            ("M2_HVAC", "Annex F2 Mechanical", "hvac_plant", 10.5, 0.0, 3.0, 3.0, 2, 1300.0, 6.2,
             [], [{"wall": "west", "offset": 0.0, "width": 1.0}], ["M2_HALL"]),
            ("M2_OFF_N", "North Systems Office", "office", -5.0, -4.5, 14.0, 6.0, 18, 1700.0, 4.7,
             [{"wall": "north", "offset": 0.0, "width": 7.5}], [{"wall": "south", "offset": 0.0, "width": 1.2}], ["M2_HALL", "M2_CONF"]),
            ("M2_CONF", "Annex Team Conference", "conference", 7.0, -4.5, 10.0, 6.0, 16, 1600.0, 5.0,
             [{"wall": "north", "offset": 0.0, "width": 5.5}], [{"wall": "south", "offset": 0.0, "width": 1.1}], ["M2_HALL", "M2_OFF_N"]),
        ],
        3: [
            ("M3_OFF_S", "Top Floor Studio", "office", -6.0, 4.5, 12.0, 6.0, 16, 1550.0, 4.1,
             [{"wall": "south", "offset": 0.0, "width": 7.5}], [{"wall": "north", "offset": 0.0, "width": 1.2}], ["M3_HALL"]),
            ("M3_CONF", "Skyline Conference", "conference", 6.0, 4.5, 12.0, 6.0, 20, 1550.0, 4.2,
             [{"wall": "south", "offset": 0.0, "width": 6.5}], [{"wall": "north", "offset": 0.0, "width": 1.2}], ["M3_HALL"]),
            ("M3_HALL", "Annex F3 Corridor", "hallway", -1.5, 0.0, 21.0, 3.0, 6, 1700.0, 7.2,
             [], [], ["M3_OFF_S", "M3_CONF", "M3_OFF_N", "M3_MEET", "M3_HVAC"]),
            ("M3_HVAC", "Annex Rooftop Sub-Plant", "hvac_plant", 10.5, 0.0, 3.0, 3.0, 2, 1250.0, 6.0,
             [], [{"wall": "west", "offset": 0.0, "width": 1.0}], ["M3_HALL"]),
            ("M3_OFF_N", "North Research Wing", "office", -5.0, -4.5, 14.0, 6.0, 16, 1600.0, 4.3,
             [{"wall": "north", "offset": 0.0, "width": 7.5}], [{"wall": "south", "offset": 0.0, "width": 1.2}], ["M3_HALL", "M3_MEET"]),
            ("M3_MEET", "Meeting Pod 3", "meeting", 7.0, -4.5, 10.0, 6.0, 10, 1450.0, 4.6,
             [{"wall": "north", "offset": 0.0, "width": 5.0}], [{"wall": "south", "offset": 0.0, "width": 1.1}], ["M3_HALL", "M3_OFF_N"]),
        ],
    }

    for floor_num, defs in floor_templates.items():
        for item in defs:
            zones.append(_make_zone(
                code=item[0], name=item[1], floor=floor_num, zone_type=item[2],
                x=item[3], z=item[4], width=item[5], depth=item[6],
                max_occupancy=item[7], c_kj_k=item[8], r_k_kw=item[9],
                windows=item[10], doors=item[11], adjacent=item[12], floor_height=3.4,
            ))

    return {
        "code": "meridian_annex",
        "name": "Meridian Research Annex (Unseen Test Building)",
        "description": "Unseen 3-floor test building with lighter thermal mass and higher solar sensitivity for generalization experiments.",
        "floors": 3,
        "total_area_m2": round(sum(z["area_m2"] for z in zones), 1),
        "climate_zone": "4A Mixed-Humid",
        "is_unseen_test": True,
        "config_json": {
            "footprint": {"width": 24.0, "depth": 15.0, "floor_height": 3.4},
            "rooftop_hvac": {"x": 6.0, "y": 10.2, "z": 0.0, "width": 5.0, "height": 1.6, "depth": 3.5},
            "glazing_u_value": 2.4,
            "infiltration_ach": 0.45,
        },
        "zones": zones,
    }


DEFAULT_BUILDINGS = [build_nexus_hq_config(), build_meridian_annex_config()]


def generate_parametric_building(
    name: str,
    floors: int = 3,
    rooms_per_floor: int = 6,
    total_area_m2: float = 900.0,
    floor_height: float = 3.5,
    climate_zone: str = "4A Mixed-Humid",
    glazing_u_value: float = 1.8,
    occupancy_density_m2_per_person: float = 12.0,
    is_unseen_test: bool = False,
    code: str = "",
) -> Dict[str, Any]:
    """Generate a complete declarative building layout + RC thermal specs for 1-10 floors and 2-12 rooms/floor."""
    import re
    import math

    floors = max(1, min(10, int(floors)))
    rooms_per_floor = max(2, min(12, int(rooms_per_floor)))
    floor_height = max(2.8, min(6.0, float(floor_height)))
    total_area_m2 = max(80.0, min(50000.0, float(total_area_m2)))
    glazing_u_value = max(0.8, min(4.5, float(glazing_u_value)))
    occupancy_density_m2_per_person = max(4.0, min(50.0, float(occupancy_density_m2_per_person)))

    if not code:
        slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
        code = slug[:32] or "custom_building"
    prefix = re.sub(r"[^A-Z0-9]", "", code.upper())[:4] or "CUST"

    # Compute footprint dimensions with ~1.6:1 width:depth aspect ratio
    floor_area = total_area_m2 / floors
    corridor_depth = 3.2 if rooms_per_floor >= 4 else 0.0
    net_room_area = floor_area * (0.86 if corridor_depth > 0 else 1.0)
    wing_depth = max(4.5, math.sqrt(net_room_area / 3.2))
    total_depth = wing_depth * 2.0 + corridor_depth if rooms_per_floor >= 3 else wing_depth
    total_width = max(10.0, round(floor_area / total_depth, 1))
    total_depth = round(total_depth, 1)
    wing_depth = round(wing_depth, 2)

    room_type_cycle = ["office", "office", "meeting", "conference", "reception", "office"]
    type_names = {
        "office": "Workspace Office",
        "meeting": "Meeting Room",
        "conference": "Conference Suite",
        "reception": "Reception & Lobby",
        "hvac_plant": "Mechanical / AHU Plant",
        "hallway": "Central Corridor",
    }

    # Thermal scaling: higher U-value => lower R (more heat loss)
    u_factor = 1.8 / glazing_u_value
    zones: List[Dict[str, Any]] = []

    for f in range(1, floors + 1):
        floor_codes: List[str] = []
        hall_code = f"{prefix}{f}_HALL" if corridor_depth > 0 else None

        if rooms_per_floor >= 3:
            south_count = math.ceil(rooms_per_floor / 2)
            north_count = rooms_per_floor - south_count
        else:
            south_count = rooms_per_floor
            north_count = 0

        south_codes: List[str] = []
        north_codes: List[str] = []

        # South wing (+Z)
        sw = total_width / south_count
        sz = (corridor_depth / 2.0 + wing_depth / 2.0) if corridor_depth > 0 else 0.0
        for i in range(south_count):
            sx = -total_width / 2.0 + sw * (i + 0.5)
            ztype = "reception" if (f == 1 and i == 0) else room_type_cycle[(i + f) % len(room_type_cycle)]
            zcode = f"{prefix}{f}_S{i + 1}"
            area = sw * wing_depth
            max_occ = max(2, int(round(area / occupancy_density_m2_per_person)))
            c_kj_k = round(max(900.0, area * 28.0 * (0.95 + 0.05 * (floors - f))), 1)
            r_k_kw = round(max(2.5, (5.8 * u_factor) * (60.0 / max(25.0, area)) ** 0.35), 2)
            windows = [{"wall": "south", "offset": 0.0, "width": round(min(sw * 0.65, 6.5), 2), "height": 1.6}]
            if i == 0:
                windows.append({"wall": "west", "offset": 0.0, "width": round(min(wing_depth * 0.55, 4.0), 2), "height": 1.6})
            if i == south_count - 1:
                windows.append({"wall": "east", "offset": 0.0, "width": round(min(wing_depth * 0.55, 4.0), 2), "height": 1.6})
            doors = [{"wall": "north", "offset": 0.0, "width": 1.2}] if hall_code else []
            adj = ([hall_code] if hall_code else []) + ([south_codes[-1]] if south_codes else [])
            zones.append(_make_zone(
                code=zcode, name=f"F{f} {type_names[ztype]} S{i + 1}", floor=f, zone_type=ztype,
                x=round(sx, 2), z=round(sz, 2), width=round(sw, 2), depth=wing_depth,
                max_occupancy=max_occ, c_kj_k=c_kj_k, r_k_kw=r_k_kw,
                windows=windows, doors=doors, adjacent=adj, floor_height=floor_height,
            ))
            south_codes.append(zcode)
            floor_codes.append(zcode)

        # North wing (-Z)
        if north_count > 0:
            nw = total_width / north_count
            nz = -(corridor_depth / 2.0 + wing_depth / 2.0)
            for i in range(north_count):
                nx = -total_width / 2.0 + nw * (i + 0.5)
                ztype = "hvac_plant" if (i == north_count - 1 and north_count >= 2 and f == 1) else room_type_cycle[(i + f + 2) % len(room_type_cycle)]
                zcode = f"{prefix}{f}_N{i + 1}"
                area = nw * wing_depth
                max_occ = 2 if ztype == "hvac_plant" else max(2, int(round(area / occupancy_density_m2_per_person)))
                c_kj_k = round(max(900.0, area * (22.0 if ztype == "hvac_plant" else 28.0)), 1)
                r_k_kw = round(max(2.5, (6.0 * u_factor) * (60.0 / max(25.0, area)) ** 0.35), 2)
                windows = [] if ztype == "hvac_plant" else [
                    {"wall": "north", "offset": 0.0, "width": round(min(nw * 0.65, 6.5), 2), "height": 1.6}
                ]
                if i == 0 and ztype != "hvac_plant":
                    windows.append({"wall": "west", "offset": 0.0, "width": round(min(wing_depth * 0.5, 3.8), 2), "height": 1.6})
                if i == north_count - 1 and ztype != "hvac_plant":
                    windows.append({"wall": "east", "offset": 0.0, "width": round(min(wing_depth * 0.5, 3.8), 2), "height": 1.6})
                doors = [{"wall": "south", "offset": 0.0, "width": 1.2}] if hall_code else []
                adj = ([hall_code] if hall_code else []) + ([north_codes[-1]] if north_codes else [])
                zones.append(_make_zone(
                    code=zcode, name=f"F{f} {type_names[ztype]} N{i + 1}", floor=f, zone_type=ztype,
                    x=round(nx, 2), z=round(nz, 2), width=round(nw, 2), depth=wing_depth,
                    max_occupancy=max_occ, c_kj_k=c_kj_k, r_k_kw=r_k_kw,
                    windows=windows, doors=doors, adjacent=adj, floor_height=floor_height,
                ))
                north_codes.append(zcode)
                floor_codes.append(zcode)

        # Link opposite horizontal neighbors in adjacency lists
        for wing in (south_codes, north_codes):
            for idx in range(len(wing) - 1):
                a_code, b_code = wing[idx], wing[idx + 1]
                for z in zones:
                    if z["code"] == a_code and b_code not in z["geometry_json"]["adjacent_zones"]:
                        z["geometry_json"]["adjacent_zones"].append(b_code)

        # Central corridor
        if hall_code:
            h_area = total_width * corridor_depth
            zones.append(_make_zone(
                code=hall_code, name=f"F{f} {type_names['hallway']}", floor=f, zone_type="hallway",
                x=0.0, z=0.0, width=round(total_width, 2), depth=corridor_depth,
                max_occupancy=max(4, int(round(h_area / 18.0))),
                c_kj_k=round(max(1200.0, h_area * 22.0), 1),
                r_k_kw=round(max(5.0, 8.5 * u_factor), 2),
                windows=[{"wall": "west", "offset": 0.0, "width": 2.0, "height": 1.6}],
                doors=[],
                adjacent=floor_codes,
                floor_height=floor_height,
            ))

    return {
        "code": code,
        "name": name.strip(),
        "description": (
            f"Custom parametric building: {floors} floor(s), {rooms_per_floor} rooms/floor "
            f"(+{1 if corridor_depth > 0 else 0} corridor/floor), U={glazing_u_value} W/m²K."
        ),
        "floors": floors,
        "total_area_m2": round(sum(z["area_m2"] for z in zones), 1),
        "climate_zone": climate_zone,
        "is_unseen_test": is_unseen_test,
        "config_json": {
            "footprint": {"width": total_width, "depth": total_depth, "floor_height": floor_height},
            "rooftop_hvac": {
                "x": round(total_width * 0.2, 2),
                "y": round(floors * floor_height, 2),
                "z": 0.0,
                "width": round(min(6.0, max(3.5, total_width * 0.22)), 2),
                "height": 1.6,
                "depth": round(min(4.0, max(2.6, total_depth * 0.22)), 2),
            },
            "glazing_u_value": glazing_u_value,
            "infiltration_ach": round(0.28 + 0.08 * glazing_u_value, 2),
            "is_custom": True,
            "rooms_per_floor": rooms_per_floor,
        },
        "zones": zones,
    }
