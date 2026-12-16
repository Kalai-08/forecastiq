import io
import pandas as pd

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pandas.errors import EmptyDataError, ParserError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_shop_roles
from app.models import Membership, Role
from app.schemas.upload import UploadResult
from app.services.csv_validation import clean_sales, validate_sales
from app.services.sales_import import import_sales

router = APIRouter(prefix="/uploads", tags=["uploads"])

MAX_BYTES = 5 * 1024 * 1024  # max CSV file size
MAX_ERRORS_SHOWN = 50

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=UploadResult
)
def upload_sales(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_shop_roles(Role.owner, Role.analyst)),
):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(400, detail="Only .csv files are accepted")

    raw = file.file.read(MAX_BYTES + 1)  # if file is 6MB then 5MB + 1 byte only read 
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, detail="File is too large")

    # read csv
    try:
        df = pd.read_csv(
            io.StringIO(raw.decode("utf-8-sig")),  # raw is in byte format so change that to readable text and then make it to behave like file 
            dtype=str,
            keep_default_na=False
        )
    except (UnicodeDecodeError, EmptyDataError, ParserError):
        raise HTTPException(400, detail="File is not a readable UTF-8 CSV")

    # check empty dataframe 
    if df.empty:
        raise HTTPException(400, detail="File has no data rows")

    # data validation 
    errors = validate_sales(df)
    if errors:
        raise HTTPException(422, detail={
            "message": "Validation failed",
            "total_errors": len(errors),
            "errors": [
                {"row": e.row, "message": e.message}
                for e in errors[:MAX_ERRORS_SHOWN]
            ],
        })

    return import_sales(
        db,
        membership.shop_id,
        clean_sales(df)
    )
