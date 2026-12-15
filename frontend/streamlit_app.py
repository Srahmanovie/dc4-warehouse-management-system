import streamlit as st
import requests
from typing import Optional
import os
import base64

# Page config
st.set_page_config(
    page_title="DC4 WMS",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 0.75rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        border: 1px solid #e5e7eb;
    }
    .stButton > button {
        border-radius: 0.5rem;
        font-weight: 500;
    }
    .stTextInput > div > div > input {
        border-radius: 0.5rem;
    }
    .stSelectbox > div > div > div {
        border-radius: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# API Configuration
API_URL = os.getenv("API_URL", "http://localhost:8000")

# Session state initialization
if "token" not in st.session_state:
    st.session_state.token = None
if "business" not in st.session_state:
    st.session_state.business = None
if "current_page" not in st.session_state:
    st.session_state.current_page = "Dashboard"

def api_request(method: str, endpoint: str, data: dict = None, files: dict = None, params: dict = None) -> dict:
    """Make API request with authentication."""
    headers = {}
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    url = f"{API_URL}{endpoint}"
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, params=params, timeout=30)
        elif method == "POST":
            if files:
                response = requests.post(url, headers=headers, data=data, files=files, timeout=60)
            else:
                response = requests.post(url, headers=headers, json=data, timeout=30)
        elif method == "PATCH":
            response = requests.patch(url, headers=headers, json=data, timeout=30)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers, timeout=30)
        else:
            raise ValueError(f"Unsupported method: {method}")

        if response.status_code == 401:
            st.session_state.token = None
            st.session_state.business = None
            st.rerun()

        response.raise_for_status()
        return response.json() if response.content else {}
    except requests.exceptions.RequestException as e:
        st.error(f"API Error: {str(e)}")
        return None

def login_page():
    """Login page."""
    st.markdown('<div class="main-header">📦 DC4 WMS</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Warehouse & Product Database Management System</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            st.subheader("Sign In")
            email = st.text_input("Email", placeholder="admin@dc4.com")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            submit = st.form_submit_button("Sign In", use_container_width=True, type="primary")

            if submit:
                # For demo, use a simple token - in production, implement proper auth
                if email and password:
                    # Try to get businesses and use first one
                    try:
                        response = requests.post(
                            f"{API_URL}/businesses",
                            json={"name": "Demo Business", "code": "DEMO"},
                            timeout=10
                        )
                        if response.status_code in [200, 201]:
                            business = response.json()
                            st.session_state.business = business
                            st.session_state.token = "demo-token"
                            st.success("Logged in successfully!")
                            st.rerun()
                    except:
                        pass

                    # Fallback: try to list businesses
                    try:
                        response = requests.get(f"{API_URL}/businesses", timeout=10)
                        if response.status_code == 200:
                            businesses = response.json()
                            if businesses:
                                st.session_state.business = businesses[0]
                                st.session_state.token = "demo-token"
                                st.success("Logged in successfully!")
                                st.rerun()
                    except:
                        pass

                    st.error("Could not connect to API. Please ensure the backend is running.")

def sidebar():
    """Sidebar navigation."""
    with st.sidebar:
        st.markdown("### 📦 DC4 WMS")

        if st.session_state.business:
            st.markdown(f"**Business:** {st.session_state.business['name']}")
            st.markdown(f"**Code:** {st.session_state.business['code']}")
            st.divider()

        pages = [
            ("🏠", "Dashboard"),
            ("📦", "Products"),
            ("🔧", "Variations"),
            ("🖼️", "Image Search"),
            ("📥", "Import/Export"),
            ("📁", "Categories"),
            ("🏭", "Sources"),
            ("📋", "Product Types"),
            ("🏪", "Warehouses"),
            ("📊", "Inventory"),
            ("⚙️", "Settings"),
        ]

        for icon, page in pages:
            if st.button(f"{icon} {page}", key=f"nav_{page}", use_container_width=True,
                         type="primary" if st.session_state.current_page == page else "secondary"):
                st.session_state.current_page = page
                st.rerun()

        st.divider()

        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.token = None
            st.session_state.business = None
            st.session_state.current_page = "Dashboard"
            st.rerun()

def dashboard_page():
    """Dashboard page with key metrics."""
    st.markdown('<div class="main-header">🏠 Dashboard</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        st.warning("Please select a business to view dashboard.")
        return

    business_id = st.session_state.business["id"]

    # Fetch metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        products = api_request("GET", f"/products", params={"business_id": business_id, "page_size": 1})
        total_products = products.get("total", 0) if products else 0
        st.metric("Total Products", total_products)

    with col2:
        inventory = api_request("GET", f"/inventory/summary", params={"business_id": business_id})
        total_qty = inventory.get("total_quantity", 0) if inventory else 0
        st.metric("Total Inventory", f"{total_qty:,}")

    with col3:
        low_stock = inventory.get("low_stock", 0) if inventory else 0
        st.metric("Low Stock Items", low_stock, delta=f"-{low_stock}" if low_stock > 0 else "0", delta_color="inverse")

    with col4:
        out_of_stock = inventory.get("out_of_stock", 0) if inventory else 0
        st.metric("Out of Stock", out_of_stock, delta=f"-{out_of_stock}" if out_of_stock > 0 else "0", delta_color="inverse")

    st.divider()

    # Recent products
    st.subheader("Recent Products")
    products = api_request("GET", "/products", params={"business_id": business_id, "page_size": 10, "sort_by": "created_at", "sort_order": "desc"})

    if products and products.get("items"):
        df_data = []
        for p in products["items"]:
            df_data.append({
                "SKU": p["sku"],
                "Name": p["name"][:50] + "..." if len(p["name"]) > 50 else p["name"],
                "Category": p.get("category_name", "—"),
                "Source": p.get("source_name", "—"),
                "Price": f"${p['sale_price']:.2f}" if p.get("sale_price") else "—",
                "Status": p["status"].capitalize(),
            })

        import pandas as pd
        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No products found. Add your first product!")

def products_page():
    """Products management page."""
    st.markdown('<div class="main-header">📦 Products</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        st.warning("Please select a business.")
        return

    business_id = st.session_state.business["id"]

    # Search and filters
    with st.expander("🔍 Search & Filters", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            search_query = st.text_input("Search", placeholder="SKU, name, description...")
        with col2:
            status_filter = st.selectbox("Status", ["All", "active", "discontinued", "draft"])
        with col3:
            # Fetch categories for filter
            categories = api_request("GET", "/categories", params={"business_id": business_id})
            cat_options = ["All"] + [c["name"] for c in categories] if categories else ["All"]
            category_filter = st.selectbox("Category", cat_options)
        with col4:
            page_size = st.selectbox("Page Size", [10, 20, 50, 100], index=1)

        col1, col2 = st.columns(2)
        with col1:
            min_price = st.number_input("Min Price", min_value=0.0, step=0.01, value=0.0)
        with col2:
            max_price = st.number_input("Max Price", min_value=0.0, step=0.01, value=0.0)

    # Pagination
    if "products_page" not in st.session_state:
        st.session_state.products_page = 1

    # Build params
    params = {
        "business_id": business_id,
        "page": st.session_state.products_page,
        "page_size": page_size,
        "sort_by": "created_at",
        "sort_order": "desc",
    }
    if search_query:
        params["q"] = search_query
    if status_filter != "All":
        params["status"] = status_filter
    if category_filter != "All" and categories:
        cat = next((c for c in categories if c["name"] == category_filter), None)
        if cat:
            params["category_id"] = cat["id"]
    if min_price > 0:
        params["min_price"] = min_price
    if max_price > 0:
        params["max_price"] = max_price

    # Fetch products
    products = api_request("GET", "/products", params=params)

    if products:
        total = products.get("total", 0)
        total_pages = products.get("total_pages", 1)
        items = products.get("items", [])

        st.caption(f"Showing {len(items)} of {total} products (Page {st.session_state.products_page} of {total_pages})")

        # Display products as cards
        if items:
            cols = st.columns(3)
            for idx, product in enumerate(items):
                with cols[idx % 3]:
                    with st.container(border=True):
                        # Product image placeholder
                        if product.get("primary_image"):
                            st.image(f"{API_URL}{product['primary_image']}", use_container_width=True)
                        else:
                            st.image("https://via.placeholder.com/300x200?text=No+Image", use_container_width=True)

                        st.markdown(f"**{product['sku']}**")
                        st.markdown(product['name'][:80] + ("..." if len(product['name']) > 80 else ""))

                        col1, col2 = st.columns(2)
                        with col1:
                            st.caption(f"Category: {product.get('category_name', '—')}")
                        with col2:
                            st.caption(f"Source: {product.get('source_name', '—')}")

                        if product.get('sale_price'):
                            st.markdown(f"**${product['sale_price']:.2f}** {product.get('currency', 'USD')}")

                        status_color = {"active": "🟢", "discontinued": "🔴", "draft": "🟡"}.get(product['status'], "⚪")
                        st.caption(f"{status_color} {product['status'].capitalize()}")

                        if st.button("View/Edit", key=f"edit_{product['id']}", use_container_width=True):
                            st.session_state.selected_product = product
                            st.session_state.show_product_modal = True
                            st.rerun()
        else:
            st.info("No products found matching your criteria.")

        # Pagination controls
        if total_pages > 1:
            col1, col2, col3 = st.columns([1, 2, 1])
            with col1:
                if st.button("← Previous", disabled=st.session_state.products_page <= 1):
                    st.session_state.products_page -= 1
                    st.rerun()
            with col2:
                st.markdown(f"<div style='text-align: center; padding-top: 0.5rem;'>Page {st.session_state.products_page} of {total_pages}</div>", unsafe_allow_html=True)
            with col3:
                if st.button("Next →", disabled=st.session_state.products_page >= total_pages):
                    st.session_state.products_page += 1
                    st.rerun()

    # Add product button
    st.divider()
    if st.button("➕ Add New Product", use_container_width=True, type="primary"):
        st.session_state.show_product_modal = True
        st.session_state.selected_product = None
        st.rerun()

    # Product modal
    if st.session_state.get("show_product_modal"):
        product_modal()

def product_modal():
    """Product create/edit modal."""
    product = st.session_state.get("selected_product")
    is_edit = product is not None

    with st.form("product_form", clear_on_submit=False):
        st.subheader("Edit Product" if is_edit else "Add New Product")

        col1, col2 = st.columns(2)
        with col1:
            sku = st.text_input("SKU *", value=product["sku"] if is_edit else "", disabled=is_edit)
            name = st.text_input("Name *", value=product["name"] if is_edit else "")
            category = st.text_input("Category", value=product.get("category_name", "") if is_edit else "")
            source = st.text_input("Source", value=product.get("source_name", "") if is_edit else "")
            product_type = st.text_input("Type", value=product.get("type_name", "") if is_edit else "")
        with col2:
            barcode = st.text_input("Barcode", value=product.get("barcode", "") if is_edit else "")
            brand = st.text_input("Brand", value=product.get("brand", "") if is_edit else "")
            unit = st.text_input("Unit of Measure", value=product.get("unit_of_measure", "") if is_edit else "")
            weight = st.number_input("Weight", value=float(product.get("weight", 0)) if is_edit and product.get("weight") else 0.0, step=0.001)
            status = st.selectbox("Status", ["active", "discontinued", "draft"], index=["active", "discontinued", "draft"].index(product["status"]) if is_edit else 0)

        description = st.text_area("Description", value=product.get("description", "") if is_edit else "", height=100)

        col1, col2, col3 = st.columns(3)
        with col1:
            cost_price = st.number_input("Cost Price", value=float(product.get("cost_price", 0)) if is_edit and product.get("cost_price") else 0.0, step=0.01)
        with col2:
            sale_price = st.number_input("Sale Price", value=float(product.get("sale_price", 0)) if is_edit and product.get("sale_price") else 0.0, step=0.01)
        with col3:
            currency = st.text_input("Currency", value=product.get("currency", "USD") if is_edit else "USD", max_chars=3)

        tags = st.text_input("Tags (comma-separated)", value=", ".join(product.get("tags", [])) if is_edit and product.get("tags") else "")

        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button("Save Product", type="primary", use_container_width=True)
        with col2:
            if st.form_submit_button("Cancel", use_container_width=True):
                st.session_state.show_product_modal = False
                st.session_state.selected_product = None
                st.rerun()

        if submitted:
            if not sku or not name:
                st.error("SKU and Name are required")
            else:
                data = {
                    "sku": sku,
                    "name": name,
                    "description": description,
                    "barcode": barcode,
                    "brand": brand,
                    "unit_of_measure": unit,
                    "weight": weight if weight > 0 else None,
                    "cost_price": cost_price if cost_price > 0 else None,
                    "sale_price": sale_price if sale_price > 0 else None,
                    "currency": currency,
                    "status": status,
                    "tags": [t.strip() for t in tags.split(",")] if tags else [],
                }

                if is_edit:
                    result = api_request("PATCH", f"/products/{product['id']}", data=data)
                else:
                    data["business_id"] = st.session_state.business["id"]
                    result = api_request("POST", "/products", data=data)

                if result:
                    st.success("Product saved successfully!")
                    st.session_state.show_product_modal = False
                    st.session_state.selected_product = None
                    st.rerun()

def variations_page():
    """Product variations page."""
    st.markdown('<div class="main-header">🔧 Variations</div>', unsafe_allow_html=True)
    st.info("Variations management - select a product to manage its variations")

    if not st.session_state.business:
        return

    business_id = st.session_state.business["id"]

    # Product selector
    products = api_request("GET", "/products", params={"business_id": business_id, "page_size": 1000})
    if products and products.get("items"):
        product_options = {f"{p['sku']} - {p['name']}": p["id"] for p in products["items"]}
        selected = st.selectbox("Select Product", [""] + list(product_options.keys()))

        if selected:
            product_id = product_options[selected]
            variations = api_request("GET", f"/products/{product_id}/variations")

            if variations:
                st.subheader(f"Variations for {selected}")

                # Add variation button
                if st.button("➕ Add Variation"):
                    st.session_state.show_variation_modal = True
                    st.session_state.selected_variation_product = product_id
                    st.rerun()

                # Display variations
                for var in variations:
                    with st.container(border=True):
                        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                        with col1:
                            st.markdown(f"**{var['sku']}**")
                        with col2:
                            st.markdown(var.get("name", "—"))
                        with col3:
                            attrs = var.get("attributes", {})
                            st.caption(", ".join(f"{k}: {v}" for k, v in attrs.items()))
                        with col4:
                            if st.button("Edit", key=f"edit_var_{var['id']}"):
                                st.session_state.show_variation_modal = True
                                st.session_state.selected_variation = var
                                st.rerun()

    if st.session_state.get("show_variation_modal"):
        variation_modal()

def variation_modal():
    """Variation create/edit modal."""
    variation = st.session_state.get("selected_variation")
    product_id = st.session_state.get("selected_variation_product")
    is_edit = variation is not None

    with st.form("variation_form"):
        st.subheader("Edit Variation" if is_edit else "Add New Variation")

        sku = st.text_input("SKU *", value=variation["sku"] if is_edit else "", disabled=is_edit)
        name = st.text_input("Name", value=variation.get("name", "") if is_edit else "")

        st.markdown("**Attributes (JSON)**")
        attrs_default = variation.get("attributes", {}) if is_edit else {"color": "", "size": ""}
        attrs_str = st.text_area("Attributes", value=str(attrs_default).replace("'", '"'), height=100)

        col1, col2, col3 = st.columns(3)
        with col1:
            barcode = st.text_input("Barcode", value=variation.get("barcode", "") if is_edit else "")
        with col2:
            cost_price = st.number_input("Cost Price", value=float(variation.get("cost_price", 0)) if is_edit and variation.get("cost_price") else 0.0, step=0.01)
        with col3:
            sale_price = st.number_input("Sale Price", value=float(variation.get("sale_price", 0)) if is_edit and variation.get("sale_price") else 0.0, step=0.01)

        status = st.selectbox("Status", ["active", "discontinued", "draft"], index=["active", "discontinued", "draft"].index(variation["status"]) if is_edit else 0)

        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button("Save", type="primary", use_container_width=True)
        with col2:
            if st.form_submit_button("Cancel", use_container_width=True):
                st.session_state.show_variation_modal = False
                st.session_state.selected_variation = None
                st.session_state.selected_variation_product = None
                st.rerun()

        if submitted:
            try:
                import json
                attrs = json.loads(attrs_str)
            except:
                st.error("Invalid JSON for attributes")
                return

            data = {
                "sku": sku,
                "name": name,
                "attributes": attrs,
                "barcode": barcode,
                "cost_price": cost_price if cost_price > 0 else None,
                "sale_price": sale_price if sale_price > 0 else None,
                "status": status,
            }

            if is_edit:
                result = api_request("PATCH", f"/products/variations/{variation['id']}", data=data)
            else:
                data["product_id"] = product_id
                result = api_request("POST", f"/products/{product_id}/variations", data=data)

            if result:
                st.success("Variation saved!")
                st.session_state.show_variation_modal = False
                st.session_state.selected_variation = None
                st.session_state.selected_variation_product = None
                st.rerun()

def image_search_page():
    """Image search page."""
    st.markdown('<div class="main-header">🖼️ Image Search</div>', unsafe_allow_html=True)
    st.markdown("Upload a product image to find visually similar products in your catalog.")

    if not st.session_state.business:
        st.warning("Please select a business.")
        return

    business_id = st.session_state.business["id"]

    # Upload section
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Upload Image")
        uploaded_file = st.file_uploader("Choose an image", type=["jpg", "jpeg", "png", "webp"])

        threshold = st.slider("Similarity Threshold", 0.0, 1.0, 0.7, 0.05)
        limit = st.slider("Max Results", 1, 50, 10)

        if uploaded_file and st.button("🔍 Search Similar Products", use_container_width=True, type="primary"):
            with st.spinner("Analyzing image and searching..."):
                files = {"image": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                data = {"threshold": threshold, "limit": limit}

                response = requests.post(
                    f"{API_URL}/search/image",
                    headers={"Authorization": f"Bearer {st.session_state.token}"} if st.session_state.token else {},
                    files=files,
                    data=data,
                    timeout=60
                )

                if response.status_code == 200:
                    st.session_state.search_results = response.json()
                else:
                    st.error(f"Search failed: {response.text}")

    with col2:
        st.subheader("Results")
        if "search_results" in st.session_state and st.session_state.search_results.get("items"):
            results = st.session_state.search_results["items"]
            for item in results:
                with st.container(border=True):
                    col_img, col_info = st.columns([1, 3])
                    with col_img:
                        if item.get("primary_image"):
                            st.image(f"{API_URL}{item['primary_image']}", width=120)
                        else:
                            st.image("https://via.placeholder.com/120x120?text=No+Image", width=120)
                    with col_info:
                        st.markdown(f"**{item['sku']}** - {item['name']}")
                        st.caption(f"Category: {item.get('category_name', '—')} | Source: {item.get('source_name', '—')}")
                        if item.get('sale_price'):
                            st.markdown(f"**${item['sale_price']:.2f}**")
                        if item.get('similarity_score'):
                            st.progress(item['similarity_score'])
                            st.caption(f"Similarity: {item['similarity_score']:.1%}")
        else:
            st.info("Upload an image and click search to find similar products.")

def import_export_page():
    """Import/Export page."""
    st.markdown('<div class="main-header">📥 Import / Export</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        st.warning("Please select a business.")
        return

    business_id = st.session_state.business["id"]

    tab1, tab2 = st.tabs(["📥 Import", "📤 Export"])

    with tab1:
        st.subheader("Import Data")

        entity_type = st.selectbox(
            "Entity Type",
            ["Products", "Variations", "Categories", "Sources", "Product Types", "Warehouses", "Inventory"],
            format_func=lambda x: x
        )

        entity_map = {
            "Products": "products",
            "Variations": "variations",
            "Categories": "categories",
            "Sources": "sources",
            "Product Types": "product_types",
            "Warehouses": "warehouses",
            "Inventory": "inventory",
        }

        # Template download
        if st.button("📥 Download Template"):
            response = requests.get(
                f"{API_URL}/import-export/template/{entity_map[entity_type]}",
                headers={"Authorization": f"Bearer {st.session_state.token}"} if st.session_state.token else {}
            )
            if response.status_code == 200:
                template = response.json()
                st.download_button(
                    "Download Template",
                    data=base64.b64decode(template["content"]),
                    file_name=template["filename"],
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        uploaded_file = st.file_uploader("Upload Excel/CSV", type=["xlsx", "xls", "csv"])

        col1, col2 = st.columns(2)
        with col1:
            update_existing = st.checkbox("Update existing records")
        with col2:
            skip_header = st.checkbox("Skip header row", value=True)

        if uploaded_file and st.button("🚀 Import", type="primary", use_container_width=True):
            import base64
            file_content = base64.b64encode(uploaded_file.getvalue()).decode()

            data = {
                "entity_type": entity_map[entity_type],
                "business_id": business_id,
                "file_content": file_content,
                "filename": uploaded_file.name,
                "update_existing": update_existing,
                "skip_header": skip_header,
            }

            with st.spinner("Importing..."):
                result = api_request("POST", "/import-export/import", data=data)

                if result:
                    if result["success"]:
                        st.success(f"Imported: {result['imported_count']}, Updated: {result['updated_count']}")
                    else:
                        st.error(f"Import failed with {result['error_count']} errors")

                    if result.get("errors"):
                        with st.expander("View Errors"):
                            for err in result["errors"][:50]:
                                st.error(f"Row {err['row']}: {err['message']}")

    with tab2:
        st.subheader("Export Data")

        export_entity = st.selectbox(
            "Entity to Export",
            ["Products", "Variations", "Categories", "Sources", "Product Types", "Warehouses", "Inventory"],
            key="export_entity"
        )

        format_type = st.radio("Format", ["Excel (.xlsx)", "CSV (.csv)"], horizontal=True)

        if st.button("📤 Export", type="primary", use_container_width=True):
            data = {
                "entity_type": entity_map[export_entity],
                "business_id": business_id,
                "format": "xlsx" if "Excel" in format_type else "csv",
            }

            with st.spinner("Exporting..."):
                result = api_request("POST", "/import-export/export", data=data)

                if result and result["success"]:
                    file_content = base64.b64decode(result["file_content"])
                    st.download_button(
                        "Download Export",
                        data=file_content,
                        file_name=result["filename"],
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if "Excel" in format_type else "text/csv"
                    )
                    st.success(f"Exported {result['record_count']} records")

def categories_page():
    """Categories management."""
    st.markdown('<div class="main-header">📁 Categories</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        return

    business_id = st.session_state.business["id"]

    # Fetch categories
    categories = api_request("GET", "/categories/tree", params={"business_id": business_id})

    if categories:
        def render_category(cat, level=0):
            indent = "  " * level
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.markdown(f"{indent}📁 **{cat['name']}** (`{cat.get('code', '—')}`)")
            with col2:
                st.caption(f"Level: {cat['level']} | Products: {len(cat.get('products', []))}")
            with col3:
                if st.button("✏️", key=f"edit_cat_{cat['id']}", help="Edit"):
                    st.session_state.edit_category = cat
                    st.rerun()
                if st.button("🗑️", key=f"del_cat_{cat['id']}", help="Delete"):
                    if api_request("DELETE", f"/categories/{cat['id']}", params={"business_id": business_id}):
                        st.success("Deleted!")
                        st.rerun()

            for child in cat.get("children", []):
                render_category(child, level + 1)

        for cat in categories:
            render_category(cat)

    st.divider()

    # Add/Edit category form
    if st.session_state.get("edit_category") or st.button("➕ Add Category", type="primary"):
        cat = st.session_state.get("edit_category")
        is_edit = cat is not None

        with st.form("category_form"):
            st.subheader("Edit Category" if is_edit else "Add Category")

            name = st.text_input("Name *", value=cat["name"] if is_edit else "")
            code = st.text_input("Code", value=cat.get("code", "") if is_edit else "")
            description = st.text_area("Description", value=cat.get("description", "") if is_edit else "")

            # Parent selector
            parent_options = ["None"] + [f"{c['name']} ({c.get('code', '')})" for c in (categories or []) if c['id'] != (cat['id'] if is_edit else -1)]
            parent_idx = 0
            if is_edit and cat.get("parent_id"):
                for i, c in enumerate(categories or []):
                    if c['id'] == cat['parent_id']:
                        parent_idx = i + 1
                        break

            parent = st.selectbox("Parent Category", parent_options, index=parent_idx)

            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("Save", type="primary", use_container_width=True)
            with col2:
                if st.form_submit_button("Cancel", use_container_width=True):
                    st.session_state.edit_category = None
                    st.rerun()

            if submitted:
                data = {"name": name, "code": code or None, "description": description or None}
                parent_id = None
                if parent != "None":
                    # Extract ID from parent selection - simplified
                    pass

                if is_edit:
                    result = api_request("PATCH", f"/categories/{cat['id']}", data=data, params={"business_id": business_id})
                else:
                    data["business_id"] = business_id
                    result = api_request("POST", "/categories", data=data)

                if result:
                    st.success("Saved!")
                    st.session_state.edit_category = None
                    st.rerun()

def sources_page():
    """Sources management."""
    st.markdown('<div class="main-header">🏭 Sources</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        return

    business_id = st.session_state.business["id"]

    sources = api_request("GET", "/sources", params={"business_id": business_id})

    if sources:
        for src in sources:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.markdown(f"**{src['name']}** (`{src.get('code', '—')}`)")
                with col2:
                    if src.get("contact_info"):
                        st.caption(f"Contact: {src['contact_info'].get('email', '—')}")
                with col3:
                    if st.button("✏️", key=f"edit_src_{src['id']}"):
                        st.session_state.edit_source = src
                        st.rerun()
                    if st.button("🗑️", key=f"del_src_{src['id']}"):
                        if api_request("DELETE", f"/sources/{src['id']}", params={"business_id": business_id}):
                            st.success("Deleted!")
                            st.rerun()

    st.divider()

    if st.session_state.get("edit_source") or st.button("➕ Add Source", type="primary"):
        src = st.session_state.get("edit_source")
        is_edit = src is not None

        with st.form("source_form"):
            st.subheader("Edit Source" if is_edit else "Add Source")

            name = st.text_input("Name *", value=src["name"] if is_edit else "")
            code = st.text_input("Code", value=src.get("code", "") if is_edit else "")
            email = st.text_input("Email", value=src.get("contact_info", {}).get("email", "") if is_edit else "")
            phone = st.text_input("Phone", value=src.get("contact_info", {}).get("phone", "") if is_edit else "")

            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("Save", type="primary", use_container_width=True)
            with col2:
                if st.form_submit_button("Cancel", use_container_width=True):
                    st.session_state.edit_source = None
                    st.rerun()

            if submitted:
                data = {
                    "name": name,
                    "code": code or None,
                    "contact_info": {"email": email, "phone": phone} if email or phone else None,
                }

                if is_edit:
                    result = api_request("PATCH", f"/sources/{src['id']}", data=data, params={"business_id": business_id})
                else:
                    data["business_id"] = business_id
                    result = api_request("POST", "/sources", data=data)

                if result:
                    st.success("Saved!")
                    st.session_state.edit_source = None
                    st.rerun()

def product_types_page():
    """Product types management."""
    st.markdown('<div class="main-header">📋 Product Types</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        return

    business_id = st.session_state.business["id"]

    types = api_request("GET", "/product-types", params={"business_id": business_id})

    if types:
        for pt in types:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.markdown(f"**{pt['name']}** (`{pt.get('code', '—')}`)")
                with col2:
                    if pt.get("attributes"):
                        st.caption(f"Attrs: {len(pt['attributes'])} fields")
                with col3:
                    if st.button("✏️", key=f"edit_type_{pt['id']}"):
                        st.session_state.edit_type = pt
                        st.rerun()
                    if st.button("🗑️", key=f"del_type_{pt['id']}"):
                        if api_request("DELETE", f"/product-types/{pt['id']}", params={"business_id": business_id}):
                            st.success("Deleted!")
                            st.rerun()

    st.divider()

    if st.session_state.get("edit_type") or st.button("➕ Add Product Type", type="primary"):
        pt = st.session_state.get("edit_type")
        is_edit = pt is not None

        with st.form("type_form"):
            st.subheader("Edit Product Type" if is_edit else "Add Product Type")

            name = st.text_input("Name *", value=pt["name"] if is_edit else "")
            code = st.text_input("Code", value=pt.get("code", "") if is_edit else "")
            attributes = st.text_area("Attributes (JSON)", value=str(pt.get("attributes", {})).replace("'", '"') if is_edit else "{}", height=100)

            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("Save", type="primary", use_container_width=True)
            with col2:
                if st.form_submit_button("Cancel", use_container_width=True):
                    st.session_state.edit_type = None
                    st.rerun()

            if submitted:
                try:
                    import json
                    attrs = json.loads(attributes)
                except:
                    st.error("Invalid JSON")
                    return

                data = {"name": name, "code": code or None, "attributes": attrs}

                if is_edit:
                    result = api_request("PATCH", f"/product-types/{pt['id']}", data=data, params={"business_id": business_id})
                else:
                    data["business_id"] = business_id
                    result = api_request("POST", "/product-types", data=data)

                if result:
                    st.success("Saved!")
                    st.session_state.edit_type = None
                    st.rerun()

def warehouses_page():
    """Warehouses management."""
    st.markdown('<div class="main-header">🏪 Warehouses</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        return

    business_id = st.session_state.business["id"]

    warehouses = api_request("GET", "/warehouses", params={"business_id": business_id})

    if warehouses:
        for wh in warehouses:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    default_badge = " ⭐" if wh.get("is_default") else ""
                    st.markdown(f"**{wh['name']}** (`{wh.get('code', '—')}`){default_badge}")
                with col2:
                    st.caption(wh.get("address", "—"))
                with col3:
                    if st.button("✏️", key=f"edit_wh_{wh['id']}"):
                        st.session_state.edit_warehouse = wh
                        st.rerun()
                    if st.button("🗑️", key=f"del_wh_{wh['id']}"):
                        if api_request("DELETE", f"/warehouses/{wh['id']}", params={"business_id": business_id}):
                            st.success("Deleted!")
                            st.rerun()

    st.divider()

    if st.session_state.get("edit_warehouse") or st.button("➕ Add Warehouse", type="primary"):
        wh = st.session_state.get("edit_warehouse")
        is_edit = wh is not None

        with st.form("warehouse_form"):
            st.subheader("Edit Warehouse" if is_edit else "Add Warehouse")

            name = st.text_input("Name *", value=wh["name"] if is_edit else "")
            code = st.text_input("Code", value=wh.get("code", "") if is_edit else "")
            address = st.text_area("Address", value=wh.get("address", "") if is_edit else "")
            is_default = st.checkbox("Default Warehouse", value=wh.get("is_default", False) if is_edit else False)

            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("Save", type="primary", use_container_width=True)
            with col2:
                if st.form_submit_button("Cancel", use_container_width=True):
                    st.session_state.edit_warehouse = None
                    st.rerun()

            if submitted:
                data = {"name": name, "code": code or None, "address": address or None, "is_default": is_default}

                if is_edit:
                    result = api_request("PATCH", f"/warehouses/{wh['id']}", data=data, params={"business_id": business_id})
                else:
                    data["business_id"] = business_id
                    result = api_request("POST", "/warehouses", data=data)

                if result:
                    st.success("Saved!")
                    st.session_state.edit_warehouse = None
                    st.rerun()

def inventory_page():
    """Inventory management."""
    st.markdown('<div class="main-header">📊 Inventory</div>', unsafe_allow_html=True)

    if not st.session_state.business:
        return

    business_id = st.session_state.business["id"]

    # Summary metrics
    summary = api_request("GET", "/inventory/summary", params={"business_id": business_id})

    if summary:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Items", summary.get("total_items", 0))
        with col2:
            st.metric("Total Quantity", f"{summary.get('total_quantity', 0):,}")
        with col3:
            st.metric("Available", f"{summary.get('total_available', 0):,}")
        with col4:
            st.metric("Low Stock", summary.get("low_stock", 0), delta_color="inverse")

    st.divider()

    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        products = api_request("GET", "/products", params={"business_id": business_id, "page_size": 1000})
        product_options = ["All"] + [f"{p['sku']} - {p['name']}" for p in products.get("items", [])] if products else ["All"]
        product_filter = st.selectbox("Filter by Product", product_options)
    with col2:
        warehouses = api_request("GET", "/warehouses", params={"business_id": business_id})
        wh_options = ["All"] + [f"{w['name']} ({w.get('code', '')})" for w in warehouses] if warehouses else ["All"]
        warehouse_filter = st.selectbox("Filter by Warehouse", wh_options)
    with col3:
        low_stock_only = st.checkbox("Low Stock Only")

    # Fetch inventory
    params = {"business_id": business_id, "page_size": 100}
    if product_filter != "All" and products:
        product_id = next((p['id'] for p in products['items'] if f"{p['sku']} - {p['name']}" == product_filter), None)
        if product_id:
            params["product_id"] = product_id
    if warehouse_filter != "All" and warehouses:
        wh_id = next((w['id'] for w in warehouses if f"{w['name']} ({w.get('code', '')})" == warehouse_filter), None)
        if wh_id:
            params["warehouse_id"] = wh_id
    if low_stock_only:
        params["low_stock"] = True

    inventory = api_request("GET", "/inventory", params=params)

    if inventory:
        df_data = []
        for inv in inventory:
            df_data.append({
                "Product": f"{inv['product']['sku']} - {inv['product']['name'][:40]}",
                "Variation": inv.get('variation', {}).get('sku', '—') if inv.get('variation') else '—',
                "Warehouse": inv['warehouse']['name'],
                "Location": inv.get('location_code', '—'),
                "Qty": inv['quantity'],
                "Reserved": inv['reserved_quantity'],
                "Available": inv['available_quantity'],
                "Status": "🔴 Out" if inv['available_quantity'] <= 0 else ("🟡 Low" if inv['available_quantity'] <= 10 else "🟢 OK"),
            })

        import pandas as pd
        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Quick adjust
        st.subheader("Quick Stock Adjustment")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            adj_product = st.selectbox("Product", [""] + [f"{p['sku']} - {p['name']}" for p in products.get("items", [])] if products else [""])
        with col2:
            adj_warehouse = st.selectbox("Warehouse", [""] + [f"{w['name']}" for w in warehouses] if warehouses else [""])
        with col3:
            adj_qty = st.number_input("Quantity Change", value=0, step=1)
        with col4:
            if st.button("Adjust", type="primary"):
                if adj_product and adj_warehouse and adj_qty != 0:
                    product_id = next((p['id'] for p in products['items'] if f"{p['sku']} - {p['name']}" == adj_product), None)
                    wh_id = next((w['id'] for w in warehouses if w['name'] == adj_warehouse), None)
                    if product_id and wh_id:
                        result = api_request("POST", "/inventory/adjust", data={
                            "product_id": product_id,
                            "warehouse_id": wh_id,
                            "quantity_change": adj_qty,
                        })
                        if result:
                            st.success("Inventory adjusted!")
                            st.rerun()

def settings_page():
    """Settings page."""
    st.markdown('<div class="main-header">⚙️ Settings</div>', unsafe_allow_html=True)

    st.subheader("Business Information")
    if st.session_state.business:
        st.json(st.session_state.business)

    st.subheader("API Connection")
    st.code(f"API URL: {API_URL}")
    st.code(f"Authenticated: {'Yes' if st.session_state.token else 'No'}")

    st.subheader("Database")
    st.info("PostgreSQL with pgvector for image embeddings")

    st.subheader("About")
    st.markdown("""
    **DC4 WMS** - Warehouse & Product Database Management System

    Features:
    - Multi-business support (6 businesses)
    - Product catalog with variations
    - Visual similarity search (CLIP embeddings)
    - Full-text search
    - Inventory management
    - CSV/Excel import/export
    - Category/Source/Type management
    """)

# Main app
def main():
    if not st.session_state.token:
        login_page()
        return

    sidebar()

    # Route to current page
    page_map = {
        "Dashboard": dashboard_page,
        "Products": products_page,
        "Variations": variations_page,
        "Image Search": image_search_page,
        "Import/Export": import_export_page,
        "Categories": categories_page,
        "Sources": sources_page,
        "Product Types": product_types_page,
        "Warehouses": warehouses_page,
        "Inventory": inventory_page,
        "Settings": settings_page,
    }

    page_func = page_map.get(st.session_state.current_page, dashboard_page)
    page_func()

if __name__ == "__main__":
    main()