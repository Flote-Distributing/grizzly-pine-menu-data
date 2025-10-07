import requests
import re
import psycopg2
import os


class Product:
    def __init__(self, prod):
        self.id = prod['regulatoryId']
        self.location = prod['locationId']
        self.brand = self.getBrand(prod)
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
    def getBrand(prod):
        if prod['brand']:
            return prod['brand']
        else:
            return 'Unknown'

    @staticmethod
    def getItem(prod):
        item = prod['parentProductName']
        excludedWords = ['Tincture', 'Palm Leaf', 'Pack']
        excludedStatus = False

        if 'Pods' in item:
            item = item.replace('Pods', 'Live Rosin')

        remove = ['\\|', 'vape', 'cartridge', 'cart', 'distillate', 'disposable', 'all in one', 'dispo', 'aio', '1 g', '3.5 g', '1/8ths', '1/8th', '0.97g', '0.94g',
                  '1.25g', '0.5g', '1.0g', '0.5 G', '0.5', '3.5g', '.5g', '1g', '0.50ml', '0.35ml', '.35ml', '.35G', '0.35G', '.35', 'pod',
                  '0.9G', '.9G', '0.9', '.9', '.50ml', '3.5', 'disp', '1.0 g', '1.25', 'prerolls', 'preroll', 'enhanced', 'infused', 'flavor']

        for word in excludedWords:
            if word in item or word.lower() in item:
                excludedStatus = True
        if not excludedStatus:
            remove.append('-')

        for word in remove:
            item = re.sub(word, '', item, flags=re.IGNORECASE)
            item = ' '.join(item.split())  # removes extra whitespace
            item = item.rstrip('.')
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
        if prod['productWeight'] and prod['productUnitOfMeasure'].lower() == 'grams':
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
        if 'tincture' in prodName:
            return 'edible'
        elif 'radiant' in self.brand.lower() or 'alpenglo' in self.brand.lower():
            return 'edible'
        elif prod['customCategoryName'] and prod['customCategoryName'].lower() == 'enhanced preroll':
            return "enhanced preroll"
        elif prod['customCategoryName'] and prod['customCategoryName'].lower() == 'kief + hash':
            return "kief+hash"
        elif 'twax' in self.brand.lower() or 'moon rocket' in self.brand.lower():
            return "enhanced preroll"
        elif 'enhanced' in prodName or 'infused pre' in prodName:
            return "enhanced preroll"
        elif 'roll' in prodName:
            return "classic preroll"
        elif prod['customCategoryName'] and (prod['customCategoryName'].lower() == 'all in one distillate vape' or prod['customCategoryName'].lower() == 'all in one live rosin vape'):
            return "disposable"
        elif 'pods' in prodName or 'disp' in prodName or 'aio' in prodName or 'pod' in prodName or 'all in one' in prodName:
            return "disposable"
        elif ('bevvies' in prodName or 'mobius' in self.brand.lower() or 'fused' in self.brand.lower() or 'pharm' in prodName or 'sinful' in self.brand.lower()) and 'bites' not in prodName:
            return "beverage"
        elif prod['customCategoryName'] and prod['customCategoryName'].lower() == 'preroll':
            return "classic preroll"
        elif prod['category'].lower() == 'flower':
            return "flower"
        elif prod['category'].lower() == 'edibles':
            return "edible"
        elif prod['customCategoryName'] and prod['customCategoryName'].lower() == 'distillate cartridge':
            return "cart"
        elif 'vape' in prodName or 'cart' in prodName:
            return "cart"
        elif prod['category'].lower() == 'concentrates':
            return "concentrate"
        else:
            return "flower"


def callApi():
    url = "https://api.flowhub.co/v0/inventoryByRoomsNonZero"
    headers = {
        "Accept": "application/json",
        "clientId": os.environ['FLOWHUB_CLIENT_ID'],
        "key": os.environ['FLOWHUB_KEY']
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

    for product in products:

        if product.cat == 'edible':
            product.size = ''

        cur.execute(f"""
                INSERT INTO {database} (id, brand, item, type, thc, size, price, cat)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE 
                SET brand = EXCLUDED.brand, item = EXCLUDED.item, type = EXCLUDED.type, thc = EXCLUDED.thc, 
                size = EXCLUDED.size, price = EXCLUDED.price, cat = EXCLUDED.cat
            """, (product.id, product.brand, product.item, product.type, product.getFormattedThc(), product.size, product.price, product.cat,))


def main():
    data = callApi()
    bznProducts = []
    belProducts = []
    wfProducts = []
    hamProducts = []
    helenaProducts = []
    kalispellProducts = []

    bznProductIdsAPI = set()
    belProductIdsAPI = set()
    wfProductIdsAPI = set()
    hamProductIdsAPI = set()
    helenaProductIdsAPI = set()
    kalispellProductIdsAPI = set()

    for i in range(0, len(data['data'])):
        if data['data'][i]['purchaseCategory'].lower() == 'rec':
            if data['data'][i]['locationId'] == os.environ['FH_BOZEMAN_ID']:  # Bozeman
                bznProducts.append(Product(data['data'][i]))
                bznProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == os.environ['FH_BELGRADE_ID']:  # Belgrade
                belProducts.append(Product(data['data'][i]))
                belProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == os.environ['FH_WHITEFISH_ID']:  # Whitefish
                wfProducts.append(Product(data['data'][i]))
                wfProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == os.environ['FH_HAMILTON_ID']:  # Hamilton
                hamProducts.append(Product(data['data'][i]))
                hamProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == os.environ['FH_HELENA_ID']:  # Helena
                helenaProducts.append(Product(data['data'][i]))
                helenaProductIdsAPI.add(data['data'][i]['regulatoryId'])
            if data['data'][i]['locationId'] == os.environ['FH_KALISPELL_ID']:  # Kalispell
                kalispellProducts.append(Product(data['data'][i]))
                kalispellProductIdsAPI.add(data['data'][i]['regulatoryId'])

    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cur = conn.cursor()
    db(cur, 'bozeman', bznProducts, bznProductIdsAPI)
    print('Bozeman database updated')
    db(cur, 'belgrade', belProducts, belProductIdsAPI)
    print('Belgrade database updated')
    db(cur, 'whitefish', wfProducts, wfProductIdsAPI)
    print('Whitefish database updated')
    db(cur, 'hamilton', hamProducts, hamProductIdsAPI)
    print('Hamilton database updated')
    db(cur, 'helena', helenaProducts, helenaProductIdsAPI)
    print('Helena database updated')
    db(cur, 'kalispell', kalispellProducts, kalispellProductIdsAPI)
    print('Kalispell database updated')
    conn.commit()
    conn.close()


main()
