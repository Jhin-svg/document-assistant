"""Hand-written word lists, because Faker has no perfume or Bahrain data.

Every company name here is invented.
"""

BUYER = {
    "name_en": "Demo Perfume Shop",
    "name_ar": "متجر العطور التجريبي",
    "address_en": "Building 12, Road 3456, Block 999, Manama, Kingdom of Bahrain",
    "address_ar": "مبنى 12، طريق 3456، مجمع 999، المنامة، مملكة البحرين",
}

AREAS = [("Manama", "المنامة"), ("Riffa", "الرفاع"), ("Muharraq", "المحرق"),
         ("Isa Town", "مدينة عيسى"), ("Sitra", "سترة"), ("Hamad Town", "مدينة حمد"),
         ("Budaiya", "البديع")]

# key: (English name, Arabic name, invoice number prefix, product group)
SUPPLIERS = {
    "glass": ("Glimmerquill Glass Trading", "مؤسسة جليمركويل لتجارة الزجاج", "GQ", "glass"),
    "oils": ("Oudwhistle Oils Co.", "شركة أودويسل للزيوت العطرية", "OW", "oils"),
    "star": ("Pomegranate Star Trading", "مؤسسة نجمة الرمان للتجارة", "PS", "incense"),
    "stars": ("Pomegranate Stars Trading", "مؤسسة نجوم الرمان للتجارة", "PSS", "tools"),
    "falcon": ("Velvet Falcon Packaging", "شركة الصقر المخملي للتغليف", "VF", "packaging"),
    "alcohol": ("Saffronkite Solvent Supplies", "مؤسسة طائرة الزعفران لمستلزمات المذيبات", "SK", "alcohol"),
    "print": ("Paperlantern Print House", "دار الفانوس الورقي للطباعة", "PL", "labels"),
}

# The shop lease is with a landlord, who is not a supplier.
LANDLORD = ("Coralpebble Test Properties", "شركة حصاة المرجان التجريبية للعقارات")

# group: [(English, Arabic, lowest price, highest price in fils, fewest, most)]
PRODUCTS = {
    "glass": [
        ("Clear glass perfume bottle 50 ml", "زجاجة عطر شفافة 50 مل", 180, 450, 50, 400),
        ("Amber glass bottle 30 ml", "زجاجة كهرمانية 30 مل", 150, 380, 50, 400),
        ("Crystal tola bottle 12 ml", "قارورة تولة كريستالية 12 مل", 350, 900, 20, 200),
        ("Gold spray cap", "غطاء رذاذ ذهبي", 60, 140, 100, 500),
    ],
    "oils": [
        ("Oud oil blend (100 ml)", "خلطة دهن العود (100 مل)", 18000, 45000, 2, 12),
        ("White musk oil (500 ml)", "زيت المسك الأبيض (500 مل)", 9000, 16000, 2, 10),
        ("Rose oil concentrate (250 ml)", "مركز زيت الورد (250 مل)", 12000, 24000, 1, 8),
        ("Amber oil (250 ml)", "زيت العنبر (250 مل)", 7000, 15000, 2, 10),
    ],
    "incense": [
        ("Bakhoor chips (250 g)", "رقائق البخور (250 غم)", 3500, 8000, 5, 30),
        ("Charcoal discs (box)", "أقراص الفحم (علبة)", 600, 1200, 10, 60),
        ("Incense burner, ceramic", "مبخرة خزفية", 2000, 5500, 3, 25),
    ],
    "tools": [
        ("Glass dropper 5 ml", "قطارة زجاجية 5 مل", 80, 200, 50, 300),
        ("Small funnel set", "طقم أقماع صغيرة", 700, 1800, 5, 30),
        ("Tester paper strips (pack)", "شرائط اختبار العطر (رزمة)", 900, 2200, 5, 40),
    ],
    "packaging": [
        ("Rigid gift box, black", "علبة هدايا صلبة سوداء", 350, 950, 50, 300),
        ("Velvet pouch", "كيس مخملي", 150, 400, 50, 300),
        ("Paper carry bag", "كيس ورقي بمقبض", 90, 220, 100, 500),
    ],
    "alcohol": [
        ("Perfumer's alcohol base (20 L)", "كحول أساس للعطور (20 لترًا)", 22000, 34000, 1, 8),
        ("Fixative solution (1 L)", "محلول مثبت للعطر (1 لتر)", 4000, 9000, 2, 12),
    ],
    "labels": [
        ("Printed bottle labels (roll of 500)", "ملصقات قوارير مطبوعة (لفة من 500)", 6000, 14000, 2, 12),
        ("Leaflet inserts (pack of 250)", "نشرات داخلية (رزمة من 250)", 3000, 7500, 2, 10),
        ("Gift box stickers (sheet set)", "ملصقات علب الهدايا (طقم)", 1500, 4000, 5, 20),
    ],
}
