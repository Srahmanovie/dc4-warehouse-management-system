import pytest
from decimal import Decimal
from app.models.business import Business
from app.models.category import Category
from app.models.source import Source
from app.models.product_type import ProductType
from app.models.product import Product, ProductVariation
from app.models.image import ProductImage
from app.models.warehouse import Warehouse, Inventory


def test_business_model():
    business = Business(name="Test Business", code="TEST", description="A test business")
    assert business.name == "Test Business"
    assert business.code == "TEST"
    assert business.description == "A test business"


def test_category_model():
    category = Category(
        business_id=1,
        name="Electronics",
        code="ELEC",
        description="Electronic products",
        level=0,
    )
    assert category.name == "Electronics"
    assert category.code == "ELEC"
    assert category.level == 0


def test_product_model():
    product = Product(
        business_id=1,
        sku="PROD001",
        name="Test Product",
        description="A test product",
        sale_price=Decimal("99.99"),
        status="active",
    )
    assert product.sku == "PROD001"
    assert product.name == "Test Product"
    assert product.sale_price == Decimal("99.99")
    assert product.status == "active"


def test_product_variation_model():
    variation = ProductVariation(
        product_id=1,
        sku="PROD001-RED",
        name="Test Product Red",
        attributes={"color": "red", "size": "M"},
        sale_price=Decimal("99.99"),
        status="active",
    )
    assert variation.sku == "PROD001-RED"
    assert variation.attributes == {"color": "red", "size": "M"}
    assert variation.status == "active"


def test_inventory_model():
    inventory = Inventory(
        product_id=1,
        warehouse_id=1,
        quantity=100,
        reserved_quantity=10,
        location_code="A-01-01",
    )
    assert inventory.quantity == 100
    assert inventory.reserved_quantity == 10
    assert inventory.available_quantity == 90
    assert inventory.location_code == "A-01-01"