from flask import Flask, request, redirect, render_template, jsonify
from models import db, MenuItem, Table, Order, OrderItem, Reservation
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///restaurant.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()
    # Add sample menu items if empty
    if MenuItem.query.count() == 0:
        sample_items = [
            MenuItem(name="Chicken Biryani", price=250, stock=10, category="Main"),
            MenuItem(name="Paneer Butter Masala", price=220, stock=8, category="Main"),
            MenuItem(name="Garlic Naan", price=40, stock=20, category="Bread"),
            MenuItem(name="Cold Drink", price=50, stock=30, category="Beverage")
        ]
        for item in sample_items:
            db.session.add(item)
        db.session.commit()
    
    # Add sample tables if empty
    if Table.query.count() == 0:
        for i in range(1, 6):
            db.session.add(Table(table_no=i, capacity=4))
        db.session.commit()

@app.route('/')
def index():
    menu_count = MenuItem.query.count()
    order_count = Order.query.count()
    table_count = Table.query.filter_by(is_available=True).count()
    return render_template('index.html', menu_count=menu_count, order_count=order_count, table_count=table_count)

# ========== MENU ROUTES ==========
@app.route('/menu')
def view_menu():
    items = MenuItem.query.all()
    return render_template('menu.html', items=items)

@app.route('/add_menu_item', methods=['POST'])
def add_menu_item():
    name = request.form['name']
    price = float(request.form['price'])
    stock = int(request.form['stock'])
    category = request.form['category']
    new_item = MenuItem(name=name, price=price, stock=stock, category=category)
    db.session.add(new_item)
    db.session.commit()
    return redirect('/menu')

@app.route('/delete_menu_item/<int:id>')
def delete_menu_item(id):
    item = MenuItem.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    return redirect('/menu')

# ========== ORDER ROUTES ==========
@app.route('/place_order', methods=['GET', 'POST'])
def place_order():
    if request.method == 'POST':
        customer_name = request.form['customer_name']
        table_id = int(request.form['table_id'])
        
        # Check table availability
        table = Table.query.get(table_id)
        if not table.is_available:
            return "Table not available!", 400
        
        # Create order
        new_order = Order(customer_name=customer_name, table_id=table_id)
        db.session.add(new_order)
        db.session.commit()
        
        # Add order items
        total = 0
        menu_items = MenuItem.query.all()
        for item in menu_items:
            qty_key = f'qty_{item.id}'
            if qty_key in request.form and int(request.form[qty_key]) > 0:
                qty = int(request.form[qty_key])
                if qty <= item.stock:
                    order_item = OrderItem(order_id=new_order.id, menu_item_id=item.id, quantity=qty, price=item.price)
                    db.session.add(order_item)
                    total += item.price * qty
                    # Update inventory
                    item.stock -= qty
                else:
                    return f"Not enough stock for {item.name}. Available: {item.stock}", 400
        
        new_order.total_amount = total
        new_order.status = "Pending"
        table.is_available = False
        db.session.commit()
        
        return redirect('/orders')
    
    items = MenuItem.query.all()
    tables = Table.query.filter_by(is_available=True).all()
    return render_template('place_order.html', items=items, tables=tables)

@app.route('/orders')
def view_orders():
    orders = Order.query.all()
    return render_template('orders.html', orders=orders)

@app.route('/complete_order/<int:id>')
def complete_order(id):
    order = Order.query.get_or_404(id)
    order.status = "Completed"
    # Free the table
    table = Table.query.get(order.table_id)
    table.is_available = True
    db.session.commit()
    return redirect('/orders')

# ========== TABLE ROUTES ==========
@app.route('/tables')
def view_tables():
    tables = Table.query.all()
    return render_template('tables.html', tables=tables)

# ========== INVENTORY ROUTES ==========
@app.route('/inventory')
def view_inventory():
    items = MenuItem.query.all()
    low_stock = [item for item in items if item.stock < 5]
    return render_template('inventory.html', items=items, low_stock=low_stock)

@app.route('/update_stock/<int:id>', methods=['POST'])
def update_stock(id):
    item = MenuItem.query.get_or_404(id)
    new_stock = int(request.form['stock'])
    item.stock = new_stock
    db.session.commit()
    return redirect('/inventory')

if __name__ == '__main__':
    app.run(debug=True)