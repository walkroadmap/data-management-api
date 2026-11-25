import json

import pyarrow as pa


SCHEMA_LOCATION = pa.schema([
    pa.field("id", pa.string(), nullable=False),    # UUID
    pa.field("geometry", pa.binary(), nullable=False),
    pa.field("elevation_m", pa.float64(), nullable=True),
    pa.field("name", pa.string(), nullable=False),
    pa.field("land_address", pa.string(), nullable=True),
    pa.field("road_address", pa.string(), nullable=True),
    pa.field("memo", pa.string(), nullable=True),
    pa.field("images", pa.list_(pa.struct([
        ("id", pa.string()),        # UUID
        ("key", pa.string()),
        ("memo", pa.string()),
    ]))),
    
    pa.field("location_type", pa.string(), nullable=False),
    pa.field("collected_at", pa.timestamp("ms", tz="Asia/Seoul"), nullable=True),
    pa.field("created_at", pa.timestamp("ms", tz="Asia/Seoul"), nullable=False),
]).with_metadata({
    "geo": json.dumps({
        "version": "1.1.0",
        "primary_column": "geometry",
        "columns": {
            "geometry": {"encoding": "WKB", "geometry_types": ["Point"]},
        },
    })
})
