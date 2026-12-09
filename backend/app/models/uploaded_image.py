from app.extensions import db


class UploadedImage(db.Model):
    __tablename__ = "uploaded_images"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False, unique=True, index=True)
    content_type = db.Column(db.String(100), nullable=False)
    data = db.Column(db.LargeBinary(length=16 * 1024 * 1024), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<UploadedImage {self.filename}>"
