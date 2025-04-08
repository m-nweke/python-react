from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from schemas.transaction import TransactionCreate, TransactionUpdate, TransactionOut
from services.transaction_service import *
from models.base import SessionLocal

router = APIRouter(prefix="/transactions", tags=["transactions"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/", response_model=TransactionOut)
def create(data: TransactionCreate, db: Session = Depends(get_db)):
    return create_transaction(db, data)

@router.get("/user/{user_id}", response_model=list[TransactionOut])
def get_by_user(user_id: int, db: Session = Depends(get_db)):
    return get_transactions_by_user(db, user_id)

@router.put("/{transaction_id}", response_model=TransactionOut)
def update(transaction_id: int, updates: TransactionUpdate, db: Session = Depends(get_db)):
    updated = update_transaction(db, transaction_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return updated

@router.delete("/{transaction_id}", status_code=204)
def delete(transaction_id: int, db: Session = Depends(get_db)):
    deleted = delete_transaction(db, transaction_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
