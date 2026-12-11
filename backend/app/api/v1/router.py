from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    appointments,
    auth,
    billing,
    customers,
    inventory,
    portal,
    public_booking,
    push,
    quotations,
    roles,
    site,
    users,
    vehicles,
    work_orders,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(public_booking.router)
api_router.include_router(customers.router)
api_router.include_router(vehicles.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(site.router)
api_router.include_router(work_orders.router)
api_router.include_router(quotations.router)
api_router.include_router(appointments.router)
api_router.include_router(inventory.router)
api_router.include_router(billing.router)
api_router.include_router(analytics.router)
api_router.include_router(portal.router)
api_router.include_router(push.router)
