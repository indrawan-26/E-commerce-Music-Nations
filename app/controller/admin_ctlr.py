from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models.product import Product
from app.models.order import Order
from app import db
import json

admin_bp = Blueprint('admin', __name__)

# Route Halaman Admin
@admin_bp.route('/admin')
def admin_dashboard():
    if session.get('username') != 'admin':
        flash('Akses ditolak!', 'danger')
        return redirect(url_for('shop.index'))
    
    all_orders = Order.query.order_by(Order.order_date.desc()).all()
    for order in all_orders:
        order.items = json.loads(order.items_json)
        
    all_products = Product.query.all()
    return render_template('admin.html', orders=all_orders, products=all_products)

# Route untuk Update Status
@admin_bp.route('/update_status/<int:order_id>', methods=['POST'])
def update_status(order_id):
    if 'user_id' not in session or session.get('username') != 'admin':
        return redirect(url_for('shop.index'))
        
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')
    
    if new_status:
        order.status = new_status
        db.session.commit()
        flash(f'Status pesanan #SN-{order_id} berhasil diperbarui!', 'success')
        
    return redirect(url_for('admin.admin_dashboard'))

# --- CRUD PRODUK ---
@admin_bp.route('/admin/add_product', methods=['POST'])
def add_product():
    if session.get('username') != 'admin': 
        return redirect(url_for('shop.index'))
    
    # Ambil data dari form
    name = request.form.get('name')
    brand = request.form.get('brand')
    category = request.form.get('category')
    price = request.form.get('price').replace('.', '')
    
    try:
        stok_input = int(request.form.get('stok'))
        stok = max(0, stok_input) 
    except (ValueError, TypeError):
        stok = 0

    image_url = request.form.get('image_url')
    description = request.form.get('description')

    new_product = Product(
        name=name, 
        brand=brand, 
        category=category, 
        price=price, 
        stok=stok,
        image_url=image_url, 
        description=description,
    )
    
    db.session.add(new_product)
    db.session.commit()
    flash('Produk berhasil ditambahkan!', 'success')
    return redirect(url_for('admin.admin_dashboard'))

@admin_bp.route('/admin/edit_product/<int:id>', methods=['POST'])
def edit_product(id):
    if session.get('username') != 'admin': 
        return redirect(url_for('shop.index'))
    
    product = Product.query.get_or_404(id)
    product.name = request.form.get('name')
    product.brand = request.form.get('brand')
    product.category = request.form.get('category')
    product.price = request.form.get('price').replace('.', '')
    product.image_url = request.form.get('image_url')
    product.description = request.form.get('description')
    
    # VALIDASI STOK: Pastikan stok adalah angka dan minimal 0
    try:
        stok_input = int(request.form.get('stok'))
        product.stok = max(0, stok_input)
    except (ValueError, TypeError):
        product.stok = 0
    
    db.session.commit()
    flash('Produk berhasil diperbarui!', 'success')
    return redirect(url_for('admin.admin_dashboard'))

@admin_bp.route('/admin/delete_product/<int:id>')
def delete_product(id):
    if session.get('username') != 'admin': return redirect(url_for('shop.index'))
    
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Produk berhasil dihapus!', 'warning')
    return redirect(url_for('admin.admin_dashboard'))

@admin_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('shop.index'))