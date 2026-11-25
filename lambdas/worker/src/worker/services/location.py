from common.db.db import Database

from common.models.location.schemas import SCHEMA_LOCATION
from worker.schemas.location import LocationCreateRequestModel
from worker.transforms.locations import location_create_transform


def create_location(
        location_info: LocationCreateRequestModel,
        db: Database,
        
):
    commit_id = db.insert(
        table_name="location",
        records=[location_info.model_dump()],
        schema=SCHEMA_LOCATION,
        transform=location_create_transform
    )

    # TODO 추가로 태그 생성도 고려해야 한다

    db.commit([
        ("location", commit_id)
    ])
