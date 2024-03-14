from flask import Flask, jsonify
from flask_cors import CORS
import psycopg2

app = Flask(__name__)
CORS(app)


@app.route('/api/products', methods=['GET'])
def getProducts():
    conn = psycopg2.connect('postgres://ue97ngufivqth0:p5e805130b1ad9bd94b179f40cd306e8e1bc0217245cc08b669ead437a3c11b39@ceu9lmqblp8t3q.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com:5432/de2e0tj8gkqp4p')
    cur = conn.cursor()

    cur.execute("SELECT * FROM products")
    rows = cur.fetchall()

    products = []
    for row in rows:
        product = {
            'id': row[0],
            'brand': row[1],
            'item': row[2],
            'type': row[3],
            'thc': row[4],
            'thc_unit': row[5],
            'size': row[6],
            'price': row[7],
            'cat': row[8]
        }
        products.append(product)

    conn.close()

    return jsonify(products)


app.run(debug=True)

