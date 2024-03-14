from flask import Flask, Response, render_template_string, request, redirect, url_for
from flask_cors import CORS
import psycopg2
import os
import json

app = Flask(__name__)
CORS(app)


@app.route('/products', methods=['GET'])
def products():
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()

    cur.execute("SELECT * FROM products ORDER BY CAST(REPLACE(price, '$', '') AS DECIMAL) DESC")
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
            'cat': row[7]
        }
        products.append(product)

    conn.close()

    template = """
    {% for product in products %}
    <form method="POST" action="/update_product">
        <input type="hidden" name="id" value="{{ product.id }}">
        <input type="text" name="brand" value="{{ product.brand }}">
        <input type="text" name="item" value="{{ product.item }}">
        <input type="text" name="type" value="{{ product.type }}">
        <input type="text" name="thc" value="{{ product.thc }}">
        <input type="text" name="size" value="{{ product.size }}">
        <input type="text" name="price" value="{{ product.price }}">
        <input type="text" name="cat" value="{{ product.cat }}">
        <input type="submit" value="Update">
    </form>
    {% endfor %}
    """

    return render_template_string(template, products=products)


@app.route('/update_product', methods=['POST'])
def update_product():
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

    cur.execute("""
        UPDATE products
        SET brand = %s, item = %s, type = %s, thc = %s, size = %s, price = %s, cat = %s
        WHERE id = %s
    """, (brand, item, type, thc, size, price, cat, id))

    conn.commit()
    conn.close()

    return redirect(url_for('products'))


@app.route('/api/products', methods=['GET'])
def getProducts():
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()

    cur.execute("SELECT * FROM products ORDER BY CAST(REPLACE(price, '$', '') AS DECIMAL) DESC")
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
            'cat': row[7]
        }
        products.append(product)

    conn.close()

    return Response(json.dumps(products, indent=4), mimetype='application/json')


if __name__ == '__main__':
    app.run(threaded=True, host='0.0.0.0', port=os.environ.get('PORT', 5002))

