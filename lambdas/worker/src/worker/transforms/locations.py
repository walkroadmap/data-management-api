from datetime import datetime
import struct

from uuid import uuid4
from typing import Dict

from common.time_utils import KST, to_kst


def to_wkb_point(latitude: float, longitude: float) -> bytes:
    """(경도, 위도)를 WKB Point 바이트로 변환. 좌표계는 EPSG:4326 기준

    Args:
        latitude (float): _description_
        longitude (float): _description_

    Returns:
        bytes: _description_
    """
    # <: little-endian / B: 바이트 순서 표시(1=little) / I: 도형 종류(1=Point) / dd: x(경도), y(위도)
    return struct.pack("<BIdd", 1, 1, longitude, latitude)


def location_create_transform(location: Dict) -> Dict:
    return {
        "id": str(uuid4()).replace("-", ""),
        "geometry": to_wkb_point(location["latitude"], location["longitude"]),
        "elevation_m": location.get("elevation_m"),
        "name": location["name"],
        "land_address": None, # TODO 네이버 Maps API를 사용해서 가져올 것
        "road_address": None, # TODO land_address와 동일,
        "memo": location.get("memo"),
        "images": [{
            "id": str(uuid4()).replace("-", ""),
            "key": image["key"],
            "memo": image["memo"],
        } for image in location["images"]],
        "location_type": location["location_type"],
        "collected_at": to_kst(location.get("collected_at")),
        "created_at": datetime.now(KST),
    }
