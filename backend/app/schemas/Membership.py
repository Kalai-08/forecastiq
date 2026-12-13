from pydantic import ConfigDict, BaseModel

from app.schemas.shop import ShopOut 
from app.models.membership import Role 

class MembershipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shop : ShopOut
    role : Role