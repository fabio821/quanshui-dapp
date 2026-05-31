"""Aggregate all Pydantic schema exports."""

from app.schemas.auth import (
    RegisterReq, RegisterCodeReq, LoginPasswordReq, LoginCodeReq,
    TokenResp, RefreshTokenReq, PasswordResetReq, PasswordChangeReq,
    PasswordForgotReq, PasswordForgotCodeReq, UserInfoResp,
    LogoutReq, VerificationCodeResp,
)
from app.schemas.asset import (
    MintQuanReq, MintBalanceReq, RedeemQuanReq,
    UserAssetsResp, AssetLogResp, PaginatedAssetLogResp,
)
from app.schemas.member import (
    CheckinResp, LevelInfoResp, ExpLogResp,
    RankingEntryResp, PaginatedRankingResp, CheckinHistoryResp,
)
from app.schemas.game import (
    PlaceBetReq, GameIssueResp, GameBetResp, BetResultResp,
)
from app.schemas.payment import (
    HybridPayReq, PaymentResp, PayCallbackResp,
    PaymentOrderResp, PaymentOrderListResp,
)
from app.schemas.meituan import (
    SearchResultItem, SearchResultResp,
    MeituanCreateOrderReq, MeituanOrderResp, MeituanOrderListResp,
)
from app.schemas.mall import (
    CategoryResp, ProductResp, ProductListResp,
    CartAddReq, CartUpdateReq, CartItemResp, CartResp,
    CheckoutReq, OrderItemResp, MallOrderResp, MallOrderListResp,
)
from app.schemas.notification import (
    NotificationResp, NotificationListResp,
    NotificationCreateReq, NotificationBatchCreateReq,
)
from app.schemas.dividend import (
    DividendSnapshotResp, UserDividendResp,
    ClaimableDividendResp, DividendHistoryResp,
)
from app.schemas.admin import (
    AdminLoginReq, AdminTokenResp,
    BannerReq, AnnouncementReq,
    AdminCreateUserReq, ProductCreateReq, CategoryReq,
)

__all__ = [
    "RegisterReq", "RegisterCodeReq", "LoginPasswordReq", "LoginCodeReq",
    "TokenResp", "RefreshTokenReq", "PasswordResetReq", "PasswordChangeReq",
    "PasswordForgotReq", "PasswordForgotCodeReq", "UserInfoResp",
    "LogoutReq", "VerificationCodeResp",
    "MintQuanReq", "MintBalanceReq", "RedeemQuanReq",
    "UserAssetsResp", "AssetLogResp", "PaginatedAssetLogResp",
    "CheckinResp", "LevelInfoResp", "ExpLogResp",
    "RankingEntryResp", "PaginatedRankingResp", "CheckinHistoryResp",
    "PlaceBetReq", "GameIssueResp", "GameBetResp", "BetResultResp",
    "HybridPayReq", "PaymentResp", "PayCallbackResp",
    "PaymentOrderResp", "PaymentOrderListResp",
    "SearchResultItem", "SearchResultResp",
    "MeituanCreateOrderReq", "MeituanOrderResp", "MeituanOrderListResp",
    "CategoryResp", "ProductResp", "ProductListResp",
    "CartAddReq", "CartUpdateReq", "CartItemResp", "CartResp",
    "CheckoutReq", "OrderItemResp", "MallOrderResp", "MallOrderListResp",
    "NotificationResp", "NotificationListResp",
    "NotificationCreateReq", "NotificationBatchCreateReq",
    "DividendSnapshotResp", "UserDividendResp",
    "ClaimableDividendResp", "DividendHistoryResp",
    "AdminLoginReq", "AdminTokenResp",
    "BannerReq", "AnnouncementReq",
    "AdminCreateUserReq", "ProductCreateReq", "CategoryReq",
]
