from fastapi import APIRouter

from app.api.v1 import auth, customers, users, vehicles

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(customers.router)
api_router.include_router(vehicles.router)
api_router.include_router(users.router)
