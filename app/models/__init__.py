"""
app/models/__init__.py
Import ALL model files here so Alembic can detect every table automatically.
"""
from app.models.config import PlatformSetting, FeatureFlag, ExchangeRate, SystemAnnouncement
from app.models.providers import ProviderType, Provider
from app.models.users import User, UserSession, UserPreference
from app.models.auth import (
    UserCredential, EmailVerificationToken, PasswordResetToken,
    OtpCode, SocialAuthProvider, RefreshToken, LoginAttempt,
    MagicLinkToken, AccountDeletionRequest, UserBlacklist,
)
from app.models.subscriptions import (
    SubscriptionPlan, SubscriptionPlanHistory, Subscription,
    SubscriptionChange, SubscriptionTrial, SubscriptionRenewalAttempt,
)
from app.models.points import PointsBlock, PointsLedger, PointsGrantLog
from app.models.ai_models import ModelTier, AiModel, FeatureCost, ModelPlanQuota
from app.models.payments import (
    TopupPackage, Topup, PaymentTransaction, PaymentWebhook,
    TaxRate, Invoice, RefundRequest,
)
from app.models.usage import AiUsageLog, FeatureUsageLog, RateLimitWindow, AuthRateLimit
from app.models.jobs import ScheduledJob, JobRunLog, DistributedLock
from app.models.conversations import (
    ConversationFolder, Conversation, Message,
    MessageHistory, MessageFeedback, SharedConversation,
    FileAttachment, FileScanLog,
)
from app.models.admin import AdminUser, AuditLog, AdminActivityLog
from app.models.teams import Team, TeamMember, TeamInvitation, ApiKey
from app.models.notifications import NotificationTemplate, Notification
from app.models.growth import PromoCode, PromoRedemption, ReferralReward, Waitlist
from app.models.support import SupportTicket, SupportMessage
from app.models.analytics import DailyPlatformMetric, ABTest, ABTestAssignment

__all__ = [
    "PlatformSetting", "FeatureFlag", "ExchangeRate", "SystemAnnouncement",
    "ProviderType", "Provider",
    "User", "UserSession", "UserPreference",
    "UserCredential", "EmailVerificationToken", "PasswordResetToken",
    "OtpCode", "SocialAuthProvider", "RefreshToken", "LoginAttempt",
    "MagicLinkToken", "AccountDeletionRequest", "UserBlacklist",
    "SubscriptionPlan", "SubscriptionPlanHistory", "Subscription",
    "SubscriptionChange", "SubscriptionTrial", "SubscriptionRenewalAttempt",
    "PointsBlock", "PointsLedger", "PointsGrantLog",
    "ModelTier", "AiModel", "FeatureCost", "ModelPlanQuota",
    "TopupPackage", "Topup", "PaymentTransaction", "PaymentWebhook",
    "TaxRate", "Invoice", "RefundRequest",
    "AiUsageLog", "FeatureUsageLog", "RateLimitWindow", "AuthRateLimit",
    "ScheduledJob", "JobRunLog", "DistributedLock",
    "ConversationFolder", "Conversation", "Message",
    "MessageHistory", "MessageFeedback", "SharedConversation",
    "FileAttachment", "FileScanLog",
    "AdminUser", "AuditLog", "AdminActivityLog",
    "Team", "TeamMember", "TeamInvitation", "ApiKey",
    "NotificationTemplate", "Notification",
    "PromoCode", "PromoRedemption", "ReferralReward", "Waitlist",
    "SupportTicket", "SupportMessage",
    "DailyPlatformMetric", "ABTest", "ABTestAssignment",
]