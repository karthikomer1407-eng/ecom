import json
import threading
import time

from flask import Blueprint, Response, jsonify, request
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Category, Product
from app.routes.auth import token_required

product_bp = Blueprint("products", __name__, url_prefix="/api/products")

_CACHE_TTL_SECONDS = 30.0
_cache_lock = threading.Lock()
_products_list_cache: dict[str, tuple[float, str]] = {}
_product_detail_cache: dict[int, tuple[float, str]] = {}


def invalidate_products_cache():
    """Clear cached product list and detail payloads after catalog or stock mutations."""
    with _cache_lock:
        _products_list_cache.clear()
        _product_detail_cache.clear()


def _serialize_product(product):
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "sale_price": product.sale_price,
        "stock": product.stock,
        "image": product.image,
        "is_featured": product.is_featured,
        "category": {
            "id": product.category.id if product.category else None,
            "name": product.category.name if product.category else "",
        },
    }


def _json_response(payload_str, is_private):
    response = Response(payload_str, status=200, mimetype="application/json")
    if is_private:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    else:
        response.headers["Cache-Control"] = "public, max-age=15, stale-while-revalidate=60"
    return response


# GET ALL PRODUCTS (Public)
@product_bp.route("/", methods=["GET"])
def get_products():
    sort = request.args.get("sort", "newest")
    is_private = bool(
        request.headers.get("Authorization") or request.args.get("fresh") == "1"
    )
    now = time.monotonic()

    if not is_private:
        with _cache_lock:
            cached = _products_list_cache.get(sort)
            if cached and cached[0] > now:
                return _json_response(cached[1], is_private=False)

    query = Product.query.options(joinedload(Product.category))

    if sort == "newest":
        query = query.order_by(Product.id.desc())
    elif sort == "featured":
        query = query.order_by(Product.is_featured.desc(), Product.id.desc())
    elif sort == "oldest":
        query = query.order_by(Product.id.asc())
    elif sort == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())
    elif sort == "stock_asc":
        query = query.order_by(Product.stock.asc())
    else:
        query = query.order_by(Product.id.desc())

    try:
        products = query.all()
    except Exception:
        if not is_private:
            with _cache_lock:
                stale = _products_list_cache.get(sort)
                if stale:
                    return _json_response(stale[1], is_private=False)
        raise

    payload_str = json.dumps([_serialize_product(p) for p in products])
    with _cache_lock:
        _products_list_cache[sort] = (time.monotonic() + _CACHE_TTL_SECONDS, payload_str)

    return _json_response(payload_str, is_private=is_private)


# GET SINGLE PRODUCT (Public - No token required)
@product_bp.route("/<int:id>", methods=["GET"])
def get_product(id):
    is_private = bool(
        request.headers.get("Authorization") or request.args.get("fresh") == "1"
    )
    now = time.monotonic()

    if not is_private:
        with _cache_lock:
            cached = _product_detail_cache.get(id)
            if cached and cached[0] > now:
                return _json_response(cached[1], is_private=False)

    product = Product.query.options(joinedload(Product.category)).get(id)

    if not product:
        return jsonify({
            "error": "Product not found"
        }), 404

    payload_str = json.dumps(_serialize_product(product))
    with _cache_lock:
        _product_detail_cache[id] = (time.monotonic() + _CACHE_TTL_SECONDS, payload_str)

    return _json_response(payload_str, is_private=is_private)


# CREATE PRODUCT (Secured!)
@product_bp.route("/", methods=["POST"])
@token_required     # <--- ADDED HERE
def create_product():

    data = request.get_json()

    required_fields = [
        "name",
        "price",
        "stock",
        "category_id"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    is_featured = data.get("is_featured", False)
    if not isinstance(is_featured, bool):
        return jsonify({"error": "is_featured must be a boolean"}), 400

    category = Category.query.get(data["category_id"])

    if not category:
        return jsonify({
            "error": "Category not found"
        }), 404

    product = Product(
        name=data["name"],
        description=data.get("description"),
        price=data["price"],
        sale_price=data.get("sale_price"),
        stock=data["stock"],
        image=data.get("image"),
        is_featured=is_featured,
        category_id=data["category_id"]
    )

    db.session.add(product)
    db.session.commit()
    invalidate_products_cache()

    return jsonify({
        "message": "Product created successfully",
        "product": {
            "id": product.id,
            "name": product.name,
            "price": product.price,
            "stock": product.stock,
            "is_featured": product.is_featured,
        }
    }), 201


# UPDATE PRODUCT (Secured!)
@product_bp.route("/<int:id>", methods=["PUT"])
@token_required     # <--- ADDED HERE
def update_product(id):
    product = Product.query.get(id)

    if not product:
        return jsonify({
            "error": "Product not found"
        }), 404

    data = request.get_json()

    if not data:
        return jsonify({
            "error": "No data provided"
        }), 400

    if "is_featured" in data and not isinstance(data["is_featured"], bool):
        return jsonify({"error": "is_featured must be a boolean"}), 400

    product.name = data.get(
        "name",
        product.name
    )

    product.description = data.get(
        "description",
        product.description
    )

    product.price = data.get(
        "price",
        product.price
    )

    product.sale_price = data.get(
        "sale_price",
        product.sale_price
    )

    product.stock = data.get(
        "stock",
        product.stock
    )

    product.image = data.get(
        "image",
        product.image
    )

    product.is_featured = data.get("is_featured", product.is_featured)

    if "category_id" in data:

        category = Category.query.get(
            data["category_id"]
        )

        if not category:
            return jsonify({
                "error": "Category not found"
            }), 404

        product.category_id = data["category_id"]

    db.session.commit()
    invalidate_products_cache()

    return jsonify({
        "message": "Product updated successfully",
        "product": {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "sale_price": product.sale_price,
            "stock": product.stock,
            "image": product.image,
            "is_featured": product.is_featured,
            "category_id": product.category_id
        }
    }), 200


# DELETE PRODUCTS (Secured!)
@product_bp.route("/<int:id>", methods=["DELETE"])
@token_required     # <--- ADDED HERE
def delete_product(id):
    product = Product.query.get(id)

    if not product:
        return jsonify({
            "error": "Product not found"
        }), 404

    db.session.delete(product)
    db.session.commit()
    invalidate_products_cache()

    return jsonify({
        "message": "Product deleted successfully"
    }), 200
