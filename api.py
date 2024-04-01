from flask import Flask, Response, render_template_string, request, redirect, url_for
from flask_cors import CORS
import psycopg2
import os
import json

app = Flask(__name__)
CORS(app)


def check_origin():
    allowed_origin = 'https://grizzlypine.netlify.app'
    origin = request.headers.get('Origin')
    if origin == allowed_origin:
        return True
    else:
        return False


@app.before_request
def before_request():
    if request.path.startswith('/api/'):
        if not check_origin():
            return Response(json.dumps({'error': 'Unauthorized origin'}), status=403, mimetype='application/json')


@app.route('/products/<database>', methods=['GET'])
def products(database):
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {database} ORDER BY cat, brand, item")
    rows = cur.fetchall()
    products = []
    for row in rows:
        product = {
            'id': row[0],
            'brand': row[1],
            'item': row[2],
            'type': row[3],
            'thc': row[4],
            'size': row[5],
            'price': row[6],
            'cat': row[7],
            'hidden': row[8]
        }
        products.append(product)
    conn.close()
    template = """
    <head>
        <style>
            body {
                font-family: Arial, sans-serif;
            }
            p {
                color: #333;
                font-size: 16px;
            }
            form {
                margin-bottom: 20px;
            }
            input[type="text"], select {
                width: 100%;
                padding: 12px 20px;
                margin: 8px 0;
                display: inline-block;
                border: 1px solid #ccc;
                border-radius: 4px;
                box-sizing: border-box;
            }
            input[type="submit"] {
                width: 100%;
                background-color: #4CAF50;
                color: white;
                padding: 14px 20px;
                margin: 8px 0;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }
            input[type="submit"]:hover {
                background-color: #45a049;
            }
        </style>
    </head>
    <body>
        {% for product in products %}
        <p>{{ product.id }}</p>
        <form method="POST" action="/update_product/{{ database }}">
            <input type="hidden" name="id" value="{{ product.id }}">
            <input type="text" name="brand" value="{{ product.brand }}">
            <input type="text" name="item" value="{{ product.item }}">
            <select name="type">
                <option value="sativa" {% if product.type == 'sativa' %} selected {% endif %}>sativa</option>
                <option value="indica" {% if product.type == 'indica' %} selected {% endif %}>indica</option>
                <option value="hybrid" {% if product.type == 'hybrid' %} selected {% endif %}>hybrid</option>
            </select>
            <input type="text" name="thc" value="{{ product.thc }}">
            <input type="text" name="size" value="{{ product.size }}">
            <input type="text" name="price" value="{{ product.price }}">
            <select name="cat">
                <option value="flower" {% if product.cat == 'flower' %} selected {% endif %}>flower</option>
                <option value="concentrate" {% if product.cat == 'concentrate' %} selected {% endif %}>concentrate</option>
                <option value="cart" {% if product.cat == 'cart' %} selected {% endif %}>cart</option>
                <option value="disposable" {% if product.cat == 'disposable' %} selected {% endif %}>disposable</option>
                <option value="classic preroll" {% if product.cat == 'classic preroll' %} selected {% endif %}>classic preroll</option>
                <option value="enhanced preroll" {% if product.cat == 'enhanced preroll' %} selected {% endif %}>enhanced preroll</option>
                <option value="edible" {% if product.cat == 'edible' %} selected {% endif %}>edible</option>
                <option value="capsule" {% if product.cat == 'capsule' %} selected {% endif %}>capsule</option>
                <option value="beverage" {% if product.cat == 'beverage' %} selected {% endif %}>beverage</option>
            </select>
            <input type="submit" value="Update">
            {% if product.hidden %}
                <input type="submit" formaction="/unhide_product/{{ database }}/{{ product.id }}" value="Unhide">
            {% else %}
                <input type="submit" formaction="/hide_product/{{ database }}/{{ product.id }}" value="Hide" onclick="return confirm('Are you sure you want to hide {{ product.item }}?');">
            {% endif %}    
            </form>
        <hr>
        {% endfor %}
    </body>
    """
    return render_template_string(template, products=products, database=database)


@app.route('/update_product/<database>', methods=['POST'])
def update_product(database):
    id = request.form.get('id')
    brand = request.form.get('brand')
    item = request.form.get('item')
    type = request.form.get('type')
    thc = request.form.get('thc')
    size = request.form.get('size')
    price = request.form.get('price')
    cat = request.form.get('cat')

    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()

    cur.execute(f"""
        UPDATE {database}
        SET brand = %s, item = %s, type = %s, thc = %s, size = %s, price = %s, cat = %s
        WHERE id = %s
    """, (brand, item, type, thc, size, price, cat, id))

    conn.commit()
    conn.close()

    return redirect(url_for('products', database=database))


@app.route('/hide_product/<database>/<id>', methods=['POST'])
def hide_product(database, id):
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()

    cur.execute(f"UPDATE {database} SET hidden = True WHERE id = %s", (id,))

    conn.commit()
    conn.close()
    return redirect(url_for('products', database=database))


@app.route('/unhide_product/<database>/<id>', methods=['POST'])
def unhide_product(database, id):
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()

    cur.execute(f"UPDATE {database} SET hidden = False WHERE id = %s", (id,))

    conn.commit()
    conn.close()
    return redirect(url_for('products', database=database))


@app.route('/api/products/<database>', methods=['GET'])
def getProducts(database):
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()
    cur.execute(f"""SELECT * FROM {database}
                    WHERE hidden = False
                    ORDER BY CAST(REPLACE(price, '$', '') AS DECIMAL) DESC, 
                    CAST(REGEXP_REPLACE(thc, '[^0-9.]', '', 'g') AS DECIMAL) DESC""")
    rows = cur.fetchall()
    products = []
    for row in rows:
        product = {
            'id': row[0],
            'brand': row[1],
            'item': row[2],
            'type': row[3],
            'thc': row[4],
            'size': row[5],
            'price': row[6],
            'cat': row[7],
            'hidden': row[8]
        }
        if not product['hidden']:
            products.append(product)
    conn.close()
    return Response(json.dumps(products, indent=4), mimetype='application/json')


if __name__ == '__main__':
    app.run(threaded=True, host='0.0.0.0', port=os.environ.get('PORT', 5001))
