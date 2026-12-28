"""Contract wording. Each clause is hand-written; {names} are filled from the facts.

A clause is (terms it states, English heading, English text, Arabic heading,
Arabic text). Its number is its position in the list, starting at 1.
"""

SUPPLY = [
    ([], "Parties",
     "This Agreement is made on {signed_date} between {name}, VAT number {vat}, of {address} (the \"Supplier\"), and {buyer}, of {buyer_address} (the \"Buyer\"). Its reference is {reference} and it takes effect on {effective_date}.",
     "طرفا الاتفاقية",
     "أُبرمت هذه الاتفاقية بتاريخ {signed_date} بين {name}، ورقمها الضريبي {vat}، وعنوانها {address} (ويُشار إليها بـ«المورِّد»)، و{buyer}، وعنوانه {buyer_address} (ويُشار إليه بـ«المشتري»). رقم الاتفاقية المرجعي {reference}، ويبدأ العمل بها من {effective_date}."),
    ([], "Definitions",
     "\"Products\" means the goods listed in Clause 3. \"Purchase Order\" means a written order sent by the Buyer, including by email. \"Working Day\" means any day other than Friday, Saturday or an official holiday in the Kingdom of Bahrain.",
     "التعريفات",
     "يقصد بـ«المنتجات» البضائع المبينة في المادة 3، وبـ«أمر الشراء» الطلب المكتوب الذي يرسله المشتري ولو بالبريد الإلكتروني، وبـ«يوم العمل» كل يوم عدا الجمعة والسبت والعطلات الرسمية في مملكة البحرين."),
    ([], "Scope of supply",
     "The Supplier shall supply the following Products as ordered by the Buyer from time to time: {products}. This Agreement does not oblige the Buyer to order any minimum quantity.",
     "نطاق التوريد",
     "يلتزم المورِّد بتوريد المنتجات الآتية بحسب ما يطلبه المشتري من وقت لآخر: {products}. ولا تُلزم هذه الاتفاقية المشتري بطلب حد أدنى من الكميات."),
    (["delivery_days"], "Orders and delivery",
     "The Supplier shall confirm each Purchase Order within two Working Days. The Supplier shall deliver the Products to the Buyer's shop within {delivery_days} days of the date of the Purchase Order.",
     "الطلبات والتسليم",
     "يؤكد المورِّد استلام كل أمر شراء خلال يومي عمل. ويلتزم بتسليم المنتجات في محل المشتري خلال {delivery_days} من تاريخ أمر الشراء."),
    (["price_change_notice_days"], "Prices and price changes",
     "Prices are stated in Bahraini dinars and exclude VAT. The Supplier may change its prices only by giving the Buyer written notice at least {price_change_notice_days} days before the new prices apply. Orders already confirmed keep the old prices.",
     "الأسعار وتعديلها",
     "تُحدَّد الأسعار بالدينار البحريني ولا تشمل ضريبة القيمة المضافة. ولا يجوز للمورِّد تعديل أسعاره إلا بإخطار كتابي يوجَّه إلى المشتري قبل {price_change_notice_days} على الأقل من تاريخ سريان الأسعار الجديدة. وتبقى الطلبات المؤكدة سابقًا على أسعارها القديمة."),
    (["payment_days"], "Payment terms",
     "The Supplier shall issue a tax invoice for each delivery. The Buyer shall pay each undisputed invoice within {payment_days} days of the invoice date, by bank transfer, cheque or cash.",
     "شروط السداد",
     "يصدر المورِّد فاتورة ضريبية عن كل عملية تسليم. ويلتزم المشتري بسداد كل فاتورة غير متنازع عليها خلال {payment_days} من تاريخ الفاتورة، بالتحويل المصرفي أو بشيك أو نقدًا."),
    ([], "Inspection and defective goods",
     "The Buyer shall inspect each delivery and report visible damage or shortage within seven days. The Supplier shall replace defective Products at its own cost, including the cost of transport.",
     "الفحص والبضائع المعيبة",
     "يفحص المشتري كل شحنة ويُبلغ عن أي تلف ظاهر أو نقص خلال سبعة أيام. ويستبدل المورِّد المنتجات المعيبة على نفقته، بما في ذلك تكاليف النقل."),
    (["late_penalty_percent", "penalty_cap_percent"], "Late delivery penalty",
     "If a delivery is late, the Supplier shall pay a penalty of {late_penalty_percent} of the value of the delayed order for each full week of delay. The total penalty for one order shall not exceed {penalty_cap_percent} of its value.",
     "غرامة التأخير في التسليم",
     "إذا تأخر التسليم، يدفع المورِّد غرامة قدرها {late_penalty_percent} من قيمة الطلب المتأخر عن كل أسبوع تأخير كامل، على ألا يتجاوز مجموع الغرامة للطلب الواحد {penalty_cap_percent} من قيمته."),
    (["exclusivity"], "Exclusivity",
     "{exclusivity}",
     "الحصرية",
     "{exclusivity}"),
    ([], "Confidentiality",
     "Each party shall keep confidential the prices, formulas, customer information and other business information it receives from the other. This duty continues for two years after the Agreement ends.",
     "السرية",
     "يلتزم كل طرف بالحفاظ على سرية ما يتلقاه من الطرف الآخر من أسعار وتركيبات وبيانات عملاء ومعلومات تجارية أخرى. ويستمر هذا الالتزام مدة سنتين بعد انتهاء الاتفاقية."),
    (["termination_notice_days"], "Term and termination",
     "This Agreement runs for one year and renews automatically for further periods of one year. Either party may end it by giving {termination_notice_days} days' written notice to the other. Ending the Agreement does not cancel amounts already due.",
     "مدة الاتفاقية وإنهاؤها",
     "مدة هذه الاتفاقية سنة واحدة، وتتجدد تلقائيًا لمدد مماثلة. ويجوز لأي من الطرفين إنهاؤها بإخطار كتابي يوجَّه إلى الطرف الآخر قبل {termination_notice_days} من تاريخ الإنهاء. ولا يؤثر الإنهاء في المبالغ المستحقة قبله."),
    ([], "Force majeure",
     "Neither party is liable for a delay caused by events beyond its reasonable control, such as fire, flood or government action, provided it informs the other party within five Working Days.",
     "القوة القاهرة",
     "لا يُسأل أي من الطرفين عن تأخير سببه ظروف خارجة عن إرادته المعقولة، كالحريق أو الفيضان أو قرارات السلطات، بشرط أن يُخطر الطرف الآخر خلال خمسة أيام عمل."),
    ([], "Governing law and disputes",
     "This Agreement is governed by the laws of the Kingdom of Bahrain. The parties shall first try to settle any dispute amicably; failing that, the courts of Bahrain have jurisdiction.",
     "القانون الواجب التطبيق وتسوية المنازعات",
     "تخضع هذه الاتفاقية لقوانين مملكة البحرين. ويسعى الطرفان أولًا إلى تسوية أي نزاع وديًا، فإن تعذر ذلك اختصت به محاكم البحرين."),
    ([], "Notices",
     "Notices under this Agreement shall be in writing. Notices to the Supplier are sent to {email}; notices to the Buyer are sent to {buyer_email}.",
     "الإخطارات",
     "تكون الإخطارات بموجب هذه الاتفاقية كتابية، وتُرسل إلى المورِّد على {email}، وإلى المشتري على {buyer_email}."),
]

LEASE = [
    ([], "Parties",
     "This Lease is made on {signed_date} between {name}, VAT number {vat}, of {address} (the \"Landlord\"), and {buyer}, of {buyer_address} (the \"Tenant\"). Its reference is {reference}.",
     "طرفا العقد",
     "أُبرم عقد الإيجار هذا بتاريخ {signed_date} بين {name}، ورقمها الضريبي {vat}، وعنوانها {address} (ويُشار إليها بـ«المؤجِّر»)، و{buyer}، وعنوانه {buyer_address} (ويُشار إليه بـ«المستأجر»). رقم العقد المرجعي {reference}."),
    ([], "Premises",
     "The Landlord lets to the Tenant shop unit 4 on the ground floor of Building 12, Road 3456, Block 999, Manama, with an area of about 60 square metres (the \"Premises\").",
     "العين المؤجرة",
     "أجَّر المؤجِّر للمستأجر المحل رقم 4 في الطابق الأرضي من المبنى 12، طريق 3456، مجمع 999، المنامة، ومساحته نحو 60 مترًا مربعًا (ويُشار إليه بـ«العين المؤجرة»)."),
    (["lease_months"], "Term",
     "The term of this Lease is {lease_months} months, starting on {effective_date}. It may be renewed by written agreement of both parties.",
     "مدة الإيجار",
     "مدة هذا العقد {lease_months} تبدأ من {effective_date}، ويجوز تجديده باتفاق كتابي بين الطرفين."),
    ([], "Permitted use",
     "The Tenant shall use the Premises only as a shop for selling perfumes, incense and related goods, and shall hold all licences needed for that activity.",
     "الغرض من الإيجار",
     "لا يستعمل المستأجر العين المؤجرة إلا محلًا لبيع العطور والبخور وما يتصل بها، ويلتزم باستخراج جميع التراخيص اللازمة لهذا النشاط."),
    (["monthly_rent", "rent_due_day"], "Rent",
     "The monthly rent is BHD {monthly_rent}. The Tenant shall pay it in advance on or before day {rent_due_day} of each month.",
     "الأجرة",
     "الأجرة الشهرية {monthly_rent} دينار بحريني، يدفعها المستأجر مقدمًا في موعد أقصاه اليوم {rent_due_day} من كل شهر."),
    (["security_deposit"], "Security deposit",
     "The Tenant shall pay a security deposit of BHD {security_deposit} on signing. The Landlord shall return it within 30 days after the Premises are handed back, less the cost of any damage beyond normal wear.",
     "مبلغ التأمين",
     "يدفع المستأجر عند التوقيع مبلغ تأمين قدره {security_deposit} دينار بحريني، ويرده المؤجِّر خلال 30 يومًا من تسليم العين المؤجرة، بعد خصم تكلفة أي ضرر يتجاوز الاستعمال المعتاد."),
    (["late_fee"], "Late payment",
     "If rent remains unpaid seven days after it is due, the Tenant shall pay a late fee of BHD {late_fee} for that month, in addition to the rent.",
     "التأخر في السداد",
     "إذا لم تُدفع الأجرة خلال سبعة أيام من تاريخ استحقاقها، التزم المستأجر بغرامة تأخير قدرها {late_fee} دينار بحريني عن ذلك الشهر، إضافةً إلى الأجرة."),
    ([], "Utilities",
     "The Tenant shall pay the electricity, water, telephone and internet charges of the Premises. The Landlord shall pay the charges of the common areas.",
     "المرافق",
     "يتحمل المستأجر رسوم الكهرباء والماء والهاتف والإنترنت الخاصة بالعين المؤجرة، ويتحمل المؤجِّر رسوم المرافق المشتركة."),
    ([], "Maintenance",
     "The Tenant shall keep the interior clean and in good condition. The Landlord is responsible for structural repairs, the roof and the main water and electricity lines.",
     "الصيانة",
     "يحافظ المستأجر على نظافة المحل من الداخل وسلامته، ويتولى المؤجِّر إصلاحات الهيكل الإنشائي والسقف وخطوط الماء والكهرباء الرئيسية."),
    (["exclusivity"], "Exclusive use",
     "{exclusivity}",
     "حصرية النشاط",
     "{exclusivity}"),
    ([], "Alterations and signs",
     "The Tenant shall not make structural changes without the Landlord's written consent. It may fix a shop sign that complies with municipal rules.",
     "التعديلات واللافتات",
     "لا يجري المستأجر تعديلات إنشائية إلا بموافقة كتابية من المؤجِّر، وله أن يضع لافتة للمحل تتفق مع اشتراطات البلدية."),
    (["termination_notice_days"], "Early termination",
     "Either party may end this Lease before its term expires by giving {termination_notice_days} days' written notice to the other.",
     "الإنهاء المبكر",
     "يجوز لأي من الطرفين إنهاء العقد قبل انتهاء مدته بإخطار كتابي يوجَّه إلى الطرف الآخر قبل {termination_notice_days} من تاريخ الإنهاء."),
    ([], "Governing law",
     "This Lease is governed by the laws of the Kingdom of Bahrain. If the English and Arabic texts differ, the Arabic text prevails.",
     "القانون الواجب التطبيق",
     "يخضع هذا العقد لقوانين مملكة البحرين. وإذا اختلف النصان العربي والإنجليزي، فالعبرة بالنص العربي."),
]

AMENDMENT = [
    ([], "Parties",
     "", "طرفا الملحق",
     "أُبرم هذا الملحق بتاريخ {signed_date} بين {name}، ورقمها الضريبي {vat}، وعنوانها {address} (ويُشار إليها بـ«المورِّد»)، و{buyer}، وعنوانه {buyer_address} (ويُشار إليه بـ«المشتري»). رقم الملحق المرجعي {reference}."),
    ([], "Background",
     "", "تمهيد",
     "أبرم الطرفان اتفاقية توريد رقمها المرجعي {original_reference} بتاريخ {original_signed_date} (ويُشار إليها بـ«الاتفاقية الأصلية»). وقد رغب الطرفان في تعديل شروط السداد الواردة في المادة 6 منها، واتفقا على ما يأتي. ويُعد هذا التمهيد جزءًا لا يتجزأ من الملحق."),
    (["old_payment_days", "payment_days", "effective_date"], "Amended payment terms",
     "", "تعديل شروط السداد",
     "اعتبارًا من {effective_date}، تُعدَّل مهلة السداد المنصوص عليها في المادة 6 من الاتفاقية الأصلية من {old_payment_days} إلى {payment_days} من تاريخ الفاتورة. ويلتزم المشتري بسداد كل فاتورة غير متنازع عليها خلال المهلة الجديدة."),
    ([], "Transitional provision",
     "", "حكم انتقالي",
     "تسري المهلة الجديدة على الفواتير الصادرة في تاريخ سريان هذا الملحق أو بعده. أما الفواتير الصادرة قبل ذلك التاريخ فتبقى خاضعة للمهلة المحددة في الاتفاقية الأصلية."),
    ([], "No other changes",
     "", "عدم المساس بباقي الأحكام",
     "تبقى جميع أحكام الاتفاقية الأصلية الأخرى، بما فيها الأسعار ومواعيد التسليم وغرامة التأخير ومدة الإخطار بالإنهاء، نافذةً دون أي تغيير."),
    ([], "Order of precedence",
     "", "أولوية التطبيق",
     "إذا تعارض حكم في هذا الملحق مع حكم في الاتفاقية الأصلية، كانت الأولوية لحكم هذا الملحق في حدود ذلك التعارض."),
    ([], "Representations",
     "", "الإقرارات",
     "يقر كل طرف بأن ممثله الموقِّع على هذا الملحق مخوَّل بالتوقيع نيابةً عنه، وبأنه اطلع على أحكامه وقبلها."),
    ([], "Entire amendment",
     "", "شمول الملحق",
     "يمثل هذا الملحق كامل ما اتفق عليه الطرفان بشأن تعديل شروط السداد، ويحل محل أي تفاهم شفهي أو مكتوب سابق في هذا الشأن."),
    ([], "Copies",
     "", "النسخ",
     "حُرر هذا الملحق من نسختين أصليتين، بيد كل طرف نسخة منهما للعمل بموجبها."),
    ([], "Governing law",
     "", "القانون الواجب التطبيق",
     "يخضع هذا الملحق لقوانين مملكة البحرين، وتختص محاكم البحرين بنظر أي نزاع ينشأ عنه."),
]

CLAUSES = {"supply": SUPPLY, "lease": LEASE, "amendment": AMENDMENT}

# How many clauses go on each page. Fixed page breaks mean every clause's page is known.
CLAUSES_PER_PAGE = {
    ("supply", "en"): [8, 6],
    ("supply", "ar"): [8, 6],
    ("lease", "bi"): [5, 5, 3],
    ("amendment", "ar"): [5, 5],
}

TITLES = {
    "supply": ("Supply Agreement", "اتفاقية توريد"),
    "lease": ("Shop Lease Agreement", "عقد إيجار محل تجاري"),
    "amendment": ("Amendment to Supply Agreement", "ملحق تعديل اتفاقية التوريد"),
}

EXCLUSIVITY = {
    ("supply", "exclusive"): (
        "This Agreement is exclusive: the Supplier shall not supply the same Products to any other perfume retailer in the Kingdom of Bahrain while it is in force.",
        "هذه الاتفاقية حصرية: لا يجوز للمورِّد توريد المنتجات ذاتها إلى أي بائع عطور آخر في مملكة البحرين طوال مدة سريانها."),
    ("supply", "non-exclusive"): (
        "This Agreement is non-exclusive: the Buyer may buy from other suppliers and the Supplier may sell to other customers.",
        "هذه الاتفاقية غير حصرية: يجوز للمشتري الشراء من مورِّدين آخرين، ويجوز للمورِّد البيع لعملاء آخرين."),
    ("lease", "exclusive"): (
        "The Landlord shall not let any other unit in the same building to a business that sells perfumes while this Lease is in force.",
        "يلتزم المؤجِّر بعدم تأجير أي محل آخر في المبنى ذاته لنشاط يبيع العطور طوال مدة هذا العقد."),
}


def locate(kind, language, term):
    """Return (clause number, page number) where a contract states a term."""
    number = next(n for n, clause in enumerate(CLAUSES[kind], 1) if term in clause[0])
    last_on_page = 0
    for page, count in enumerate(CLAUSES_PER_PAGE[(kind, language)], 1):
        last_on_page += count
        if number <= last_on_page:
            return number, page
    raise ValueError(f"cannot tell which page holds {term} of the {kind} contract")
