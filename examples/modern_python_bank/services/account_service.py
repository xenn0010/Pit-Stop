"""
Modern Account Service - Microservice Architecture
FastAPI-based REST API with async operations
Replaces ACCOUNT.CBL legacy COBOL module
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator
from decimal import Decimal
from datetime import datetime
from enum import Enum
from typing import Optional
import asyncio

app = FastAPI(title="Account Service", version="2.0")


class AccountType(str, Enum):
    CHECKING = "checking"
    SAVINGS = "savings"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    FROZEN = "frozen"


class Account(BaseModel):
    account_number: str = Field(..., regex=r"^\d{10}$")
    account_name: str = Field(..., max_length=30)
    account_type: AccountType
    balance: Decimal = Field(..., decimal_places=2)
    interest_rate: Decimal = Field(..., ge=0, le=1, decimal_places=4)
    open_date: datetime
    status: AccountStatus
    last_transaction: Optional[datetime] = None


class Transaction(BaseModel):
    account_number: str
    amount: Decimal
    description: str = ""


class AccountDatabase:
    """In-memory account database for testing"""

    def __init__(self):
        self.accounts: dict[str, Account] = {}

    async def get_account(self, account_number: str) -> Optional[Account]:
        """Retrieve account by number"""
        await asyncio.sleep(0)  # Simulate DB latency
        return self.accounts.get(account_number)

    async def update_account(self, account: Account) -> bool:
        """Update account in database"""
        await asyncio.sleep(0)
        self.accounts[account.account_number] = account
        return True


db = AccountDatabase()


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "account-service"}


@app.post("/accounts", response_model=Account)
async def create_account(account: Account):
    """Create new account"""
    if await db.get_account(account.account_number):
        raise HTTPException(status_code=400, detail="Account already exists")

    await db.update_account(account)
    return account


@app.get("/accounts/{account_number}", response_model=Account)
async def get_account(account_number: str):
    """Retrieve account details"""
    account = await db.get_account(account_number)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@app.post("/accounts/{account_number}/deposit")
async def deposit(account_number: str, transaction: Transaction):
    """Deposit funds to account"""
    account = await db.get_account(account_number)

    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if account.status == AccountStatus.FROZEN:
        raise HTTPException(status_code=403, detail="Account is frozen")

    if account.status == AccountStatus.CLOSED:
        raise HTTPException(status_code=403, detail="Account is closed")

    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid amount")

    # Update balance
    account.balance += transaction.amount
    account.last_transaction = datetime.now()

    await db.update_account(account)

    return {
        "success": True,
        "account_number": account_number,
        "new_balance": account.balance,
        "transaction_amount": transaction.amount,
    }


@app.post("/accounts/{account_number}/withdraw")
async def withdraw(account_number: str, transaction: Transaction):
    """Withdraw funds from account"""
    account = await db.get_account(account_number)

    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if account.status == AccountStatus.FROZEN:
        raise HTTPException(status_code=403, detail="Account is frozen")

    if account.status == AccountStatus.CLOSED:
        raise HTTPException(status_code=403, detail="Account is closed")

    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid amount")

    # Check sufficient funds
    if account.balance < transaction.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    # Update balance
    account.balance -= transaction.amount
    account.last_transaction = datetime.now()

    await db.update_account(account)

    return {
        "success": True,
        "account_number": account_number,
        "new_balance": account.balance,
        "transaction_amount": transaction.amount,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
