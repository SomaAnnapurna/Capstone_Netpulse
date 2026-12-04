from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.sqlalchemy_analytics_repository import SQLAlchemyAnalyticsRepository

router = APIRouter()


@router.get("/analytics/devices", response_model=DeviceAnalyticsResponse, tags=["analytics"])
def get_device_analytics(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceAnalyticsResponse:
    return SQLAlchemyAnalyticsRepository(session).get_device_analytics()
