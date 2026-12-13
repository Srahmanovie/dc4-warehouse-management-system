#!/usr/bin/env python
"""Seed database with sample data for 6 businesses."""

import asyncio
import sys
from pathlib import Path
from decimal import Decimal

sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal
from app.models.business import Business
from app.models.category import Category
from app.models.source import Source
from app.models.product_type import ProductType
from app.models.product import Product, ProductVariation
from app.models.warehouse import Warehouse, Inventory


async def seed_data():
    async with AsyncSessionLocal() as db:
        print("Seeding sample data...")

        # Create 6 businesses
        businesses_data = [
            {"name": "TechGear Electronics", "code": "TECH", "description": "Consumer electronics and gadgets"},
            {"name": "FashionForward Apparel", "code": "FASH", "description": "Clothing and fashion accessories"},
            {"name": "HomeEssentials", "code": "HOME", "description": "Home and kitchen products"},
            {"name": "SportZone Athletics", "code": "SPRT", "description": "Sports equipment and athletic wear"},
            {"name": "BeautyGlow Cosmetics", "code": "BEAU", "description": "Beauty and personal care products"},
            {"name": "AutoParts Plus", "code": "AUTO", "description": "Automotive parts and accessories"},
        ]

        businesses = []
        for b_data in businesses_data:
            business = Business(**b_data)
            db.add(business)
            businesses.append(business)

        await db.flush()
        print(f"Created {len(businesses)} businesses")

        # For each business, create categories, sources, types, products, warehouses
        for business in businesses:
            print(f"\nSeeding data for {business.name}...")

            # Categories
            categories_data = [
                {"name": "Electronics", "code": "ELEC", "level": 0},
                {"name": "  Smartphones", "code": "PHON", "parent_code": "ELEC", "level": 1},
                {"name": "  Laptops", "code": "LAPT", "parent_code": "ELEC", "level": 1},
                {"name": "  Accessories", "code": "ACCE", "parent_code": "ELEC", "level": 1},
                {"name": "Clothing", "code": "CLTH", "level": 0},
                {"name": "  Men's Wear", "code": "MENS", "parent_code": "CLTH", "level": 1},
                {"name": "  Women's Wear", "code": "WOMN", "parent_code": "CLTH", "level": 1},
                {"name": "  Accessories", "code": "CLAC", "parent_code": "CLTH", "level": 1},
            ]

            categories = {}
            for cat_data in categories_data:
                name = cat_data["name"].strip()
                code = cat_data["code"]
                parent_code = cat_data.get("parent_code")
                level = cat_data["level"]

                parent_id = None
                if parent_code and parent_code in categories:
                    parent_id = categories[parent_code].id

                cat = Category(
                    business_id=business.id,
                    name=name,
                    code=code,
                    parent_id=parent_id,
                    level=level,
                )
                db.add(cat)
                await db.flush()
                categories[code] = cat

            # Sources
            sources_data = [
                {"name": "Global Supplies Inc", "code": "GSI", "contact_info": {"email": "orders@globalsupplies.com", "phone": "+1-555-0101"}},
                {"name": "Premium Wholesale", "code": "PWH", "contact_info": {"email": "sales@premiumwholesale.com", "phone": "+1-555-0102"}},
                {"name": "Direct Manufacturing", "code": "DMF", "contact_info": {"email": "procurement@directmfg.com", "phone": "+1-555-0103"}},
            ]

            sources = {}
            for src_data in sources_data:
                src = Source(business_id=business.id, **src_data)
                db.add(src)
                await db.flush()
                sources[src_data["code"]] = src

            # Product Types
            types_data = [
                {"name": "Electronics", "code": "ELEC", "attributes": {"warranty_months": 12, "certifications": ["CE", "FCC"]}},
                {"name": "Apparel", "code": "APRL", "attributes": {"sizes": ["XS", "S", "M", "L", "XL"], "materials": ["cotton", "polyester", "wool"]}},
                {"name": "Home Goods", "code": "HOME", "attributes": {"materials": ["plastic", "metal", "wood", "glass"]}},
            ]

            types = {}
            for type_data in types_data:
                pt = ProductType(business_id=business.id, **type_data)
                db.add(pt)
                await db.flush()
                types[type_data["code"]] = pt

            # Warehouses
            warehouses_data = [
                {"name": f"{business.name} - Main Warehouse", "code": f"{business.code}-WH1", "address": "100 Industrial Blvd, City, State", "is_default": True},
                {"name": f"{business.name} - Secondary Warehouse", "code": f"{business.code}-WH2", "address": "200 Commerce Dr, City, State", "is_default": False},
            ]

            warehouses = {}
            for wh_data in warehouses_data:
                wh = Warehouse(business_id=business.id, **wh_data)
                db.add(wh)
                await db.flush()
                warehouses[wh_data["code"]] = wh

            # Products (sample)
            products_data = [
                {
                    "sku": f"{business.code}-PROD001",
                    "name": "Wireless Bluetooth Headphones",
                    "description": "Premium noise-cancelling headphones with 30hr battery",
                    "category_code": "PHON",
                    "source_code": "GSI",
                    "type_code": "ELEC",
                    "brand": "AudioTech",
                    "sale_price": Decimal("149.99"),
                    "cost_price": Decimal("89.99"),
                    "weight": Decimal("0.250"),
                    "attributes": {"color": "black", "connectivity": "bluetooth 5.0", "noise_cancelling": True},
                },
                {
                    "sku": f"{business.code}-PROD002",
                    "name": "USB-C Hub 7-in-1",
                    "description": "Multi-port adapter with HDMI, USB-A, SD card reader",
                    "category_code": "ACCE",
                    "source_code": "PWH",
                    "type_code": "ELEC",
                    "brand": "ConnectPro",
                    "sale_price": Decimal("49.99"),
                    "cost_price": Decimal("24.99"),
                    "weight": Decimal("0.120"),
                    "attributes": {"ports": ["HDMI", "USB-A x3", "USB-C PD", "SD", "microSD"]},
                },
                {
                    "sku": f"{business.code}-PROD003",
                    "name": "Organic Cotton T-Shirt",
                    "description": "Comfortable everyday t-shirt made from 100% organic cotton",
                    "category_code": "MENS",
                    "source_code": "DMF",
                    "type_code": "APRL",
                    "brand": "EcoWear",
                    "sale_price": Decimal("29.99"),
                    "cost_price": Decimal("12.99"),
                    "weight": Decimal("0.180"),
                    "attributes": {"material": "organic cotton", "fit": "regular", "care": "machine wash cold"},
                },
            ]

            for prod_data in products_data:
                cat_id = categories[prod_data.pop("category_code")].id if prod_data["category_code"] in categories else None
                src_id = sources[prod_data.pop("source_code")].id if prod_data["source_code"] in sources else None
                type_id = types[prod_data.pop("type_code")].id if prod_data["type_code"] in types else None

                product = Product(
                    business_id=business.id,
                    category_id=cat_id,
                    source_id=src_id,
                    type_id=type_id,
                    **prod_data,
                )
                db.add(product)
                await db.flush()

                # Add inventory
                for wh in warehouses.values():
                    inv = Inventory(
                        product_id=product.id,
                        warehouse_id=wh.id,
                        quantity=100,
                        location_code=f"{wh.code[:3]}-A-01",
                    )
                    db.add(inv)

                # Add variations for apparel
                if prod_data["type_code"] == "APRL":
                    variations_data = [
                        {"sku": f"{product.sku}-S-BLK", "name": "Small Black", "attributes": {"size": "S", "color": "Black"}},
                        {"sku": f"{product.sku}-M-BLK", "name": "Medium Black", "attributes": {"size": "M", "color": "Black"}},
                        {"sku": f"{product.sku}-L-BLK", "name": "Large Black", "attributes": {"size": "L", "color": "Black"}},
                        {"sku": f"{product.sku}-S-WHT", "name": "Small White", "attributes": {"size": "S", "color": "White"}},
                        {"sku": f"{product.sku}-M-WHT", "name": "Medium White", "attributes": {"size": "M", "color": "White"}},
                    ]
                    for var_data in variations_data:
                        var_data["product_id"] = product.id
                        var_data["sale_price"] = product.sale_price
                        var_data["cost_price"] = product.cost_price
                        var_data["weight"] = product.weight
                        variation = ProductVariation(**var_data)
                        db.add(variation)
                        await db.flush()

                        for wh in warehouses.values():
                            inv = Inventory(
                                product_id=product.id,
                                variation_id=variation.id,
                                warehouse_id=wh.id,
                                quantity=50,
                                location_code=f"{wh.code[:3]}-B-01",
                            )
                            db.add(inv)

            print(f"  Created {len(products_data)} products with variations and inventory")

        await db.commit()
        print("\n✅ Seed data created successfully!")


if __name__ == "__main__":
    asyncio.run(seed_data())