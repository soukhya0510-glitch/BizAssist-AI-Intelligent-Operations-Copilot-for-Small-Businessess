import os, re, sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'bizassist-demo-secret-change-this')
DB = os.path.join(os.path.dirname(__file__), 'bizassist.db')

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    conn = g.pop('db', None)
    if conn: conn.close()

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, business TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,name TEXT NOT NULL,unit TEXT NOT NULL,price REAL NOT NULL,stock REAL NOT NULL,low_stock REAL NOT NULL DEFAULT 5)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,customer TEXT,enquiry TEXT,items TEXT,total REAL,delivery TEXT,status TEXT,created TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,order_id INTEGER NOT NULL,amount REAL NOT NULL,paid REAL NOT NULL DEFAULT 0,status TEXT NOT NULL)''')
    # Safe migrations for databases created by the earlier project version.
    cols = [r[1] for r in conn.execute('PRAGMA table_info(users)').fetchall()]
    if 'role' not in cols: conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'owner'")
    cols = [r[1] for r in conn.execute('PRAGMA table_info(orders)').fetchall()]
    if 'customer_user_id' not in cols: conn.execute('ALTER TABLE orders ADD COLUMN customer_user_id INTEGER')
    conn.commit(); conn.close()

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get('user_id'): return redirect(url_for('index'))
            if role and session.get('role') != role: return redirect(url_for('customer_home' if session.get('role') == 'customer' else 'dashboard'))
            return fn(*args, **kwargs)
        return wrapper
    return deco

def seed_products(user_id):
    conn=db()
    if conn.execute('SELECT COUNT(*) FROM products WHERE user_id=?',(user_id,)).fetchone()[0] == 0:
        sample=[('Rice','bags',1200,50,5),('Wheat','bags',900,40,5),('Sugar','kg',45,100,10),('Cooking Oil','litre',150,60,10),('Toor Dal','kg',140,35,5),('Coffee Powder','kg',280,20,3)]
        conn.executemany('INSERT INTO products(user_id,name,unit,price,stock,low_stock) VALUES(?,?,?,?,?,?)',[(user_id,*p) for p in sample]); conn.commit()

def set_session(user):
    session.clear(); session['user_id']=user['id']; session['business']=user['business']; session['role']=user['role'] or 'owner'

@app.route('/', methods=['GET','POST'])
def index():
    if session.get('user_id'): return redirect(url_for('customer_home' if session.get('role')=='customer' else 'dashboard'))
    if request.method=='POST':
        action=request.form.get('action'); email=request.form.get('email','').strip().lower(); password=request.form.get('password',''); conn=db()
        if action=='register':
            business=request.form.get('business','').strip()
            if not business or not email or len(password)<6: flash('Enter all details. Password must contain at least 6 characters.','error')
            else:
                try:
                    cur=conn.execute("INSERT INTO users(business,email,password,role) VALUES(?,?,?,'owner')",(business,email,generate_password_hash(password))); conn.commit()
                    user=conn.execute('SELECT * FROM users WHERE id=?',(cur.lastrowid,)).fetchone(); set_session(user); seed_products(user['id']); return redirect(url_for('dashboard'))
                except sqlite3.IntegrityError: flash('This email is already registered. Please sign in.','error')
        elif action=='login':
            user=conn.execute("SELECT * FROM users WHERE email=? AND (role='owner' OR role IS NULL)",(email,)).fetchone()
            if user and check_password_hash(user['password'],password): set_session(user); seed_products(user['id']); return redirect(url_for('dashboard'))
            flash('Invalid business-owner email or password.','error')
    return render_template('auth.html')

@app.route('/customer',methods=['GET','POST'])
def customer_auth():
    if session.get('user_id'): return redirect(url_for('customer_home' if session.get('role')=='customer' else 'dashboard'))
    if request.method=='POST':
        action=request.form.get('action'); name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password',''); conn=db()
        if action=='register':
            if not name or not email or len(password)<6: flash('Enter your name, email and a password of at least 6 characters.','error')
            else:
                try:
                    cur=conn.execute("INSERT INTO users(business,email,password,role) VALUES(?,?,?,'customer')",(name,email,generate_password_hash(password))); conn.commit()
                    user=conn.execute('SELECT * FROM users WHERE id=?',(cur.lastrowid,)).fetchone(); set_session(user); return redirect(url_for('customer_home'))
                except sqlite3.IntegrityError: flash('This email is already registered. Please sign in.','error')
        elif action=='login':
            user=conn.execute("SELECT * FROM users WHERE email=? AND role='customer'",(email,)).fetchone()
            if user and check_password_hash(user['password'],password): set_session(user); return redirect(url_for('customer_home'))
            flash('Invalid customer email or password.','error')
    return render_template('customer_auth.html')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('index'))

@app.route('/dashboard')
@login_required('owner')
def dashboard():
    conn=db(); uid=session['user_id']; products=conn.execute('SELECT * FROM products WHERE user_id=?',(uid,)).fetchall(); orders=conn.execute('SELECT * FROM orders WHERE user_id=?',(uid,)).fetchall()
    payments=conn.execute('SELECT * FROM payments WHERE user_id=?',(uid,)).fetchall()
    return render_template('dashboard.html',business=session['business'],product_count=len(products),order_count=len(orders),pending_count=sum(o['status']=='Pending' for o in orders),payment_due=sum(p['amount']-p['paid'] for p in payments))

@app.route('/inventory')
@login_required('owner')
def inventory():
    products=db().execute('SELECT * FROM products WHERE user_id=? ORDER BY name',(session['user_id'],)).fetchall(); return render_template('inventory.html',products=products)

@app.route('/enquiries')
@login_required('owner')
def enquiries(): return render_template('enquiries.html')

@app.route('/orders')
@login_required('owner')
def orders_page():
    orders=db().execute('SELECT * FROM orders WHERE user_id=? ORDER BY id DESC',(session['user_id'],)).fetchall(); return render_template('orders.html',orders=orders)

@app.route('/payments')
@login_required('owner')
def payments_page():
    payments=db().execute('SELECT p.*,o.customer FROM payments p JOIN orders o ON o.id=p.order_id WHERE p.user_id=? ORDER BY p.id DESC',(session['user_id'],)).fetchall(); return render_template('payments.html',payments=payments)

@app.route('/api/product',methods=['POST'])
@login_required('owner')
def add_product():
    data=request.get_json(silent=True) or {}
    try:
        name=data['name'].strip(); unit=data['unit'].strip(); price=float(data['price']); stock=float(data['stock']); low=float(data.get('low_stock',5))
        if not name or not unit or price<0 or stock<0 or low<0: raise ValueError()
    except (KeyError,ValueError,TypeError): return jsonify(ok=False,error='Enter valid product details.'),400
    db().execute('INSERT INTO products(user_id,name,unit,price,stock,low_stock) VALUES(?,?,?,?,?,?)',(session['user_id'],name,unit,price,stock,low)); db().commit(); return jsonify(ok=True)

def parse_enquiry(text, products):
    found=[]
    for p in products:
        name=p['name']; patterns=[rf'(\d+(?:\.\d+)?)\s*(?:{re.escape(p["unit"])})?\s*(?:of\s+)?{re.escape(name)}',rf'{re.escape(name)}\s*(?:[-:]?\s*)(\d+(?:\.\d+)?)\s*(?:{re.escape(p["unit"])})?']
        for pattern in patterns:
            m=re.search(pattern,text,re.I)
            if m:
                qty=float(m.group(1))
                if qty>0: found.append({'product_id':p['id'],'name':name,'quantity':qty,'unit':p['unit'],'price':float(p['price']),'stock':float(p['stock']),'line_total':qty*float(p['price']),'available':float(p['stock'])>=qty})
                break
    delivery='Tomorrow' if re.search(r'\btomorrow\b',text,re.I) else 'Not specified'; return found,delivery

@app.route('/api/analyze',methods=['POST'])
@login_required('owner')
def analyze():
    data=request.get_json(silent=True) or {}; enquiry=(data.get('enquiry') or '').strip()
    if not enquiry: return jsonify(ok=False,error='Please enter a customer enquiry.'),400
    products=db().execute('SELECT * FROM products WHERE user_id=?',(session['user_id'],)).fetchall(); items,delivery=parse_enquiry(enquiry,products)
    if not items: return jsonify(ok=False,error='No inventory items and quantities were detected. Try: I need 20 bags of rice and 10 bags of wheat. Deliver tomorrow.'),400
    total=sum(i['line_total'] for i in items); available=all(i['available'] for i in items)
    return jsonify(ok=True,enquiry=enquiry,items=items,delivery=delivery,total=total,available=available,message='Stock available. Ready for owner review.' if available else 'Insufficient stock for one or more items.')

@app.route('/api/approve',methods=['POST'])
@login_required('owner')
def approve():
    data=request.get_json(silent=True) or {}; enquiry=(data.get('enquiry') or '').strip(); items=data.get('items') or []; delivery=data.get('delivery') or 'Not specified'
    if not items or not enquiry: return jsonify(ok=False,error='Analyze an enquiry first.'),400
    conn=db(); uid=session['user_id']; verified=[]
    for item in items:
        p=conn.execute('SELECT * FROM products WHERE id=? AND user_id=?',(item.get('product_id'),uid)).fetchone()
        try: qty=float(item.get('quantity'))
        except (TypeError,ValueError): qty=0
        if not p or qty<=0 or p['stock']<qty: return jsonify(ok=False,error=f'Insufficient stock or invalid item: {item.get("name","item")}'),400
        verified.append((p,qty))
    total=sum(qty*float(p['price']) for p,qty in verified); summary='; '.join(f"{p['name']} {qty:g} {p['unit']}" for p,qty in verified)
    cur=conn.execute("INSERT INTO orders(user_id,customer,enquiry,items,total,delivery,status,created) VALUES(?,?,?,?,?,?,?,?)",(uid,'Walk-in Customer',enquiry,summary,total,delivery,'Approved',datetime.now().strftime('%d-%m-%Y %H:%M')))
    oid=cur.lastrowid
    for p,qty in verified: conn.execute('UPDATE products SET stock=stock-? WHERE id=? AND user_id=?',(qty,p['id'],uid))
    conn.execute('INSERT INTO payments(user_id,order_id,amount,paid,status) VALUES(?,?,?,?,?)',(uid,oid,total,0,'Pending')); conn.commit()
    return jsonify(ok=True,order_id=oid,total=total,message='Order approved. Inventory and payment records updated.')

@app.route('/owner/order/<int:order_id>/<action>',methods=['POST'])
@login_required('owner')
def customer_order_action(order_id,action):
    if action not in ('approve','reject'): return 'Invalid action',400
    conn=db(); order=conn.execute('SELECT * FROM orders WHERE id=? AND user_id=?',(order_id,session['user_id'])).fetchone()
    if not order or order['status']!='Pending': flash('This order cannot be changed.','error'); return redirect(url_for('orders_page'))
    if action=='reject': conn.execute("UPDATE orders SET status='Rejected' WHERE id=?",(order_id,)); flash('Customer order rejected.','success')
    else:
        # Check and reserve stock only when approved.
        rows=conn.execute('SELECT * FROM products WHERE user_id=?',(session['user_id'],)).fetchall(); remaining={p['name'].lower():p for p in rows}; valid=True; updates=[]
        for part in order['items'].split('; '):
            m=re.match(r'(.+?)\s+([\d.]+)\s+(.+)',part)
            if not m or m.group(1).lower() not in remaining: valid=False; break
            p=remaining[m.group(1).lower()]; qty=float(m.group(2))
            if p['stock']<qty: valid=False; break
            updates.append((p['id'],qty))
        if not valid: flash('Insufficient stock. Update inventory before approving this order.','error'); return redirect(url_for('orders_page'))
        for pid,qty in updates: conn.execute('UPDATE products SET stock=stock-? WHERE id=?',(qty,pid))
        conn.execute("UPDATE orders SET status='Approved' WHERE id=?",(order_id,))
        conn.execute("INSERT INTO payments(user_id,order_id,amount,paid,status) VALUES(?,?,?,0,'Pending')",(session['user_id'],order_id,order['total']))
        flash('Order approved and inventory updated.','success')
    conn.commit(); return redirect(url_for('orders_page'))

@app.route('/api/payment',methods=['POST'])
@login_required('owner')
def payment():
    data=request.get_json(silent=True) or {}
    try: pid=int(data['payment_id']); amount=float(data['amount'])
    except (KeyError,ValueError,TypeError): return jsonify(ok=False,error='Enter a valid payment amount.'),400
    conn=db(); p=conn.execute('SELECT * FROM payments WHERE id=? AND user_id=?',(pid,session['user_id'])).fetchone()
    if not p or amount<=0 or amount>p['amount']-p['paid']+0.001: return jsonify(ok=False,error='Payment amount exceeds the outstanding balance or is invalid.'),400
    paid=p['paid']+amount; conn.execute('UPDATE payments SET paid=?,status=? WHERE id=?',(paid,'Paid' if paid>=p['amount'] else 'Partially Paid',pid)); conn.commit(); return jsonify(ok=True,message='Payment updated successfully.')

@app.route('/quotation/<int:order_id>')
@login_required('owner')
def quotation(order_id):
    order=db().execute('SELECT * FROM orders WHERE id=? AND user_id=?',(order_id,session['user_id'])).fetchone()
    if not order: return 'Quotation not found',404
    return render_template('quotation.html',order=order,business=session['business'])

@app.route('/customer/home')
@login_required('customer')
def customer_home():
    products=db().execute('SELECT p.*,u.business AS seller FROM products p JOIN users u ON u.id=p.user_id WHERE p.stock>0 ORDER BY u.business,p.name').fetchall()
    return render_template('customer_home.html',products=products)

@app.route('/customer/place-order',methods=['POST'])
@login_required('customer')
def customer_place_order():
    try: product_id=int(request.form['product_id']); qty=float(request.form['quantity'])
    except (KeyError,ValueError,TypeError): flash('Enter a valid quantity.','error'); return redirect(url_for('customer_home'))
    if qty<=0: flash('Quantity must be greater than zero.','error'); return redirect(url_for('customer_home'))
    conn=db(); p=conn.execute('SELECT p.*,u.business FROM products p JOIN users u ON u.id=p.user_id WHERE p.id=?',(product_id,)).fetchone()
    if not p or p['stock']<qty: flash('Product is unavailable or the requested quantity exceeds current stock.','error'); return redirect(url_for('customer_home'))
    total=qty*p['price']; item=f"{p['name']} {qty:g} {p['unit']}"; enquiry=f"Customer order: {item}"
    conn.execute('INSERT INTO orders(user_id,customer,enquiry,items,total,delivery,status,created,customer_user_id) VALUES(?,?,?,?,?,?,?,?,?)',(p['user_id'],session['business'],enquiry,item,total,'To be confirmed','Pending',datetime.now().strftime('%d-%m-%Y %H:%M'),session['user_id']))
    conn.commit(); flash('Your order request has been sent to the business. Check My Orders for updates.','success'); return redirect(url_for('customer_orders'))

@app.route('/customer/orders')
@login_required('customer')
def customer_orders():
    orders=db().execute('SELECT o.*,u.business AS seller FROM orders o JOIN users u ON u.id=o.user_id WHERE o.customer_user_id=? ORDER BY o.id DESC',(session['user_id'],)).fetchall()
    return render_template('customer_orders.html',orders=orders)

if __name__=='__main__':
    init_db(); app.run(debug=True,host='127.0.0.1',port=5000)
