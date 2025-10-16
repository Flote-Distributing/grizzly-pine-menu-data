from flask import Flask, Response
from flask_cors import CORS
import psycopg2
import psycopg2.sql as sql
import os
import json

app = Flask(__name__)
CORS(app)


@app.route('/products/<database>', methods=['GET'])
def getProducts(database):
    allowedDB = ['bozeman', 'whitefish', 'belgrade', 'hamilton', 'helena', 'kalispell']
    if database not in allowedDB:
        return Response(json.dumps({'error': 'Invalid database'}), status=400, mimetype='application/json')
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()
    query = sql.SQL("SELECT * FROM {} ORDER BY CAST(REPLACE(price, '$', '') AS DECIMAL) DESC, CAST(REGEXP_REPLACE(thc, '[^0-9.]', '', 'g') AS DECIMAL) DESC, item").format(sql.Identifier(database))
    cur.execute(query)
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
        }
        products.append(product)
    conn.close()
    return Response(json.dumps(products, indent=4), mimetype='application/json')


if __name__ == '__main__':
    app.run(threaded=True, host='0.0.0.0', port=os.environ.get('PORT', 5001))
