from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.catalog.models import Brand, CanonicalProduct, Category, Supplier, SupplierOffer


class Command(BaseCommand):
    help = "Seed labeled sample data for EcomShop (نوبازار) Phase 1."

    def handle(self, *args, **options):
        cat_digital, _ = Category.objects.get_or_create(
            slug="digital-accessories",
            defaults={"name": "لوازم جانبی دیجیتال", "display_order": 1},
        )
        cat_audio, _ = Category.objects.get_or_create(
            slug="audio",
            defaults={"name": "صوتی و هدفون", "display_order": 2},
        )
        cat_home, _ = Category.objects.get_or_create(
            slug="smart-home",
            defaults={"name": "خانه هوشمند", "display_order": 3},
        )
        cat_office, _ = Category.objects.get_or_create(
            slug="office-tools",
            defaults={"name": "تجهیزات میز کار", "display_order": 4},
        )

        brand_anker, _ = Brand.objects.get_or_create(slug="anker", defaults={"name": "انکر"})
        brand_sony, _ = Brand.objects.get_or_create(slug="sony", defaults={"name": "سونی"})
        brand_xiaomi, _ = Brand.objects.get_or_create(slug="xiaomi", defaults={"name": "شیائومی"})
        brand_logitech, _ = Brand.objects.get_or_create(slug="logitech", defaults={"name": "لاجیتک"})

        sup_tehran, _ = Supplier.objects.get_or_create(
            code="tehran-dist-01",
            defaults={
                "name": "پخش فناوری تهران (نمونه)",
                "source_type": "authorized_feed",
                "is_active": True,
                "reliability_score": 96,
                "sync_status": "healthy",
                "last_sync_at": timezone.now(),
            },
        )
        sup_pars, _ = Supplier.objects.get_or_create(
            code="pars-supply-02",
            defaults={
                "name": "تأمین هوشمند پارس (نمونه)",
                "source_type": "csv_import",
                "is_active": True,
                "reliability_score": 91,
                "sync_status": "healthy",
                "last_sync_at": timezone.now(),
            },
        )

        p1, _ = CanonicalProduct.objects.get_or_create(
            slug="sony-wh1000xm5-sample",
            defaults={
                "title": "هدفون بی‌سیم سونی مدل WH-1000XM5 (نمونه)",
                "model_code": "WH-1000XM5",
                "brand": brand_sony,
                "category": cat_audio,
                "supply_mode": CanonicalProduct.SupplyMode.HYBRID,
                "status": CanonicalProduct.Status.PUBLISHED,
                "base_cost_toman": 14500000,
                "selling_price_toman": 16800000,
                "owned_stock": 6,
                "warranty_summary": "۱۸ ماه گارانتی شرکتی معتبر",
                "shipping_summary": "ارسال فوری از انبار تهران",
                "color_name": "مشکی مات",
                "rating": 4.8,
                "review_count": 42,
                "short_description": "هدفون دورگوشی با حذف نویز فعال پیشرفته و شارژدهی ۳۰ ساعته.",
                "description": (
                    "این محصول یک نمونه آزمایشی برای نمایش صفحه جزئیات کالا در نوبازار است. "
                    "پشتیبانی از اتصال هم‌زمان به دو دستگاه، کیفیت مکالمه شفاف و طراحی سبک."
                ),
                "features_json": [
                    "حذف نویز فعال (ANC) هوشمند با ۸ میکروفون",
                    "تا ۳۰ ساعت شارژدهی مداوم",
                    "شارژ سریع ۳ دقیقه برای ۳ ساعت پخش",
                ],
                "specs_json": [
                    {"label": "نوع اتصال", "value": "بلوتوث ۵.۲ و جک ۳.۵ میلی‌متری"},
                    {"label": "وزن", "value": "۲۵۰ گرم"},
                    {"label": "درگاه شارژ", "value": "USB-C"},
                ],
                "is_featured": True,
            },
        )

        p2, _ = CanonicalProduct.objects.get_or_create(
            slug="anker-powercore-20k-sample",
            defaults={
                "title": "پاوربانک انکر مدل PowerCore 20000mAh (نمونه)",
                "model_code": "A1287",
                "brand": brand_anker,
                "category": cat_digital,
                "supply_mode": CanonicalProduct.SupplyMode.OWNED,
                "status": CanonicalProduct.Status.PUBLISHED,
                "base_cost_toman": 2400000,
                "selling_price_toman": 2850000,
                "owned_stock": 18,
                "warranty_summary": "۱۲ ماه گارانتی تعویض",
                "shipping_summary": "ارسال همان روز در تهران",
                "color_name": "مشکی",
                "rating": 4.7,
                "review_count": 29,
                "short_description": "پاوربانک ۲۰ هزار میلی‌آمپر با توان خروجی ۲۰ وات PD.",
                "description": "مناسب برای شارژ سریع گوشی‌های هوشمند و تبلت با ایمنی چندلایه.",
                "features_json": [
                    "ظرفیت واقعی ۲۰٬۰۰۰ میلی‌آمپر ساعت",
                    "پشتیبانی از شارژ سریع Power Delivery 20W",
                ],
                "specs_json": [
                    {"label": "ظرفیت", "value": "20000mAh"},
                    {"label": "تعداد خروجی", "value": "۲ عدد (USB-A + USB-C)"},
                ],
                "is_featured": True,
            },
        )

        p3, _ = CanonicalProduct.objects.get_or_create(
            slug="logitech-mx-master-3s-sample",
            defaults={
                "title": "ماوس بی‌سیم لاجیتک مدل MX Master 3S (نمونه)",
                "model_code": "MX-MASTER-3S",
                "brand": brand_logitech,
                "category": cat_office,
                "supply_mode": CanonicalProduct.SupplyMode.SUPPLIER,
                "status": CanonicalProduct.Status.PUBLISHED,
                "base_cost_toman": 5200000,
                "selling_price_toman": 5980000,
                "owned_stock": 0,
                "warranty_summary": "۲۴ ماه گارانتی اصلی",
                "shipping_summary": "تأمین و ارسال ۲ تا ۳ روز کاری",
                "color_name": "خاکستری گرافیتی",
                "rating": 4.9,
                "review_count": 17,
                "short_description": "ماوس ارگونومیک حرفه‌ای با کلیک بی‌صدا و اسکرول مغناطیسی.",
                "description": "طراحی شده برای برنامه‌نویسان، طراحان و کارهای طولانی‌مدت اداری.",
                "features_json": [
                    "سنسور دقیق ۸۰۰۰ DPI روی سطوح مختلف",
                    "اتصال هم‌زمان به ۳ دستگاه",
                ],
                "specs_json": [
                    {"label": "نوع سنسور", "value": "Darkfield High Precision"},
                    {"label": "باتری", "value": "قابل شارژ با USB-C"},
                ],
                "is_featured": True,
            },
        )

        p4, _ = CanonicalProduct.objects.get_or_create(
            slug="xiaomi-smart-desk-lamp-sample",
            defaults={
                "title": "چراغ مطالعه هوشمند شیائومی مدل 1S (نمونه)",
                "model_code": "MJTD01SYL",
                "brand": brand_xiaomi,
                "category": cat_home,
                "supply_mode": CanonicalProduct.SupplyMode.SUPPLIER,
                "status": CanonicalProduct.Status.DRAFT,
                "base_cost_toman": 2100000,
                "selling_price_toman": 2415000,
                "owned_stock": 0,
                "warranty_summary": "۱۲ ماه گارانتی شرکتی",
                "shipping_summary": "تأمین از تأمین‌کننده مجاز",
                "color_name": "سفید",
                "rating": 4.6,
                "review_count": 11,
                "short_description": "چراغ مطالعه با تنظیم دمای رنگ و کنترل از طریق اپلیکیشن.",
                "description": "نور بدون پرش مناسب مطالعه و میز کار.",
                "features_json": ["تنظیم دمای رنگ ۲۶۰۰ تا ۵۰۰۰ کلوین"],
                "specs_json": [{"label": "توان مصرفی", "value": "۹ وات"}],
                "is_featured": False,
            },
        )

        SupplierOffer.objects.get_or_create(
            product=p1,
            supplier=sup_tehran,
            supplier_sku="TD-XM5-BLK",
            defaults={
                "acquisition_cost_toman": 14500000,
                "stock_estimate": 5,
                "delivery_days": 1,
                "warranty_text": "۱۸ ماه گارانتی شرکتی",
                "freshness_status": "fresh",
                "is_selected": True,
            },
        )
        SupplierOffer.objects.get_or_create(
            product=p1,
            supplier=sup_pars,
            supplier_sku="PS-XM5-01",
            defaults={
                "acquisition_cost_toman": 14850000,
                "stock_estimate": 3,
                "delivery_days": 2,
                "warranty_text": "۱۸ ماه گارانتی شرکتی",
                "freshness_status": "fresh",
                "is_selected": False,
            },
        )
        SupplierOffer.objects.get_or_create(
            product=p3,
            supplier=sup_tehran,
            supplier_sku="TD-MX3S",
            defaults={
                "acquisition_cost_toman": 5200000,
                "stock_estimate": 4,
                "delivery_days": 2,
                "warranty_text": "۲۴ ماه گارانتی اصلی",
                "freshness_status": "fresh",
                "is_selected": True,
            },
        )
        SupplierOffer.objects.get_or_create(
            product=p4,
            supplier=sup_pars,
            supplier_sku="PS-LAMP-1S",
            defaults={
                "acquisition_cost_toman": 2100000,
                "stock_estimate": 7,
                "delivery_days": 3,
                "warranty_text": "۱۲ ماه گارانتی شرکتی",
                "freshness_status": "fresh",
                "is_selected": True,
            },
        )

        self.stdout.write(self.style.SUCCESS("Seeded sample data successfully."))
