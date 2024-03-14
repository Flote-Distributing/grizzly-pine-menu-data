import json
import requests
import re
import psycopg2
import os


class Product:
    def __init__(self, prod):
        self.id = prod['parentProductId']
        self.brand = prod['brand']
        self.item = self.getItem(prod)
        self.type = self.getType(prod)
        self.thc = self.getThc(prod)
        self.thcUnit = self.getThcUnit(prod)
        self.size = self.getSize(prod)
        self.price = self.getPrice(prod)
        self.cat = self.getCat(prod)

    def getFormattedThc(self):
        return f'{self.thc}{self.thcUnit}'

    @staticmethod
    def getItem(prod):
        item = prod['parentProductName']
        if 'Tincture' in item:
            return item
        words_to_remove = ['\\|', 'vape', 'cart', 'distillate', 'disposable', 'dispo', '1.25g', '- 0.5g', '0.5g', '- 1.0g', '1.0g', '0.5 G',
                           '0.5', '3.5g', '.5g', '1g', '-', '0.50ml', '0.35ml', '.35ml', '.50ml', '3.5', 'disp', '1.0 g',
                           '1.25']
        for word in words_to_remove:
            item = re.sub(word, '', item, flags=re.IGNORECASE)
            if 'Pods' in item:
                item = item.replace('Pods', 'Live Rosin')
            item = ' '.join(item.split())  # removes extra whitespace
        item = item.rstrip(' g')
        return item

    @staticmethod
    def getType(prod):
        if prod['productDescription']:
            desc = prod['productDescription'].lower()
            if 'indica' in desc:
                return 'indica'
            elif 'sativa' in desc:
                return 'sativa'
            else:
                return 'hybrid'
        else:
            return 'hybrid'

    @staticmethod
    def getThc(prod):
        for i in range(0, len(prod['cannabinoidInformation'])):
            if prod['cannabinoidInformation'][i]['name'] == 'thc':
                return prod['cannabinoidInformation'][i]['upperRange']
        return 0

    @staticmethod
    def getThcUnit(prod):
        for i in range(0, len(prod['cannabinoidInformation'])):
            if prod['cannabinoidInformation'][i]['name'] == 'thc':
                return prod['cannabinoidInformation'][i]['unitOfMeasure']
        return '%'

    @staticmethod
    def getSize(prod):
        if prod['productWeight'] and prod['productUnitOfMeasure'].lower() == 'grams':  # If product
            return str(prod['productWeight']) + 'g'
        else:
            return ''

    @staticmethod
    def getPrice(prod):
        price = prod['preTaxPriceInPennies'] / 100
        return f'${price:.2f}'

    # Categories: flower, classic preroll, enhanced preroll, concentrate, edible,
    # beverage, capsule, cart, disposable

    def getCat(self, prod):
        if isinstance(prod['productName'], list):
            prodName = [item.lower() for item in prod['productName']]
        else:
            prodName = prod['productName'].lower()

        if prod['customCategoryName'] and prod['customCategoryName'].lower() == 'enhanced preroll':
            return "enhanced preroll"
        elif 'twax' in self.brand.lower() or 'moon rocket' in self.brand.lower():
            return "enhanced preroll"
        elif 'enhanced' in prodName or 'infused pre' in prodName:
            return "enhanced preroll"
        elif 'roll' in prodName:
            return "classic preroll"
        elif ('bevvies' in prodName or 'mobius' in prodName or 'seltzer' in prodName) and 'bites' not in prodName:
            return "beverage"
        elif 'alpenglo' in self.brand.lower():
            return "capsule"
        elif prod['category'].lower() == 'flower':
            return "flower"
        elif prod['customCategoryName'] and prod['customCategoryName'].lower() == 'preroll':
            return "classic preroll"
        elif prod['category'].lower() == 'edibles':
            return "edible"
        elif 'united' in self.brand.lower():
            return "cart"
        elif 'pods' in prodName or 'disp' in prodName:
            return "disposable"
        elif 'vape' in prodName or 'cart' in prodName:
            return "cart"
        elif prod['customCategoryName'] and prod['customCategoryName'].lower() == 'distillate cartridge':
            return "cart"
        elif prod['category'].lower() == 'concentrates':
            return "concentrate"
        else:
            return "uncategorized"


def callApi():
    url = "https://api.flowhub.co/v0/locations/67b44bc7-eda0-48ba-b31a-edcd730fa974/inventoryByRoomsNonZero"
    headers = {
        "Accept": "application/json",
        "clientId": "810cf955-d3da-4209-8bd4-0d17473918b3",
        "key": "77b2b06a-45a6-457c-84da-a1d3189e1b8d"
    }

    response = requests.get(url, headers=headers)
    data = response.json()  # Convert JSON response to Python dictionary

    with open('output.json', 'w') as f:
        json.dump(data, f, indent=4)

    return data


def main():
    data = callApi()
    products = []
    productIdsAPI = set()
    for i in range(0, len(data['data'])):
        if data['data'][i]['purchaseCategory'].lower() == 'rec':
            products.append(Product(data['data'][i]))
            productIdsAPI.add(data['data'][i]['parentProductId'])

    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()

    cur.execute("SELECT id FROM products")
    productIdsDB = set(ids for ids, in cur.fetchall())
    delete = productIdsDB - productIdsAPI
    for ids in delete:
        print(f'Deleting product with id {ids}')
        cur.execute("DELETE FROM products WHERE id = %s", (ids,))

    for product in products:
        cur.execute("""
            INSERT INTO products (id, brand, item, type, thc, size, price, cat)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
            brand = EXCLUDED.brand,
            item = EXCLUDED.item,
            type = EXCLUDED.type,
            thc = EXCLUDED.thc,
            size = EXCLUDED.size,
            price = EXCLUDED.price,
            cat = EXCLUDED.cat
        """, (product.id, product.brand, product.item, product.type, product.getFormattedThc(), product.size, product.price, product.cat))

    conn.commit()
    conn.close()
    print('Database updated')


main()
