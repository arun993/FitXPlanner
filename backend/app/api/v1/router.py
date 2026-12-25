"""Aggregates every v1 feature router. New feature routers are registered here."""

from fastapi import APIRouter

from app.api.v1 import auth, calculator, diary, diet, foods, health, prices, profile, progress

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
