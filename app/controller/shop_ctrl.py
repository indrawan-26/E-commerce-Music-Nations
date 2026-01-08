from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from app.models.product import Product
from app.models.order import Order
from app.models.user import User
from app import db
import json

shop_bp = Blueprint('shop', __name__)

def clean_price(price_data):
    if price_data is None:
        return 0
    # Jika price_data sudah angka (int/float)
    if isinstance(price_data, (int, float)):
        return int(price_data)
    # Jika price_data adalah string, hapus karakter non-angka
    clean = str(price_data).replace('Rp', '').replace('.', '').replace(',', '').strip()
    try:
        return int(float(clean))
    except (ValueError, TypeError):
        return 0

# Route Utama
@shop_bp.route('/')
def index():
    return render_template('index.html', user=session.get('user_id'))

# --- LOGIKA REGISTER ---
@shop_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Cek apakah user sudah ada
        user_exists = User.query.filter((User.email == email) | (User.username == username)).first()
        if user_exists:
            flash('Username atau Email sudah terdaftar!', 'danger')
            return redirect(url_for('shop.register'))

        # Hash password dan simpan ke DB
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password=hashed_password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Akun berhasil dibuat! Silakan Log In.', 'success')
        return redirect(url_for('shop.login'))
        
    return render_template('register.html')

# --- LOGIKA LOGIN ---
@shop_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            
            if user.username == 'admin':
                flash('Welcome, Administrator.', 'success')
                return redirect(url_for('admin.admin_dashboard'))
            else:
                return redirect(url_for('shop.index'))
        else:
            flash('Email atau Password salah!', 'danger')
            return redirect(url_for('shop.login'))
            
    return render_template('login.html')

@shop_bp.route('/guitars')
def guitars():
    products = Product.query.filter_by(category='Guitars').all()
    return render_template('guitars.html', products=products)

@shop_bp.route('/pianos')
def pianos():
    products = Product.query.filter_by(category='Pianos').all()
    return render_template('pianos.html', products=products)

@shop_bp.route('/drums')
def drums():
    products = Product.query.filter_by(category='Drums').all()
    return render_template('drums.html', products=products)

@shop_bp.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    total = 0
    
    # Menghitung total dengan membersihkan setiap item harga
    for item in cart_items:
        total += clean_price(item.get('price', 0))
            
    return render_template('cart.html', items=cart_items, total=total)

@shop_bp.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    product_name = request.form.get('name')
    product = Product.query.filter_by(name=product_name).first()

    if not product or product.stok <= 0:
        flash(f'Maaf, stok {product_name} sedang habis!', 'danger')
        return redirect(request.referrer)

    if 'cart' not in session:
        session['cart'] = []

    image_path = product.image_url.replace('static/', '') if product.image_url else ''

    session['cart'].append({
        'name': product.name,
        'price': float(product.price),
        'image': image_path,
        'brand': product.brand
    })
    session.modified = True 
    return redirect(url_for('shop.cart'))

@shop_bp.route('/remove_from_cart/<int:index>')
def remove_from_cart(index):
    if 'cart' in session:
        cart = session['cart']
        if 0 <= index < len(cart):
            cart.pop(index)
            session['cart'] = cart
            session.modified = True
            flash('Produk berhasil dihapus dari keranjang.', 'cart_success')
    return redirect(url_for('shop.cart'))

@shop_bp.route('/checkout')
def checkout():
    # Pastikan user login sebelum checkout
    if 'user_id' not in session:
        flash('Silakan login terlebih dahulu untuk melakukan checkout.', 'danger')
        return redirect(url_for('shop.login'))
        
    cart_items = session.get('cart', [])
    if not cart_items:
        flash('Keranjang Anda kosong.', 'warning')
        return redirect(url_for('shop.cart'))

    total = sum(clean_price(item.get('price', 0)) for item in cart_items)
    
    # Biaya kirim statis
    shipping_fee = 150000
    grand_total = total + shipping_fee
    
    return render_template('checkout.html', 
                           items=cart_items,
                           total=total, 
                           shipping_fee=shipping_fee, 
                           grand_total=grand_total)

@shop_bp.route('/process_payment', methods=['POST'])
def process_payment():
    if 'user_id' not in session:
        return redirect(url_for('shop.login'))

    cart_items = session.get('cart', [])
    if not cart_items:
        return redirect(url_for('shop.index'))

    # Validasi stok dan pengurangan stok
    for item in cart_items:
        product = Product.query.filter_by(name=item['name']).first()
        if product and product.stok > 0:
            product.stok -= 1
        else:
            flash(f'Maaf, {item["name"]} baru saja habis!', 'danger')
            return redirect(url_for('shop.cart'))

    total = sum(clean_price(item.get('price', 0)) for item in cart_items)
    grand_total = total + 150000

    # Simpan ke Database
    new_order = Order(
        user_id=session['user_id'],
        total_amount=grand_total,
        items_json=json.dumps(cart_items)
    )
    
    db.session.add(new_order)
    db.session.commit()

    # Kosongkan keranjang
    session.pop('cart', None)
    
    flash('Payment Successful! Your order is being processed.', 'success')
    return redirect(url_for('shop.order_history'))

# Route Riwayat Pemesanan
@shop_bp.route('/orders')
def order_history():
    if 'user_id' not in session:
        flash('Silakan login untuk melihat riwayat pesanan.', 'danger')
        return redirect(url_for('shop.login'))
    
    # Ambil semua pesanan milik user yang sedang login
    user_orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.order_date.desc()).all()
    
    # Ubah string JSON kembali menjadi list Python untuk setiap order
    for order in user_orders:
        order.items = json.loads(order.items_json)
        
    return render_template('orders.html', orders=user_orders)

@shop_bp.route('/complete_order/<int:order_id>', methods=['POST'])
def complete_order(order_id):
    if 'user_id' not in session:
        return redirect(url_for('shop.login'))
        
    # Cari order berdasarkan ID dan pastikan order tersebut milik user yang sedang login
    order = Order.query.filter_by(id=order_id, user_id=session['user_id']).first_or_404()
    
    # Hanya izinkan perubahan jika status saat ini adalah 'Shipped'
    if order.status == 'Shipped':
        order.status = 'Completed'
        db.session.commit()
        flash('Terima kasih! Pesanan telah selesai.', 'success')
    else:
        flash('Status pesanan tidak dapat diubah saat ini.', 'warning')
        
    return redirect(url_for('shop.order_history'))

@shop_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('shop.index'))