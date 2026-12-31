"""Database seeding for default configurable buildings and initial historical baseline."""

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.entities import Building, Zone
from app.simulation.building_configs import DEFAULT_BUILDINGS


def seed_buildings(db: Session) -> None:
    """Ensure Nexus Commercial Tower and Meridian Annex exist in the database."""
    for b_cfg in DEFAULT_BUILDINGS:
        existing = db.query(Building).filter(Building.code == b_cfg["code"]).first()
        if existing:
            continue
        building = Building(
            code=b_cfg["code"],
            name=b_cfg["name"],
            description=b_cfg["description"],
            floors=b_cfg["floors"],
            total_area_m2=b_cfg["total_area_m2"],
            climate_zone=b_cfg["climate_zone"],
            is_unseen_test=b_cfg["is_unseen_test"],
            config_json=b_cfg["config_json"],
        )
        db.add(building)
        db.flush()

        for z_cfg in b_cfg["zones"]:
            zone = Zone(
                building_id=building.id,
                code=z_cfg["code"],
                name=z_cfg["name"],
                floor=z_cfg["floor"],
                zone_type=z_cfg["zone_type"],
                area_m2=z_cfg["area_m2"],
                max_occupancy=z_cfg["max_occupancy"],
                thermal_capacitance_kj_k=z_cfg["thermal_capacitance_kj_k"],
                thermal_resistance_k_kw=z_cfg["thermal_resistance_k_kw"],
                geometry_json=z_cfg["geometry_json"],
            )
            db.add(zone)

        logger.info("Seeded building %s with %d zones", b_cfg["code"], len(b_cfg["zones"]))
    db.commit()


def building_to_sim_config(building: Building) -> dict:
    """Convert ORM Building + Zones back into simulator configuration dictionary."""
    return {
        "code": building.code,
        "name": building.name,
        "floors": building.floors,
        "total_area_m2": building.total_area_m2,
        "climate_zone": building.climate_zone,
        "is_unseen_test": building.is_unseen_test,
        "config_json": building.config_json,
        "zones": [
            {
                "code": z.code,
                "name": z.name,
                "floor": z.floor,
                "zone_type": z.zone_type,
                "area_m2": z.area_m2,
                "max_occupancy": z.max_occupancy,
                "thermal_capacitance_kj_k": z.thermal_capacitance_kj_k,
                "thermal_resistance_k_kw": z.thermal_resistance_k_kw,
                "geometry_json": z.geometry_json,
            }
            for z in building.zones
        ],
    }
