import re

CATEGORIES = [
    ("beeda", "Beeda Varieties"),
    ("icecream", "Ice Cream"),
    ("kids", "Kids Special"),
    ("traditional", "Traditional Items"),
    ("drinks", "Welcome Drinks"),
    ("fruits", "Fruits"),
    ("specialfruits", "Special Fruits"),
]

BEEDA = ['Sada Beeda', 'Sweet Beeda', 'Banaras Beeda', 'Calcutta Beeda', 'Magai Beeda',
         'Jodi Magai Beeda', 'Chocolate Beeda', 'Karjoora Beeda', 'Pan Shot']
KIDS = ['Popcorn', 'Cotton Candy', 'Ice Gola', 'Chocolate Fountain', 'Sweet Corn Masala']
TRADITIONAL = ['Khova', 'Khalakand', 'Paneer', 'Mushroom', 'Green Peas', 'Sweet Corn', 'Baby Corn',
               'Milk Cream', 'Cooking Butter', 'Ghee', 'Milk Maid', 'French Fries']
SCOOP = ['Vanilla', 'Strawberry', 'Butterscotch', 'Orange', 'Pineapple', 'Custard Apple', 'Jackfruit',
         'Mango', 'Chikoo', 'Chocolate', 'Guava', 'Black Currant', 'Kiwi', 'Karjura', 'Pista',
         'Tutti Frutti', 'Anjoora', 'Badam', 'Dry Fruits', '2 in 1']
CUP = ['Vanilla', 'Strawberry', 'Butterscotch', 'Orange', 'Pineapple', 'Custard Apple', 'Jackfruit']
DRINKS = ['Fruit Punch', 'Milk Fruit Punch', 'Ginger Fruit Punch', 'Rose Milk', 'Cold Badam Milk',
          'Cold Pista Milk', 'Falooda Rose Milk', 'Pudina Lemon Juice', 'Lemon Juice', 'Pineapple Juice',
          'Watermelon Juice', 'Karabooja Juice', 'Grape Juice', 'Apple Juice', 'Orange Juice',
          'Moosambi Juice', 'Mango Juice', 'Cocktail Juice', 'Nannari Juice', 'Pulpi Grape Juice',
          'Kokum Juice', 'Sugarcane Juice', 'Tender Coconut', 'Tender Coconut Juice', 'Jaljira',
          'Jeera Masala Soda', 'Lemon Soda']
FRUITS = ['Apple', 'Pineapple', 'Sapota', 'Seedless Grapes', 'Black Grapes', 'Guava', 'Papaya',
          'Watermelon', 'Musk Melon']
SPECIAL_FRUITS = ['Kashmiri Apple', 'Green Apple', 'Australian Apple', 'Australian Grapes', 'Kiwi',
                  'Pears', 'Anjoora', 'Lichi', 'Strawberry', 'Cherry', 'Red Guava']


def _slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def build_seed_items():
    items = []

    def add(category, names, subcategory=None):
        for name in names:
            parts = [category] + ([_slug(subcategory)] if subcategory else []) + [_slug(name)]
            item_id = "-".join(parts)
            items.append({
                "id": item_id,
                "name": name,
                "category": category,
                "subcategory": subcategory,
                "image": f"/menu/{item_id}.webp",
                "price": None,
                "available": True,
            })

    add("beeda", BEEDA)
    add("icecream", SCOOP, "Scoop & Slice")
    add("icecream", CUP, "Cup")
    add("kids", KIDS)
    add("traditional", TRADITIONAL)
    add("drinks", DRINKS)
    add("fruits", FRUITS)
    add("specialfruits", SPECIAL_FRUITS)
    for i, item in enumerate(items):
        item["sort"] = i
    return items
