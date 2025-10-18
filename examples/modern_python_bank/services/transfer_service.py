"""
Modern Transfer Service - Microservice Architecture
Handles inter-account transfers with saga pattern
Replaces TRANSFER.CBL legacy COBOL module
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from decimal import Decimal
from datetime import datetime
from typing import Optional
import httpx
import asyncio

app = FastAPI(title="Transfer Service", version="2.0")


class TransferRequest(BaseModel):
    from_account: str
    to_account: str
    amount: Decimal
    description: Optional[str] = ""


class TransferResponse(BaseModel):
    transfer_id: str
    status: str
    from_account: str
    to_account: str
    amount: Decimal
    timestamp: datetime


class TransferService:
    """Business logic for fund transfers"""

    def __init__(self, account_service_url: str = "http://localhost:8001"):
        self.account_service_url = account_service_url
        self.transfer_log: list[TransferResponse] = []

    async def validate_transfer(self, request: TransferRequest) -> None:
        """Validate transfer request"""
        if request.from_account == request.to_account:
            raise HTTPException(
                status_code=400,
                detail="Cannot transfer to same account"
            )

        if request.amount <= 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid transfer amount"
            )

    async def execute_transfer(self, request: TransferRequest) -> TransferResponse:
        """
        Execute transfer using compensating transaction pattern
        If withdrawal succeeds but deposit fails, rollback withdrawal
        """
        transfer_id = f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # Validate request
        await self.validate_transfer(request)

        async with httpx.AsyncClient() as client:
            # Step 1: Withdraw from source account
            try:
                withdraw_response = await client.post(
                    f"{self.account_service_url}/accounts/{request.from_account}/withdraw",
                    json={
                        "account_number": request.from_account,
                        "amount": float(request.amount),
                        "description": f"Transfer to {request.to_account}",
                    },
                    timeout=10.0
                )
                withdraw_response.raise_for_status()
            except httpx.HTTPStatusError as e:
                raise HTTPException(
                    status_code=e.response.status_code,
                    detail=f"Withdrawal failed: {e.response.text}"
                )
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Withdrawal error: {str(e)}"
                )

            # Step 2: Deposit to destination account
            try:
                deposit_response = await client.post(
                    f"{self.account_service_url}/accounts/{request.to_account}/deposit",
                    json={
                        "account_number": request.to_account,
                        "amount": float(request.amount),
                        "description": f"Transfer from {request.from_account}",
                    },
                    timeout=10.0
                )
                deposit_response.raise_for_status()
            except Exception as e:
                # Compensating transaction: Deposit back to source
                await client.post(
                    f"{self.account_service_url}/accounts/{request.from_account}/deposit",
                    json={
                        "account_number": request.from_account,
                        "amount": float(request.amount),
                        "description": "Transfer rollback",
                    }
                )
                raise HTTPException(
                    status_code=500,
                    detail=f"Deposit failed, transfer rolled back: {str(e)}"
                )

        # Create transfer record
        transfer = TransferResponse(
            transfer_id=transfer_id,
            status="completed",
            from_account=request.from_account,
            to_account=request.to_account,
            amount=request.amount,
            timestamp=datetime.now(),
        )

        self.transfer_log.append(transfer)
        return transfer


transfer_service = TransferService()


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "transfer-service"}


@app.post("/transfers", response_model=TransferResponse)
async def create_transfer(request: TransferRequest):
    """Execute fund transfer between accounts"""
    return await transfer_service.execute_transfer(request)


@app.get("/transfers")
async def get_transfers():
    """Get transfer history"""
    return {"transfers": transfer_service.transfer_log}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
