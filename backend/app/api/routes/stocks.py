"""Historical stock-data routes."""

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.stock import HistoricalStockResponse
from app.services.stock_service import StockServiceError, get_stock_history

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/history", response_model=HistoricalStockResponse)
def history(
    ticker: str = Query(min_length=1, max_length=15),
    market: str = Query(pattern="^(INDIA|US)$"),
    period: str = Query(default="1y", pattern="^(1mo|3mo|6mo|1y)$"),
) -> HistoricalStockResponse:
    try:
        return HistoricalStockResponse(**get_stock_history(ticker, market, period))
    except StockServiceError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error
