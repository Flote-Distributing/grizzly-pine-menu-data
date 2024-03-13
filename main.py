import json
import requests

# pantry key: 7bfefb2f-df4b-49d3-bf87-e5ca1aeeff61


class Product:
    def __init__(self, prod):
        self.brand = prod['brand']
        self.name = prod['productName']
        self.id = prod['productId']
        self.weight = prod['weight']


def callApi():
    url = "https://api.flowhub.co/v0/locations/67b44bc7-eda0-48ba-b31a-edcd730fa974/inventoryByRoomsNonZero"
    headers = {
        "Accept": "application/json",
        "clientId": "810cf955-d3da-4209-8bd4-0d17473918b3",
        "key": "77b2b06a-45a6-457c-84da-a1d3189e1b8d"
    }

    response = requests.get(url, headers=headers)
    data = response.json()  # Convert JSON response to Python dictionary

    # write to output2.json
    with open('output.json', 'w') as f:
        json.dump(data, f, indent=4)

    return data


def main():
    data = callApi()
    for z in range(0, len(data['data'])):
        if data['data'][z]['purchaseCategory'] == 'rec':
            for i in range(0, len(data['data'][z]['cannabinoidInformation'])):
                if data['data'][z]['cannabinoidInformation'][i]['name'] == 'thc':
                    print(data['data'][z]['cannabinoidInformation'][i]['upperRange'], data['data'][z]['cannabinoidInformation'][i]['unitOfMeasure'])


main()
