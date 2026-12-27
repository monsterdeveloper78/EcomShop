import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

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
    client = APIClient()

    home = client.get("/api/storefront/home/")
    assert home.status_code == 200
    data = home.json()
    assert len(data["featured_products"]) >= 3

    slug = data["featured_products"][0]["slug"]
    detail = client.get(f"/api/storefront/products/{slug}/")
    assert detail.status_code == 200
    assert detail.json()["slug"] == slug

    dash = client.get("/api/admin/dashboard/")
    assert dash.status_code == 200
    assert "kpis" in dash.json()

    hub = client.get("/api/admin/products/")
    assert hub.status_code == 200
    assert hub.json()["counts"]["products"] >= 4


@pytest.mark.django_db
def test_publish_rejects_below_cost_floor():
    call_command("seed_demo_data")
    client = APIClient()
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
