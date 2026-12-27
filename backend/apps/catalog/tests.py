import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import CanonicalProduct


@pytest.mark.django_db
def test_health_endpoint():
    client = APIClient()
    res = client.get("/api/health/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


@pytest.mark.django_db
def test_storefront_and_admin_endpoints_with_seed():
    call_command("seed_demo_data")
    manager = User.objects.create_user("09128888881", role=User.Role.STORE_MANAGER)
    client = APIClient()

    home = client.get("/api/storefront/home/")
    assert home.status_code == 200
    data = home.json()
    assert len(data["featured_products"]) >= 3

    slug = data["featured_products"][0]["slug"]
    detail = client.get(f"/api/storefront/products/{slug}/")
    assert detail.status_code == 200
    assert detail.json()["slug"] == slug

    client.force_authenticate(user=manager)
    dash = client.get("/api/admin/dashboard/")
    assert dash.status_code == 200
    assert "kpis" in dash.json()

    hub = client.get("/api/admin/products/")
    assert hub.status_code == 200
    assert hub.json()["counts"]["products"] >= 4
    assert hub.json()["products"][0]["base_cost_toman"] is not None


@pytest.mark.django_db
def test_publish_rejects_below_cost_floor():
    call_command("seed_demo_data")
    manager = User.objects.create_user("09128888882", role=User.Role.STORE_MANAGER)
    client = APIClient()
    client.force_authenticate(user=manager)

    draft = CanonicalProduct.objects.filter(status=CanonicalProduct.Status.DRAFT).first()
    assert draft is not None

    bad_res = client.post(
        f"/api/admin/products/{draft.id}/publish/",
        {"selling_price_toman": draft.base_cost_toman - 1000},
        format="json",
    )
    assert bad_res.status_code == 400

    good_res = client.post(
        f"/api/admin/products/{draft.id}/publish/",
        {"selling_price_toman": draft.base_cost_toman + 300000},
        format="json",
    )
    assert good_res.status_code == 200
    assert good_res.json()["status"] == "published"


@pytest.mark.django_db
def test_admin_endpoints_authorization_and_cost_masking():
    call_command("seed_demo_data")
    draft = CanonicalProduct.objects.filter(status=CanonicalProduct.Status.DRAFT).first()
    assert draft is not None

    anon = APIClient()
    assert anon.get("/api/admin/dashboard/").status_code in (401, 403)
    assert anon.get("/api/admin/products/").status_code in (401, 403)
    assert anon.post(f"/api/admin/products/{draft.id}/publish/", {}, format="json").status_code in (401, 403)

    customer = User.objects.create_user("09128888883", role=User.Role.CUSTOMER)
    cust_client = APIClient()
    cust_client.force_authenticate(user=customer)
    assert cust_client.get("/api/admin/dashboard/").status_code == 403
    assert cust_client.get("/api/admin/products/").status_code == 403
    assert cust_client.post(f"/api/admin/products/{draft.id}/publish/", {}, format="json").status_code == 403

    content_mgr = User.objects.create_user("09128888884", role=User.Role.CONTENT_MANAGER)
    cm_client = APIClient()
    cm_client.force_authenticate(user=content_mgr)
    hub_res = cm_client.get("/api/admin/products/")
    assert hub_res.status_code == 200
    # Cost & supplier acquisition cost must be masked for content_manager
    assert hub_res.json()["products"][0]["base_cost_toman"] is None
    # content_manager cannot publish
    pub_res = cm_client.post(
        f"/api/admin/products/{draft.id}/publish/",
        {"selling_price_toman": draft.base_cost_toman + 500000},
        format="json",
    )
    assert pub_res.status_code == 403

    # Dashboard masks financial KPIs and supplier names for support_agent / content_manager
    cm_dash = cm_client.get("/api/admin/dashboard/")
    assert cm_dash.status_code == 200
    assert cm_dash.json()["kpis"]["sales_toman"] is None
    assert cm_dash.json()["kpis"]["profit_toman"] is None
    assert cm_dash.json()["weekly_sales"] == []

    # finance_manager sees financial KPIs and costs, but cannot publish
    fin_mgr = User.objects.create_user("09128888885", role=User.Role.FINANCE_MANAGER)
    fin_client = APIClient()
    fin_client.force_authenticate(user=fin_mgr)
    fin_dash = fin_client.get("/api/admin/dashboard/")
    assert fin_dash.status_code == 200
    assert fin_dash.json()["kpis"]["sales_toman"] is not None

    fin_hub = fin_client.get("/api/admin/products/")
    assert fin_hub.status_code == 200
    assert fin_hub.json()["permissions"]["can_view_costs"] is True
    assert fin_hub.json()["permissions"]["can_publish"] is False
    assert fin_client.post(f"/api/admin/products/{draft.id}/publish/", {}, format="json").status_code == 403
