from pydantic import BaseModel, ConfigDict

class UploadResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rows: int
    inserted: int
    updated: int 
    producted: list[str]