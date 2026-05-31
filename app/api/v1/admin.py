"""Admin API — 29 endpoints for backend management."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, Path, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import success_response
from app.models.dividend import DividendSnapshot
from app.schemas.admin import (
    AdminCreateUserReq,
    AdminLoginReq,
    AnnouncementReq,
    BannerReq,
    CategoryReq,
    ProductCreateReq,
)
from app.services.admin_service import AdminService

router = APIRouter()


async def get_admin(req: Request, db: AsyncSession = Depends(get_db)):
    auth = req.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        from app.core.exceptions import BadRequestException
        raise BadRequestException(message="未授权访问")
    payload = await AdminService.verify_token(auth[7:])
    return payload


# ── 1. Auth ─────────────────────────────────────────────────────────
@router.post("/admin/login", summary="管理员登录")
async def admin_login(req: AdminLoginReq, db: AsyncSession = Depends(get_db)):
    result = await AdminService.login(db, req.username, req.password)
    return success_response(data=result, message="登录成功")

# ── 2. Dashboard ────────────────────────────────────────────────────
@router.get("/admin/dashboard", summary="仪表盘统计")
async def admin_dashboard(admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.get_dashboard(db)
    return success_response(data=result)

# ── 3-4. User Management ────────────────────────────────────────────
@router.get("/admin/users", summary="用户列表")
async def admin_users(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                      admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_users(db, page, size)
    return success_response(data=result)

@router.get("/admin/users/{user_id}", summary="用户详情")
async def admin_user_detail(user_id: int = Path(..., gt=0), admin: Dict = Depends(get_admin),
                            db: AsyncSession = Depends(get_db)):
    result = await AdminService.get_user_detail(db, user_id)
    return success_response(data=result)

# ── 5-9. Game Management ────────────────────────────────────────────
@router.get("/admin/game/issues", summary="游戏期号列表")
async def admin_game_issues(game_type: str = Query(...), status: Optional[str] = Query(None),
                            page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                            admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    from app.services.game_service import GameService
    result = await GameService.get_issues(db, game_type, status, page, size)
    return success_response(data=result)

@router.get("/admin/game/bets", summary="投注记录")
async def admin_game_bets(issue_id: Optional[int] = Query(None), page: int = Query(1, ge=1),
                          size: int = Query(10, ge=1, le=100), admin: Dict = Depends(get_admin),
                          db: AsyncSession = Depends(get_db)):
    from app.models.game import GameBet
    from sqlalchemy import select, desc, func
    conditions = []
    if issue_id:
        conditions.append(GameBet.issue_id == issue_id)
    query = select(GameBet).where(*conditions).order_by(desc(GameBet.create_time)).offset((page-1)*size).limit(size)
    count_q = select(func.count(GameBet.id)).where(*conditions)
    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(query)
    bets = result.scalars().all()
    items = [{"id": b.id, "user_id": b.user_id, "game_type": b.game_type, "issue_id": b.issue_id, "option": b.option, "bet_amount": float(b.bet_amount), "odds": float(b.odds), "status": b.status, "payout": float(b.payout) if b.payout else None, "create_time": b.create_time.isoformat() if b.create_time else None} for b in bets]
    return success_response(data={"items": items, "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size)})

@router.post("/admin/game/issues/{issue_id}/settle", summary="结算期号")
async def admin_settle_issue(issue_id: int = Path(..., gt=0), game_type: str = Query(...), result: str = Query(...),
                             admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    res = await AdminService.settle_game(db, admin["admin_id"], issue_id, result, game_type)
    return success_response(data=res, message="结算成功")

@router.put("/admin/game/issues/{issue_id}", summary="更新期号")
async def admin_update_issue(issue_id: int = Path(..., gt=0), data: Dict[str, Any] = None,
                             admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    from app.models.game import GameIssue
    from sqlalchemy import select
    result = await db.execute(select(GameIssue).where(GameIssue.id == issue_id))
    issue = result.scalar_one_or_none()
    if not issue:
        from app.core.exceptions import NotFoundException
        raise NotFoundException(message="期号不存在")
    for k, v in (data or {}).items():
        if hasattr(issue, k):
            setattr(issue, k, v)
    await db.flush()
    await AdminService.log_operation(db, admin["admin_id"], "update", "game_issue", str(issue_id))
    return success_response(data={"id": issue.id, "status": issue.status})

@router.post("/admin/game/issues", summary="创建期号")
async def admin_create_issue(data: Dict[str, Any], admin: Dict = Depends(get_admin),
                             db: AsyncSession = Depends(get_db)):
    from app.models.game import GameIssue
    issue = GameIssue(**{k: v for k, v in data.items() if hasattr(GameIssue, k)})
    db.add(issue)
    await db.flush()
    await db.refresh(issue)
    await AdminService.log_operation(db, admin["admin_id"], "create", "game_issue", str(issue.id))
    return success_response(data={"id": issue.id, "issue_number": issue.issue_number, "game_type": issue.game_type, "status": issue.status})

# ── 10-12. Product & Category Management ────────────────────────────
@router.post("/admin/categories", summary="创建分类")
async def admin_create_category(req: CategoryReq, admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.create_category(db, admin["admin_id"], req.name, req.icon, req.sort_order)
    return success_response(data=result, message="分类已创建")

@router.put("/admin/categories/{cat_id}", summary="更新分类")
async def admin_update_category(cat_id: int = Path(...), req: CategoryReq = None,
                                admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.update_category(db, admin["admin_id"], cat_id, req.name, req.icon, req.sort_order)
    return success_response(data=result)

@router.delete("/admin/categories/{cat_id}", summary="删除分类")
async def admin_delete_category(cat_id: int = Path(...), admin: Dict = Depends(get_admin),
                                db: AsyncSession = Depends(get_db)):
    await AdminService.delete_category(db, admin["admin_id"], cat_id)
    return success_response(message="分类已删除")

@router.post("/admin/products", summary="创建商品")
async def admin_create_product(req: ProductCreateReq, admin: Dict = Depends(get_admin),
                               db: AsyncSession = Depends(get_db)):
    result = await AdminService.create_product(db, admin["admin_id"], req.model_dump())
    return success_response(data=result, message="商品已创建")

@router.put("/admin/products/{prod_id}", summary="更新商品")
async def admin_update_product(prod_id: int = Path(...), req: ProductCreateReq = None,
                               admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.update_product(db, admin["admin_id"], prod_id, req.model_dump())
    return success_response(data=result)

@router.delete("/admin/products/{prod_id}", summary="删除商品")
async def admin_delete_product(prod_id: int = Path(...), admin: Dict = Depends(get_admin),
                               db: AsyncSession = Depends(get_db)):
    await AdminService.delete_product(db, admin["admin_id"], prod_id)
    return success_response(message="商品已删除")

# ── 13-16. Banners ──────────────────────────────────────────────────
@router.get("/admin/banners", summary="Banner列表")
async def admin_banners(admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_banners(db)
    return success_response(data=result)

@router.post("/admin/banners", summary="创建Banner")
async def admin_create_banner(req: BannerReq, admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.create_banner(db, admin["admin_id"], req.model_dump())
    return success_response(data=result, message="Banner已创建")

@router.put("/admin/banners/{banner_id}", summary="更新Banner")
async def admin_update_banner(banner_id: int = Path(...), req: BannerReq = None,
                              admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.update_banner(db, admin["admin_id"], banner_id, req.model_dump())
    return success_response(data=result)

@router.delete("/admin/banners/{banner_id}", summary="删除Banner")
async def admin_delete_banner(banner_id: int = Path(...), admin: Dict = Depends(get_admin),
                              db: AsyncSession = Depends(get_db)):
    await AdminService.delete_banner(db, admin["admin_id"], banner_id)
    return success_response(message="Banner已删除")

# ── 17-20. Announcements ────────────────────────────────────────────
@router.get("/admin/announcements", summary="公告列表")
async def admin_announcements(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                              admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_announcements(db, page, size)
    return success_response(data=result)

@router.post("/admin/announcements", summary="创建公告")
async def admin_create_announcement(req: AnnouncementReq, admin: Dict = Depends(get_admin),
                                    db: AsyncSession = Depends(get_db)):
    result = await AdminService.create_announcement(db, admin["admin_id"], req.model_dump())
    return success_response(data=result, message="公告已创建")

@router.put("/admin/announcements/{ann_id}", summary="更新公告")
async def admin_update_announcement(ann_id: int = Path(...), req: AnnouncementReq = None,
                                    admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.update_announcement(db, admin["admin_id"], ann_id, req.model_dump())
    return success_response(data=result)

@router.delete("/admin/announcements/{ann_id}", summary="删除公告")
async def admin_delete_announcement(ann_id: int = Path(...), admin: Dict = Depends(get_admin),
                                    db: AsyncSession = Depends(get_db)):
    await AdminService.delete_announcement(db, admin["admin_id"], ann_id)
    return success_response(message="公告已删除")

# ── 21-23. Admin Management ─────────────────────────────────────────
@router.get("/admin/admins", summary="管理员列表")
async def admin_list_admins(admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_admins(db)
    return success_response(data=result)

@router.post("/admin/admins", summary="创建管理员")
async def admin_create_admin(req: AdminCreateUserReq, admin: Dict = Depends(get_admin),
                             db: AsyncSession = Depends(get_db)):
    result = await AdminService.create_admin(db, admin["admin_id"], req.username, req.password, req.role)
    return success_response(data=result, message="管理员已创建")

@router.put("/admin/admins/{admin_id}/status", summary="更新管理员状态")
async def admin_update_admin_status(admin_id: int = Path(...), status: str = Query(...),
                                    admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.update_admin_status(db, admin["admin_id"], admin_id, status)
    return success_response(data=result)

# ── 24-25. Order Queries ────────────────────────────────────────────
@router.get("/admin/orders", summary="商城订单列表")
async def admin_orders(status: Optional[str] = Query(None), page: int = Query(1, ge=1),
                       size: int = Query(10, ge=1, le=100), admin: Dict = Depends(get_admin),
                       db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_mall_orders(db, status, page, size)
    return success_response(data=result)

@router.get("/admin/payment/orders", summary="支付订单列表")
async def admin_payment_orders(status: Optional[str] = Query(None), page: int = Query(1, ge=1),
                               size: int = Query(10, ge=1, le=100), admin: Dict = Depends(get_admin),
                               db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_payment_orders(db, status, page, size)
    return success_response(data=result)

# ── 26-27. Dividend ─────────────────────────────────────────────────
@router.get("/admin/dividend/snapshots", summary="分红快照列表")
async def admin_dividend_snapshots(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                                   admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_dividend_snapshots(db, page, size)
    return success_response(data=result)

@router.post("/admin/dividend/trigger", summary="触发分红")
async def admin_trigger_dividend(admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    from app.services.dividend_service import DividendService
    result = await DividendService.trigger_daily_dividend(db)
    await AdminService.log_operation(db, admin["admin_id"], "trigger", "dividend")
    return success_response(data=result, message="分红已触发")

# ── 28. Operation Logs ──────────────────────────────────────────────
@router.get("/admin/operation-logs", summary="操作日志")
async def admin_operation_logs(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                               admin: Dict = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    result = await AdminService.list_operation_logs(db, page, size)
    return success_response(data=result)

# ── 29. Public announcements ────────────────────────────────────────
@router.get("/admin/announcements/active", summary="对外公告列表(公开)")
async def public_announcements(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                               db: AsyncSession = Depends(get_db)):
    from app.models.admin import Announcement
    from sqlalchemy import select, desc, func, and_
    conditions = [Announcement.status == "active"]
    query = select(Announcement).where(and_(*conditions)).order_by(desc(Announcement.create_time)).offset((page-1)*size).limit(size)
    count_q = select(func.count(Announcement.id)).where(and_(*conditions))
    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(query)
    items = result.scalars().all()
    return success_response(data={
        "items": [{"id": a.id, "title": a.title, "content": a.content, "type": a.announcement_type, "create_time": a.create_time.isoformat() if a.create_time else None} for a in items],
        "total": total, "page": page, "size": size, "total_pages": max(1, (total + size - 1) // size),
    })
