"""
scripts/seed_data.py
Run this once after migrations to populate base data.
Command: python scripts/seed_data.py
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal
from app.models.providers import ProviderType, Provider
from app.models.subscriptions import SubscriptionPlan
from app.models.ai_models import ModelTier, FeatureCost
from app.models.payments import TopupPackage, TaxRate
from app.models.jobs import ScheduledJob
from sqlalchemy import select
from datetime import datetime, timezone


async def seed_provider_types(db: AsyncSession):
    types = ['payment', 'storage', 'ai_gateway', 'search', 'auth', 'email', 'sms']
    for name in types:
        exists = await db.execute(select(ProviderType).where(ProviderType.name == name))
        if not exists.scalar_one_or_none():
            db.add(ProviderType(name=name))
    await db.flush()
    print("  Provider types seeded.")


async def seed_providers(db: AsyncSession):
    providers = [
        dict(provider_type='ai_gateway', name='openrouter', display_name='OpenRouter',
             is_default=True, config={'base_url': 'https://openrouter.ai/api/v1'},
             secret_ref='OPENROUTER_API_KEY'),
        dict(provider_type='payment', name='safepay', display_name='Safepay',
             is_default=True, config={'base_url': 'https://sandbox.api.getsafepay.com'},
             secret_ref='SAFEPAY_SECRET_KEY'),
        dict(provider_type='storage', name='s3', display_name='AWS S3',
             is_default=True, config={}, secret_ref='AWS_SECRET_ACCESS_KEY'),
        dict(provider_type='search', name='tavily', display_name='Tavily',
             is_default=True, config={'base_url': 'https://api.tavily.com'},
             secret_ref='TAVILY_API_KEY'),
        dict(provider_type='email', name='sendgrid', display_name='SendGrid',
             is_default=True, config={}, secret_ref='SENDGRID_API_KEY'),
        dict(provider_type='sms', name='twilio', display_name='Twilio',
             is_default=True, config={}, secret_ref='TWILIO_AUTH_TOKEN'),
    ]
    for p in providers:
        exists = await db.execute(
            select(Provider).where(Provider.name == p['name'])
        )
        if not exists.scalar_one_or_none():
            db.add(Provider(**p))
    await db.flush()
    print("  Providers seeded.")


async def seed_subscription_plans(db: AsyncSession):
    plans = [
        dict(
            slug='starter', display_name='Starter',
            description='Perfect for individuals getting started with AI',
            price_pkr=2999, daily_points=100, max_block_points=700,
            block_days=7, grace_period_days=3,
            features={
                'image_gen': True, 'web_search': True,
                'pdf_upload': True, 'max_file_mb': 10,
                'api_access': False, 'priority_support': False,
            },
            free_fast_msg_limit=50, sort_order=1,
        ),
        dict(
            slug='pro', display_name='Pro',
            description='For power users who need more every day',
            price_pkr=9999, daily_points=333, max_block_points=2330,
            block_days=7, grace_period_days=3,
            features={
                'image_gen': True, 'web_search': True,
                'pdf_upload': True, 'max_file_mb': 50,
                'api_access': False, 'priority_support': True,
            },
            free_fast_msg_limit=50, sort_order=2,
        ),
        dict(
            slug='business', display_name='Business',
            description='For teams and professionals with heavy usage',
            price_pkr=24999, daily_points=1000, max_block_points=7000,
            block_days=7, grace_period_days=5,
            features={
                'image_gen': True, 'web_search': True,
                'pdf_upload': True, 'max_file_mb': 200,
                'api_access': True, 'priority_support': True,
            },
            free_fast_msg_limit=50, sort_order=3,
        ),
    ]
    for p in plans:
        exists = await db.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.slug == p['slug'])
        )
        if not exists.scalar_one_or_none():
            db.add(SubscriptionPlan(**p))
    await db.flush()
    print("  Subscription plans seeded.")


async def seed_model_tiers(db: AsyncSession):
    tiers = [
        dict(slug='fast',     display_name='Fast',     sort_order=1),
        dict(slug='everyday', display_name='Everyday', sort_order=2),
        dict(slug='premium',  display_name='Premium',  sort_order=3),
    ]
    for t in tiers:
        exists = await db.execute(
            select(ModelTier).where(ModelTier.slug == t['slug'])
        )
        if not exists.scalar_one_or_none():
            db.add(ModelTier(**t))
    await db.flush()
    print("  Model tiers seeded.")


async def seed_feature_costs(db: AsyncSession):
    costs = [
        dict(slug='web_search',     display_name='Web Search',
             points_per_use=5),
        dict(slug='image_standard', display_name='Image Generation Standard',
             points_per_use=50),
        dict(slug='image_hd',       display_name='Image Generation HD',
             points_per_use=100),
    ]
    for c in costs:
        exists = await db.execute(
            select(FeatureCost).where(FeatureCost.slug == c['slug'])
        )
        if not exists.scalar_one_or_none():
            db.add(FeatureCost(**c))
    await db.flush()
    print("  Feature costs seeded.")


async def seed_topup_packages(db: AsyncSession):
    packages = [
        dict(slug='quick', display_name='Quick Top-Up',
             price_pkr=500,  base_points=500,  bonus_points=0,   sort_order=1),
        dict(slug='saver', display_name='Saver',
             price_pkr=1500, base_points=1500, bonus_points=300,  sort_order=2),
        dict(slug='power', display_name='Power',
             price_pkr=3000, base_points=3000, bonus_points=1000, sort_order=3),
        dict(slug='pro',   display_name='Pro Top-Up',
             price_pkr=5000, base_points=5000, bonus_points=2500, sort_order=4),
    ]
    for p in packages:
        exists = await db.execute(
            select(TopupPackage).where(TopupPackage.slug == p['slug'])
        )
        if not exists.scalar_one_or_none():
            db.add(TopupPackage(**p))
    await db.flush()
    print("  Topup packages seeded.")


async def seed_tax_rates(db: AsyncSession):
    exists = await db.execute(
        select(TaxRate).where(TaxRate.country_code == 'PK')
    )
    if not exists.scalar_one_or_none():
        now = datetime.now(timezone.utc)
        db.add(TaxRate(
            name='Pakistan WHT on Digital Services',
            country_code='PK',
            rate_pct=15.00,
            effective_from=datetime(2024, 1, 1, tzinfo=timezone.utc),
            created_at=now,
        ))
    await db.flush()
    print("  Tax rates seeded.")


async def seed_scheduled_jobs(db: AsyncSession):
    jobs = [
        dict(job_name='daily_points_grant',
             cron_expression='0 0 * * *',
             description='Grant daily points to all active subscribers'),
        dict(job_name='block_expiry_sweep',
             cron_expression='5 0 * * *',
             description='Expire unused points blocks older than 7 days'),
        dict(job_name='subscription_renewal',
             cron_expression='10 0 * * *',
             description='Process subscription renewals due today'),
        dict(job_name='past_due_freeze',
             cron_expression='*/30 * * * *',
             description='Freeze points for past due subscriptions'),
        dict(job_name='balance_mv_refresh',
             cron_expression='*/5 * * * *',
             description='Refresh user points balance materialized view'),
        dict(job_name='rate_limit_cleanup',
             cron_expression='*/15 * * * *',
             description='Delete expired rate limit window records'),
        dict(job_name='daily_metrics',
             cron_expression='0 1 * * *',
             description='Snapshot daily platform metrics'),
    ]
    for j in jobs:
        exists = await db.execute(
            select(ScheduledJob).where(ScheduledJob.job_name == j['job_name'])
        )
        if not exists.scalar_one_or_none():
            db.add(ScheduledJob(**j))
    await db.flush()
    print("  Scheduled jobs seeded.")


async def main():
    print("Starting seed...")
    async with AsyncSessionLocal() as db:
        try:
            await seed_provider_types(db)
            await seed_providers(db)
            await seed_subscription_plans(db)
            await seed_model_tiers(db)
            await seed_feature_costs(db)
            await seed_topup_packages(db)
            await seed_tax_rates(db)
            await seed_scheduled_jobs(db)
            await db.commit()
            print("\n✅ Seed complete. All base data inserted.")
        except Exception as e:
            await db.rollback()
            print(f"\n❌ Seed failed: {e}")
            raise


if __name__ == '__main__':
    asyncio.run(main())