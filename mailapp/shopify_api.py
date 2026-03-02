"""Shopify API helpers (ported from shopify_mail.py)."""

import os
import requests

_SHOPIFY_GQL_QUERY = """
query SearchVariants($q: String!, $n: Int!) {
  productVariants(first: $n, query: $q) {
    edges {
      node {
        sku
        price
        image {
          url
        }
        product {
          title
          onlineStoreUrl
          featuredImage {
            url
          }
        }
      }
    }
  }
}
"""

_STOREFRONT_TITLE_QUERY = """
query SearchProductsByTitle($first: Int!, $q: String!) {
  products(first: $first, query: $q) {
    edges {
      node {
        title
        handle
        onlineStoreUrl
        featuredImage { url }
        variants(first: 1) {
          edges {
            node {
              sku
              price { amount currencyCode }
            }
          }
        }
      }
    }
  }
}
"""

_STOREFRONT_RANKING_QUERY = """
query GetBestSellingProducts($first: Int!) {
  products(first: $first, sortKey: BEST_SELLING) {
    edges {
      node {
        title
        handle
        onlineStoreUrl
        featuredImage { url }
        variants(first: 1) {
          edges {
            node {
              sku
              price { amount currencyCode }
            }
          }
        }
      }
    }
  }
}
"""


def _split_terms(q: str) -> list:
    if not q:
        return []
    q = q.strip()
    q = q.replace("、", " ").replace(",", " ").replace("|", " ")
    parts = [p.strip() for p in q.split()]
    return [p for p in parts if p]


def _esc_term(t: str) -> str:
    return (t or "").replace('"', '\\"')


def _build_title_query(q: str) -> str:
    terms = _split_terms(q)
    if not terms:
        return ""
    clauses = []
    for t in terms:
        e = _esc_term(t)
        clauses.append(f'(title:*{e}* OR title:"{e}" OR tag:"{e}" OR {e})')
    return " OR ".join(clauses)


def _build_tag_query(q: str) -> str:
    terms = _split_terms(q)
    if not terms:
        return ""
    clauses = [f'tag:"{_esc_term(t)}"' for t in terms]
    return " OR ".join(clauses)


def _node_to_candidate(node: dict, shop_domain: str) -> dict:
    variants_edges = node.get("variants", {}).get("edges", [])
    variant = variants_edges[0]["node"] if variants_edges else {}

    price_obj = variant.get("price") or {}
    price_raw = price_obj.get("amount", "")
    price = ""
    if price_raw:
        try:
            price = str(int(float(price_raw)))
        except Exception:
            price = price_raw

    src = (node.get("featuredImage") or {}).get("url", "")
    href = node.get("onlineStoreUrl") or ""
    if not href and node.get("handle"):
        href = f"https://{shop_domain}/products/{node['handle']}"

    return {
        "name": node.get("title", ""),
        "price": price,
        "href": href,
        "src": src,
        "itemCode": variant.get("sku", ""),
    }


def _normalize_shopify_variant(node: dict) -> dict:
    product = node.get("product") or {}

    name_parts = [product.get("title", "")]
    variant_title = node.get("title", "")
    if variant_title and variant_title != "Default Title":
        name_parts.append(variant_title)
    name = " / ".join(filter(None, name_parts))

    price = node.get("price", "")
    href = product.get("onlineStoreUrl") or ""

    src = ""
    featured = product.get("featuredImage")
    if featured:
        src = featured.get("url", "")
    if not src:
        variant_img = node.get("image")
        if variant_img:
            src = variant_img.get("url", "")

    item_code = node.get("sku", "")
    return {"name": name, "price": price, "href": href, "src": src, "itemCode": item_code}


def shopify_product_search(item_code: str, hits: int = 12) -> list:
    shop_domain = os.environ.get("SHOPIFY_SHOP_DOMAIN", "").strip()
    api_version = os.environ.get("SHOPIFY_API_VERSION", "2026-01").strip()
    access_token = os.environ.get("SHOPIFY_ADMIN_ACCESS_TOKEN", "").strip()

    if not shop_domain or not access_token:
        return []

    url = f"https://{shop_domain}/admin/api/{api_version}/graphql.json"
    headers = {
        "X-Shopify-Access-Token": access_token,
        "Content-Type": "application/json",
    }

    for prefix in ("sku", "barcode", "title"):
        search_q = f"{prefix}:{item_code}"
        payload = {
            "query": _SHOPIFY_GQL_QUERY,
            "variables": {"q": search_q, "n": max(1, min(30, int(hits)))},
        }
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=12)
            r.raise_for_status()
            data = r.json()
            if data.get("errors"):
                return []
            edges = (
                (data.get("data") or {})
                .get("productVariants", {})
                .get("edges", [])
            )
            if edges:
                return [_normalize_shopify_variant(e["node"]) for e in edges]
        except Exception:
            return []

    return []


def shopify_title_search(title_query: str, hits: int = 12) -> list:
    shop_domain = os.environ.get("SHOPIFY_SHOP_DOMAIN", "").strip()
    api_version = os.environ.get("SHOPIFY_API_VERSION", "2026-01").strip()
    storefront_token = os.environ.get("SHOPIFY_STOREFRONT_ACCESS_TOKEN", "").strip()

    if not shop_domain or not storefront_token:
        return []

    url = f"https://{shop_domain}/api/{api_version}/graphql.json"
    headers = {
        "X-Shopify-Storefront-Access-Token": storefront_token,
        "Content-Type": "application/json",
    }

    q = _build_title_query(title_query)
    payload = {
        "query": _STOREFRONT_TITLE_QUERY,
        "variables": {"first": max(1, min(30, int(hits))), "q": q},
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=12)
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            return []
        edges = (
            (data.get("data") or {})
            .get("products", {})
            .get("edges", [])
        )
        return [_node_to_candidate(e["node"], shop_domain) for e in edges]
    except Exception:
        return []


def shopify_tag_search(tag_query: str, hits: int = 12) -> list:
    shop_domain = os.environ.get("SHOPIFY_SHOP_DOMAIN", "").strip()
    api_version = os.environ.get("SHOPIFY_API_VERSION", "2026-01").strip()
    storefront_token = os.environ.get("SHOPIFY_STOREFRONT_ACCESS_TOKEN", "").strip()

    if not shop_domain or not storefront_token:
        return []

    url = f"https://{shop_domain}/api/{api_version}/graphql.json"
    headers = {
        "X-Shopify-Storefront-Access-Token": storefront_token,
        "Content-Type": "application/json",
    }

    q = _build_tag_query(tag_query)
    if not q:
        return []

    payload = {
        "query": _STOREFRONT_TITLE_QUERY,
        "variables": {"first": max(1, min(30, int(hits))), "q": q},
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=12)
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            return []
        edges = (
            (data.get("data") or {})
            .get("products", {})
            .get("edges", [])
        )
        return [_node_to_candidate(e["node"], shop_domain) for e in edges]
    except Exception:
        return []


def shopify_sku_search(sku_query: str, hits: int = 12) -> list:
    shop_domain = os.environ.get("SHOPIFY_SHOP_DOMAIN", "").strip()
    api_version = os.environ.get("SHOPIFY_API_VERSION", "2026-01").strip()
    storefront_token = os.environ.get("SHOPIFY_STOREFRONT_ACCESS_TOKEN", "").strip()

    if not shop_domain or not storefront_token:
        return []

    url = f"https://{shop_domain}/api/{api_version}/graphql.json"
    headers = {
        "X-Shopify-Storefront-Access-Token": storefront_token,
        "Content-Type": "application/json",
    }

    q_esc = sku_query.replace('"', '\\"')
    search_q = f'sku:"{q_esc}"'
    payload = {
        "query": _STOREFRONT_TITLE_QUERY,
        "variables": {"first": max(1, min(30, int(hits))), "q": search_q},
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=12)
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            return []
        edges = (
            (data.get("data") or {})
            .get("products", {})
            .get("edges", [])
        )
        return [_node_to_candidate(e["node"], shop_domain) for e in edges]
    except Exception:
        return []


def shopify_ranking_search(hits: int = 20) -> list:
    shop_domain = os.environ.get("SHOPIFY_SHOP_DOMAIN", "").strip()
    api_version = os.environ.get("SHOPIFY_API_VERSION", "2026-01").strip()
    storefront_token = os.environ.get("SHOPIFY_STOREFRONT_ACCESS_TOKEN", "").strip()

    if not shop_domain or not storefront_token:
        return []

    url = f"https://{shop_domain}/api/{api_version}/graphql.json"
    headers = {
        "X-Shopify-Storefront-Access-Token": storefront_token,
        "Content-Type": "application/json",
    }

    payload = {
        "query": _STOREFRONT_RANKING_QUERY,
        "variables": {"first": max(1, min(50, int(hits)))},
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=15)
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            return []
        edges = (
            (data.get("data") or {})
            .get("products", {})
            .get("edges", [])
        )
        return [_node_to_candidate(e["node"], shop_domain) for e in edges]
    except Exception:
        return []


def env_status() -> str:
    domain = os.environ.get("SHOPIFY_SHOP_DOMAIN", "").strip()
    sf_token = os.environ.get("SHOPIFY_STOREFRONT_ACCESS_TOKEN", "").strip()
    if domain and sf_token:
        return f"接続先: {domain}\nStorefront API: OK"
    missing = []
    if not domain:
        missing.append("SHOPIFY_SHOP_DOMAIN")
    if not sf_token:
        missing.append("SHOPIFY_STOREFRONT_ACCESS_TOKEN")
    return "ENV未設定: " + ", ".join(missing)
