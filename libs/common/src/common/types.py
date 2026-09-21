from pydantic import BaseModel, ConfigDict


class DefaultPydanticModel(BaseModel):
    model_config = ConfigDict(validate_by_name=True)
