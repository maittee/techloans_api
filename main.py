from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Loan
from schemas import LoanCreate, LoanResponse

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TechLoans API con SQLite")

@app.post("/loans", response_model=LoanResponse, status_code=status.HTTP_201_CREATED)
def create_loan(payload: LoanCreate, db: Session = Depends(get_db)):
    clean_name = payload.item_name.strip()
    if len(clean_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="item_name no puede quedar vacío tras quitar espacios",
        )

    active_count = db.scalar(
        select(func.count(Loan.id)).where(
            Loan.borrower_email == payload.borrower_email,
            Loan.status == "active",
        )
    ) or 0

    if active_count >= 3:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El usuario ya tiene el máximo de 3 préstamos activos",
        )

    loan = Loan(
        item_name=clean_name,
        borrower_email=payload.borrower_email,
        days=payload.days,
        notes=payload.notes,
        status="active",
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan