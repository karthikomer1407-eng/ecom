import os
import uuid

from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import UploadedImage

upload_bp = Blueprint(
    "uploads",
    __name__,
    url_prefix="/api/uploads"
)

ALLOWED_EXTENSIONS = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}


@upload_bp.route("/product-image", methods=["POST"])
def upload_product_image():
    if "image" not in request.files:
        return jsonify({"error": "Please select an image"}), 400

    image = request.files["image"]

    if not image.filename:
        return jsonify({"error": "No image selected"}), 400

    filename = secure_filename(image.filename)
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "error": "Use a JPG, JPEG, PNG, or WEBP image"
        }), 400

    image_bytes = image.read()
    if not image_bytes:
        return jsonify({"error": "Uploaded image is empty"}), 400

    unique_filename = f"{uuid.uuid4().hex}.{extension}"
    content_type = ALLOWED_EXTENSIONS[extension]

    filepath = os.path.join(
        current_app.config["UPLOAD_FOLDER"],
        unique_filename
    )

    with open(filepath, "wb") as output_file:
        output_file.write(image_bytes)

    db.session.add(
        UploadedImage(
            filename=unique_filename,
            content_type=content_type,
            data=image_bytes,
        )
    )
    db.session.commit()

    return jsonify({
        "message": "Image uploaded successfully",
        "image": f"/uploads/products/{unique_filename}"
    }), 201
