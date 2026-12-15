from fastapi import APIRouter, Depends, status, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.schemas.shop import ShopOut, ShopCreate
from app.core.deps import get_current_user
from app.models import User, Shop, Membership, Role
from app.schemas.Membership import MembershipOut
from app.core.audit_log import log_event
from app.models.audit_log import AuditEvent

router = APIRouter(prefix="/shops", tags=["shops"])

@router.post("", status_code=status.HTTP_201_CREATED, response_model=ShopOut)
def create_shop(payload : ShopCreate, request : Request, db : Session = Depends(get_db), current_user : User = Depends(get_current_user)):
    duplicate = HTTPException(
        status.HTTP_409_CONFLICT, 
        detail="You already have a shop"
    )

    if db.scalar(select(Membership.id).where(Membership.user_id == current_user.id)):
        log_event(
            db=db,
            event=AuditEvent.shop_created,
            request=request,
            user_id = current_user.id,
            email=current_user.email,
            success=False,
            detail="User already had a shop"
        )
        raise duplicate

    shop = Shop(name = payload.name)
    db.add(shop)

    try:
        db.flush() # to get shop id
        membership = Membership(
            user_id = current_user.id,
            shop_id = shop.id,
            role=Role.owner
        )
        db.add(membership)
        db.commit()
    except(IntegrityError):
        db.rollback()
        log_event(
            db=db,
            event=AuditEvent.shop_created,
            request=request,
            user_id = current_user.id,
            shop_id = shop.id,
            email=current_user.email,
            success=False,
            detail="User already had a shop (race)"
        )
        raise duplicate

    log_event(
        db=db,
        event=AuditEvent.shop_created,
        request=request,
        user_id = current_user.id,
        shop_id = shop.id,
        email=current_user.email,
        detail="Shop created successfully"
    )
    
    db.refresh(shop)
    return shop

@router.get("/me", response_model=MembershipOut)
def get_my_shop(db : Session = Depends(get_db), current_user : User = Depends(get_current_user)):
    membership = db.scalar(select(Membership).where(Membership.user_id == current_user.id))

    if membership:
        return membership
    else:
        raise HTTPException(
            404,
            detail="No shop yet"
        )