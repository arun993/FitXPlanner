"""Aggregates every v1 feature router. New feature routers are registered here."""

from fastapi import APIRouter

from app.api.v1 import (
    assistant,
    auth,
    calculator,
    diary,
    diet,
    foods,
    grocery,
    health,
    internal,
    prices,
    profile,
    progress,
    workouts,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(calculator.router)
api_router.include_router(foods.router)
api_router.include_router(diet.router)
api_router.include_router(prices.router)
api_router.include_router(diary.router)
api_router.include_router(progress.router)
api_router.include_router(workouts.router)
api_router.include_router(grocery.router)
api_router.include_router(assistant.router)
api_router.include_router(internal.router)
