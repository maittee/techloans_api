from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Loan
from schemas import LoanCreate, LoanResponse

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TechLoans API con SQLite")

# Rutas de colección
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

@app.get("/loans", response_model=list[LoanResponse])
def list_loans(
    loan_status: str | None = Query(default=None, alias="status", pattern="^(active|returned)$"),
    borrower_email: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    result = select(Loan)
    if loan_status is not None:
        result = result.where(Loan.status == loan_status)
    if borrower_email is not None:
        result = result.where(Loan.borrower_email == borrower_email)

    result = result.offset(skip).limit(limit)
    return list(db.scalars(result).all())

# Rutas estaticas
#Colocar rutas especiales como por ejemplo /loans/stats
@app.get("/loans/summary")
def get_summary(db: Session = Depends(get_db)):

    active_loans = db.scalar(
            select(func.count(Loan.id)).where(
                Loan.status == "active",
            )
        ) or 0

    returned_loans = db.scalar(
            select(func.count(Loan.id)).where(
                Loan.status == "returned",
            )
        ) or 0

    return {
        "active_loans": active_loans,
        "returned_loans": returned_loans
    }

# Rutas recurso individual 
@app.get("/loans/{loan_id}", response_model=LoanResponse)
def get_loan(loan_id: int, db: Session = Depends(get_db)):
    loan = db.get(Loan, loan_id)

    if loan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ningun registro asociado al id='{loan_id}'",
            )
    return loan

@app.put("/loans/{loan_id}")
def return_loan(loan_id: int, db: Session = Depends(get_db)):
    loan = db.get(Loan, loan_id)

    if loan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"No existe ningun registro asociado al id='{loan_id}'")

    if loan.status == "returned":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El item ya fue devuelto",
        )

    loan.status = "returned"
    db.commit()
    db.refresh(loan)

    return loan

@app.delete("/loans/{loan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_loan(loan_id: int, db: Session = Depends(get_db)):
    loan = db.get(Loan, loan_id)
    if loan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ningun registro asociado al id='{loan_id}'")

    if loan.status == "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede borrar mientras esté el item prestado.",
        )

    db.delete(loan)
    db.commit()
    return None