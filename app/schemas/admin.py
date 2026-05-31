"""Pydantic models for admin API schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AdminLoginReq(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)


class AdminTokenResp(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin_id: int
    username: str
    role: str


class BannerReq(BaseModel):
    title: str = Field(..., max_length=200)
    image: str = Field(..., max_length=500)
    link: Optional[str] = Field(default=None, max_length=500)
    sort_order: int = Field(default=0, ge=0)
    status: str = Field(default="active", pattern=r"^(active|inactive)$")


class AnnouncementReq(BaseModel):
    title: str = Field(..., max_length=200)
    content: str = Field(..., min_length=1)
    announcement_type: str = Field(default="system", pattern=r"^(system|activity|notice)$")
    status: str = Field(default="active", pattern=r"^(active|inactive)$")


class AdminCreateUserReq(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    role: str = Field(default="admin", pattern=r"^(super_admin|admin|operator)$")


class ProductCreateReq(BaseModel):
    category_id: int = Field(..., gt=0)
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    image: Optional[str] = None
    images: Optional[str] = None
    status: str = Field(default="active", pattern=r"^(active|inactive|deleted)$")


class CategoryReq(BaseModel):
    name: str = Field(..., max_length=50)
    icon: Optional[str] = None
    sort_order: int = Field(default=0, ge=0)
