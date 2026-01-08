from app import db

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    brand = db.Column(db.String(100), nullable=False)
    category = db.Column(db.Enum('Guitars', 'Pianos', 'Drums'), nullable=False)
    price = db.Column(db.Numeric(15, 2), nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)
    stok = db.Column(db.Integer, default=0)