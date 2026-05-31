"""Admin service — separate JWT auth, CRUD, operation audit."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

import jwt
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.security import hash_password, verify_password
from app.models.admin import AdminOperationLog, AdminUser, Announcement, Banner
from app.models.asset import AssetLog, UserAssets
from app.models.dividend import DividendSnapshot
from app.models.game import GameBet, GameIssue
from app.models.mall import Category, MallOrder, Product
from app.models.member import UserExp
from app.models.payment import PaymentOrder
from app.models.user import User


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AdminService:
    """Admin backend service with independent JWT auth."""

    JWT_SECRET = settings.SECRET_KEY + "_admin"
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRE_HOURS = 12

    # ── Auth ────────────────────────────────────────────────────────

    @staticmethod
    def create_token(admin: AdminUser) -> str:
        payload = {
            "admin_id": admin.id,
            "username": admin.username,
            "role": admin.role,
            "exp": _utcnow() + timedelta(hours=AdminService.JWT_EXPIRE_HOURS),
            "iat": _utcnow(),
            "type": "admin",
        }
        return jwt.encode(payload, AdminService.JWT_SECRET, algorithm=AdminService.JWT_ALGORITHM)

    @staticmethod
    async def verify_token(token: str) -> Dict[str, Any]:
        try:
            payload = jwt.decode(
                token, AdminService.JWT_SECRET,
                algorithms=[AdminService.JWT_ALGORITHM],
            )
            if payload.get("type") != "admin":
                raise ValueError("Invalid token type")
            return payload
        except jwt.ExpiredSignatureError:
            raise BadRequestException(message="Token已过期")
        except jwt.InvalidTokenError:
            raise BadRequestException(message="无效的Token")

    @staticmethod
    async def login(
        db: AsyncSession, username: str, password: str
    ) -> Dict[str, Any]:
        result = await db.execute(
            select(AdminUser).where(
                AdminUser.username == username,
                AdminUser.status == "active",
            )
        )
        admin = result.scalar_one_or_none()
        if not admin or not verify_password(password, admin.password_hash):
            raise BadRequestException(message="用户名或密码错误")

        admin.last_login = _utcnow()
        await db.flush()

        token = AdminService.create_token(admin)
        return {
            "access_token": token,
            "token_type": "bearer",
            "admin_id": admin.id,
            "username": admin.username,
            "role": admin.role,
        }

    # ── Audit ───────────────────────────────────────────────────────

    @staticmethod
    async def log_operation(
        db: AsyncSession,
        admin_id: int,
        action: str,
        target_type: str,
        target_id: Optional[str] = None,
        detail: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        log = AdminOperationLog(
            admin_id=admin_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=json.dumps(detail, ensure_ascii=False) if detail else None,
            ip_address=ip_address,
        )
        db.add(log)

    # ── Dashboard ───────────────────────────────────────────────────

    @staticmethod
    async def get_dashboard(db: AsyncSession) -> Dict[str, Any]:
        total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
        total_quan = (await db.execute(
            select(func.coalesce(func.sum(UserAssets.quan_balance), 0))
        )).scalar() or 0
        total_balance = (await db.execute(
            select(func.coalesce(func.sum(UserAssets.balance), 0))
        )).scalar() or 0
        total_orders = (await db.execute(
            select(func.count(MallOrder.id))
        )).scalar() or 0
        pending_orders = (await db.execute(
            select(func.count(MallOrder.id)).where(MallOrder.status == "pending")
        )).scalar() or 0
        total_games = (await db.execute(
            select(func.count(GameIssue.id))
        )).scalar() or 0
        return {
            "total_users": total_users,
            "total_quan": float(total_quan),
            "total_balance": float(total_balance),
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "total_games": total_games,
        }

    # ── User Management ─────────────────────────────────────────────

    @staticmethod
    async def list_users(db: AsyncSession, page: int, size: int) -> Dict[str, Any]:
        query = select(User).order_by(desc(User.create_time)).offset((page-1)*size).limit(size)
        count_q = select(func.count(User.id))
        total = (await db.execute(count_q)).scalar() or 0
        result = await db.execute(query)
        users = result.scalars().all()
        return {
            "items": [{"id": u.id, "username": u.username, "mobile": u.mobile, "email": u.email, "avatar": u.avatar, "status": u.status, "create_time": u.create_time.isoformat() if u.create_time else None} for u in users],
            "total": total, "page": page, "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    @staticmethod
    async def get_user_detail(db: AsyncSession, user_id: int) -> Dict[str, Any]:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundException(message="用户不存在")
        assets = await db.execute(select(UserAssets).where(UserAssets.user_id == user_id))
        asset = assets.scalar_one_or_none()
        exp = await db.execute(select(UserExp).where(UserExp.user_id == user_id))
        exp_data = exp.scalar_one_or_none()
        return {
            "user": {"id": user.id, "username": user.username, "mobile": user.mobile, "email": user.email, "avatar": user.avatar, "status": user.status, "create_time": user.create_time.isoformat() if user.create_time else None},
            "assets": asset.to_dict() if asset else {},
            "level": {"level": exp_data.level if exp_data else 1, "total_exp": exp_data.total_exp if exp_data else 0} if exp_data else {"level": 1, "total_exp": 0},
        }

    # ── Game Management ─────────────────────────────────────────────

    @staticmethod
    async def settle_game(
        db: AsyncSession, admin_id: int, issue_id: int, result: str, game_type: str
    ) -> Dict[str, Any]:
        from app.services.game_service import GameService
        res = await GameService.settle_issue(db, game_type, issue_id, result)
        await AdminService.log_operation(db, admin_id, "settle", "game", str(issue_id), {"result": result, "game_type": game_type})
        return res

    # ── Product & Category ──────────────────────────────────────────

    @staticmethod
    async def create_category(db: AsyncSession, admin_id: int, name: str, icon: Optional[str], sort_order: int) -> Dict[str, Any]:
        cat = Category(name=name, icon=icon, sort_order=sort_order)
        db.add(cat)
        await db.flush()
        await db.refresh(cat)
        await AdminService.log_operation(db, admin_id, "create", "category", str(cat.id), {"name": name})
        return {"id": cat.id, "name": cat.name, "icon": cat.icon, "sort_order": cat.sort_order}

    @staticmethod
    async def update_category(db: AsyncSession, admin_id: int, cat_id: int, name: str, icon: Optional[str], sort_order: int) -> Dict[str, Any]:
        result = await db.execute(select(Category).where(Category.id == cat_id))
        cat = result.scalar_one_or_none()
        if not cat:
            raise NotFoundException(message="分类不存在")
        cat.name = name
        cat.icon = icon
        cat.sort_order = sort_order
        await db.flush()
        await AdminService.log_operation(db, admin_id, "update", "category", str(cat_id))
        return {"id": cat.id, "name": cat.name, "icon": cat.icon, "sort_order": cat.sort_order}

    @staticmethod
    async def delete_category(db: AsyncSession, admin_id: int, cat_id: int) -> None:
        result = await db.execute(select(Category).where(Category.id == cat_id))
        cat = result.scalar_one_or_none()
        if not cat:
            raise NotFoundException(message="分类不存在")
        await db.delete(cat)
        await AdminService.log_operation(db, admin_id, "delete", "category", str(cat_id))

    @staticmethod
    async def create_product(db: AsyncSession, admin_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.mall_service import MallService
        prod = Product(category_id=data["category_id"], name=data["name"], description=data.get("description"),
                       price=Decimal(str(data["price"])), stock=data["stock"], image=data.get("image"),
                       images=data.get("images"), status=data.get("status", "active"))
        db.add(prod)
        await db.flush()
        await db.refresh(prod)
        await AdminService.log_operation(db, admin_id, "create", "product", str(prod.id), {"name": data["name"]})
        return MallService._product_to_dict(prod)

    @staticmethod
    async def update_product(db: AsyncSession, admin_id: int, prod_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.mall_service import MallService
        result = await db.execute(select(Product).where(Product.id == prod_id))
        prod = result.scalar_one_or_none()
        if not prod:
            raise NotFoundException(message="商品不存在")
        for key in ("category_id", "name", "description", "stock", "image", "images", "status"):
            if key in data:
                setattr(prod, key, data[key])
        if "price" in data:
            prod.price = Decimal(str(data["price"]))
        await db.flush()
        await AdminService.log_operation(db, admin_id, "update", "product", str(prod_id))
        return MallService._product_to_dict(prod)

    @staticmethod
    async def delete_product(db: AsyncSession, admin_id: int, prod_id: int) -> None:
        result = await db.execute(select(Product).where(Product.id == prod_id))
        prod = result.scalar_one_or_none()
        if not prod:
            raise NotFoundException(message="商品不存在")
        prod.status = "deleted"
        await AdminService.log_operation(db, admin_id, "delete", "product", str(prod_id))

    # ── Banners ─────────────────────────────────────────────────────

    @staticmethod
    async def list_banners(db: AsyncSession) -> list:
        result = await db.execute(select(Banner).order_by(Banner.sort_order, Banner.id))
        return [{"id": b.id, "title": b.title, "image": b.image, "link": b.link, "sort_order": b.sort_order, "status": b.status, "create_time": b.create_time.isoformat() if b.create_time else None} for b in result.scalars().all()]

    @staticmethod
    async def create_banner(db: AsyncSession, admin_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        b = Banner(**{k: data[k] for k in ("title", "image", "link", "sort_order", "status") if k in data})
        db.add(b)
        await db.flush()
        await db.refresh(b)
        await AdminService.log_operation(db, admin_id, "create", "banner", str(b.id))
        return {"id": b.id, "title": b.title, "image": b.image, "link": b.link, "sort_order": b.sort_order, "status": b.status}

    @staticmethod
    async def update_banner(db: AsyncSession, admin_id: int, banner_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        result = await db.execute(select(Banner).where(Banner.id == banner_id))
        b = result.scalar_one_or_none()
        if not b:
            raise NotFoundException(message="Banner不存在")
        for k in ("title", "image", "link", "sort_order", "status"):
            if k in data:
                setattr(b, k, data[k])
        await db.flush()
        await AdminService.log_operation(db, admin_id, "update", "banner", str(banner_id))
        return {"id": b.id, "title": b.title, "image": b.image, "link": b.link, "sort_order": b.sort_order, "status": b.status}

    @staticmethod
    async def delete_banner(db: AsyncSession, admin_id: int, banner_id: int) -> None:
        result = await db.execute(select(Banner).where(Banner.id == banner_id))
        b = result.scalar_one_or_none()
        if not b:
            raise NotFoundException(message="Banner不存在")
        await db.delete(b)
        await AdminService.log_operation(db, admin_id, "delete", "banner", str(banner_id))

    # ── Announcements ───────────────────────────────────────────────

    @staticmethod
    async def list_announcements(db: AsyncSession, page: int, size: int) -> Dict[str, Any]:
        query = select(Announcement).order_by(desc(Announcement.create_time)).offset((page-1)*size).limit(size)
        count_q = select(func.count(Announcement.id))
        total = (await db.execute(count_q)).scalar() or 0
        result = await db.execute(query)
        items = result.scalars().all()
        return {
            "items": [{"id": a.id, "title": a.title, "content": a.content, "type": a.announcement_type, "status": a.status, "create_time": a.create_time.isoformat() if a.create_time else None} for a in items],
            "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size),
        }

    @staticmethod
    async def create_announcement(db: AsyncSession, admin_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        a = Announcement(title=data["title"], content=data["content"], announcement_type=data.get("announcement_type", "system"), status=data.get("status", "active"))
        db.add(a)
        await db.flush()
        await db.refresh(a)
        await AdminService.log_operation(db, admin_id, "create", "announcement", str(a.id))
        return {"id": a.id, "title": a.title, "content": a.content, "type": a.announcement_type, "status": a.status}

    @staticmethod
    async def update_announcement(db: AsyncSession, admin_id: int, ann_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        result = await db.execute(select(Announcement).where(Announcement.id == ann_id))
        a = result.scalar_one_or_none()
        if not a:
            raise NotFoundException(message="公告不存在")
        for k in ("title", "content", "announcement_type", "status"):
            if k in data:
                setattr(a, k, data[k])
        await db.flush()
        await AdminService.log_operation(db, admin_id, "update", "announcement", str(ann_id))
        return {"id": a.id, "title": a.title, "content": a.content, "type": a.announcement_type, "status": a.status}

    @staticmethod
    async def delete_announcement(db: AsyncSession, admin_id: int, ann_id: int) -> None:
        result = await db.execute(select(Announcement).where(Announcement.id == ann_id))
        a = result.scalar_one_or_none()
        if not a:
            raise NotFoundException(message="公告不存在")
        await db.delete(a)
        await AdminService.log_operation(db, admin_id, "delete", "announcement", str(ann_id))

    # ── Admin Users ─────────────────────────────────────────────────

    @staticmethod
    async def list_admins(db: AsyncSession) -> list:
        result = await db.execute(select(AdminUser).order_by(AdminUser.id))
        return [{"id": a.id, "username": a.username, "role": a.role, "status": a.status, "last_login": a.last_login.isoformat() if a.last_login else None, "create_time": a.create_time.isoformat() if a.create_time else None} for a in result.scalars().all()]

    @staticmethod
    async def create_admin(db: AsyncSession, admin_id: int, username: str, password: str, role: str) -> Dict[str, Any]:
        existing = await db.execute(select(AdminUser).where(AdminUser.username == username))
        if existing.scalar_one_or_none():
            raise BadRequestException(message="用户名已存在")
        admin = AdminUser(username=username, password_hash=hash_password(password), role=role)
        db.add(admin)
        await db.flush()
        await db.refresh(admin)
        await AdminService.log_operation(db, admin_id, "create", "admin", str(admin.id), {"username": username, "role": role})
        return {"id": admin.id, "username": admin.username, "role": admin.role, "status": admin.status}

    @staticmethod
    async def update_admin_status(db: AsyncSession, admin_id: int, target_id: int, status: str) -> Dict[str, Any]:
        result = await db.execute(select(AdminUser).where(AdminUser.id == target_id))
        admin = result.scalar_one_or_none()
        if not admin:
            raise NotFoundException(message="管理员不存在")
        admin.status = status
        await db.flush()
        await AdminService.log_operation(db, admin_id, "update", "admin", str(target_id), {"status": status})
        return {"id": admin.id, "username": admin.username, "role": admin.role, "status": admin.status}

    # ── Order / Payment / Dividend Queries ──────────────────────────

    @staticmethod
    async def list_mall_orders(db: AsyncSession, status: Optional[str], page: int, size: int) -> Dict[str, Any]:
        from app.services.mall_service import MallService
        conditions = []
        if status:
            conditions.append(MallOrder.status == status)
        query = select(MallOrder).where(and_(*conditions)).order_by(desc(MallOrder.create_time)).offset((page-1)*size).limit(size)
        count_q = select(func.count(MallOrder.id)).where(and_(*conditions))
        total = (await db.execute(count_q)).scalar() or 0
        result = await db.execute(query)
        orders = result.scalars().all()
        items = []
        for o in orders:
            items.append(await MallService._get_order_with_items(db, o))
        return {"items": items, "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size)}

    @staticmethod
    async def list_payment_orders(db: AsyncSession, status: Optional[str], page: int, size: int) -> Dict[str, Any]:
        conditions = []
        if status:
            conditions.append(PaymentOrder.status == status)
        query = select(PaymentOrder).where(and_(*conditions)).order_by(desc(PaymentOrder.create_time)).offset((page-1)*size).limit(size)
        count_q = select(func.count(PaymentOrder.id)).where(and_(*conditions))
        total = (await db.execute(count_q)).scalar() or 0
        result = await db.execute(query)
        orders = result.scalars().all()
        return {"items": [{"id": o.id, "order_id": o.order_id, "user_id": o.user_id, "total_amount": float(o.total_amount), "cash_amount": float(o.cash_amount), "balance_amount": float(o.balance_amount), "cash_channel": o.cash_channel, "status": o.status, "paid_at": o.paid_at.isoformat() if o.paid_at else None, "create_time": o.create_time.isoformat() if o.create_time else None} for o in orders],
                "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size)}

    @staticmethod
    async def list_dividend_snapshots(db: AsyncSession, page: int, size: int) -> Dict[str, Any]:
        query = select(DividendSnapshot).order_by(desc(DividendSnapshot.snapshot_date)).offset((page-1)*size).limit(size)
        count_q = select(func.count(DividendSnapshot.id))
        total = (await db.execute(count_q)).scalar() or 0
        result = await db.execute(query)
        items = result.scalars().all()
        return {"items": [{"id": s.id, "snapshot_date": s.snapshot_date.isoformat(), "total_quan_pool": float(s.total_quan_pool), "total_holders": s.total_holders, "merkle_root": s.merkle_root, "status": s.status} for s in items],
                "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size)}

    # ── Operation Logs ──────────────────────────────────────────────

    @staticmethod
    async def list_operation_logs(db: AsyncSession, page: int, size: int) -> Dict[str, Any]:
        query = select(AdminOperationLog).order_by(desc(AdminOperationLog.create_time)).offset((page-1)*size).limit(size)
        count_q = select(func.count(AdminOperationLog.id))
        total = (await db.execute(count_q)).scalar() or 0
        result = await db.execute(query)
        logs = result.scalars().all()
        return {"items": [{"id": l.id, "admin_id": l.admin_id, "admin_username": l.admin_username, "action": l.action, "target_type": l.target_type, "target_id": l.target_id, "detail": l.detail, "create_time": l.create_time.isoformat() if l.create_time else None} for l in logs],
                "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size)}
