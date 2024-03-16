import requests
import re
import psycopg2
import os


class Product:
    def __init__(self, prod):
        self.id = prod['regulatoryId']
        self.location = prod['locationId']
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
        if 'Tincture' in item or 'Palm Leaf' in item:
            return item
        words_to_remove = ['\\|', 'vape', 'cart', 'distillate', 'disposable', 'dispo', '3.5 g', '1.25g', '- 0.5g', '0.5g', '- 1.0g', '1.0g', '0.5 G',
                           '0.5', '3.5g', '.5g', '1g', '-', '0.50ml', '0.35ml', '.35ml', '.50ml', '3.5', 'disp', '1.0 g',
                           '1.25', 'preroll', 'enhanced', 'infused']
        for word in words_to_remove:
            item = re.sub(word, '', item, flags=re.IGNORECASE)
            if 'Pods' in item:
                item = item.replace('Pods', 'Live Rosin')
            item = ' '.join(item.split())  # removes extra whitespace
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
        elif ('bevvies' in prodName or 'mobius' in prodName or 'seltzer' in prodName or 'pharm' in prodName) and 'bites' not in prodName:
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
            return "flower"


def callApi():
    url = "https://api.flowhub.co/v0/inventoryByRoomsNonZero"
    headers = {
        "Accept": "application/json",
        "clientId": "810cf955-d3da-4209-8bd4-0d17473918b3",
        "key": "77b2b06a-45a6-457c-84da-a1d3189e1b8d"
    }

    response = requests.get(url, headers=headers)
    data = response.json()

    return data


def db(cur, database, products, productIdsAPI):
    cur.execute(f"SELECT id FROM {database}")
    productIdsDB = set(ids for ids, in cur.fetchall())
    delete = productIdsDB - productIdsAPI
    for ids in delete:
        print(f'Deleting product with id {ids}')
        cur.execute(f"DELETE FROM {database} WHERE id = %s", (ids,))

# TODO: Handle updating the product if it already exists in the database

    for product in products:
        cur.execute(f"""
                INSERT INTO {database} (id, brand, item, type, thc, size, price, cat, hidden)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
            """, (product.id, product.brand, product.item, product.type, product.getFormattedThc(), product.size, product.price, product.cat, False))


def main():
    data = callApi()
    bznProducts = []
    belProducts = []
    wfProducts = []
    bznProductIdsAPI = set()
    belProductIdsAPI = set()
    wfProductIdsAPI = set()
    for i in range(0, len(data['data'])):
        if data['data'][i]['purchaseCategory'].lower() == 'rec':
            if data['data'][i]['locationId'] == '67b44bc7-eda0-48ba-b31a-edcd730fa974':  # Bozeman
                bznProducts.append(Product(data['data'][i]))
                bznProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == 'd40b2915-1fc9-4c00-b2b2-3c350916462f':  # Belgrade
                belProducts.append(Product(data['data'][i]))
                belProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == 'd6fae674-01f3-47f2-a1b3-2a048436dff0':  # Whitefish
                wfProducts.append(Product(data['data'][i]))
                wfProductIdsAPI.add(data['data'][i]['regulatoryId'])

    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()
    db(cur, 'bozeman', bznProducts, bznProductIdsAPI)
    print('Bozeman database updated')
    db(cur, 'belgrade', belProducts, belProductIdsAPI)
    print('Belgrade database updated')
    db(cur, 'whitefish', wfProducts, wfProductIdsAPI)
    print('Whitefish database updated')
    conn.commit()
    conn.close()


main()
