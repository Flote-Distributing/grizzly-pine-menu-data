from flask import Flask, Response, request
from flask_cors import CORS
import psycopg2
import os
import json

app = Flask(__name__)
CORS(app)


def check_origin():
    allowed_origin = '*'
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


@app.route('/api/products/<database>', methods=['GET'])
def getProducts(database):
    allowedDB = ['bozeman', 'whitefish', 'belgrade']
    if database not in allowedDB:
        return Response(json.dumps({'error': 'Invalid database'}), status=400, mimetype='application/json')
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
