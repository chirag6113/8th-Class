"""Explains common lab values. Nothing that is uploaded is stored.

A value is only compared with a range when its unit is understood, or when the
report prints its own range. Otherwise we say we cannot compare it.
Typical adult ranges follow widely used references (see MedlinePlus lab tests);
laboratories differ, so a range printed on the report always wins.
"""
import re

from ..data.symptoms import L

SOURCE = ("MedlinePlus", "https://medlineplus.gov/lab-tests/")

# low/high are typical adult limits in the base unit (None = no limit on that side).
# units: accepted spelling -> multiplier into the base unit. urgent: values needing same-day contact.
TESTS = {
    "hba1c": dict(names=r"hba1c|hb\s?a1c|glycated ha?emoglobin|glycosylated ha?emoglobin", label=L("HbA1c", "एचबीए1सी", "एचबीए1सी"), base="%", units={"%": 1}, low=None, high=5.6, urgent=(None, None),
                  about=L("Average blood sugar over the last two to three months.", "पिछले दो-तीन महीनों की औसत ब्लड शुगर।", "मागील दोन-तीन महिन्यांची सरासरी रक्तातील साखर.")),
    "mchc": dict(names=r"mchc|mean corpuscular ha?emoglobin concentration", label=L("MCHC", "एमसीएचसी", "एमसीएचसी"), base="g/dL", units={"g/dl": 1, "%": 1}, low=32, high=36, urgent=(None, None),
                 about=L("How concentrated the haemoglobin is inside red cells.", "लाल कोशिकाओं में हीमोग्लोबिन की सघनता।", "लाल पेशींमधील हिमोग्लोबिनचे प्रमाण.")),
    "mch": dict(names=r"mch|mean corpuscular ha?emoglobin", label=L("MCH", "एमसीएच", "एमसीएच"), base="pg", units={"pg": 1}, low=27, high=33, urgent=(None, None),
                about=L("The amount of haemoglobin in each red cell.", "हर लाल कोशिका में हीमोग्लोबिन की मात्रा।", "प्रत्येक लाल पेशीतील हिमोग्लोबिनचे प्रमाण.")),
    "haemoglobin": dict(names=r"ha?emoglobin|\bhgb|\bhb", label=L("Haemoglobin", "हीमोग्लोबिन", "हिमोग्लोबिन"), base="g/dL", units={"g/dl": 1, "gm/dl": 1, "gms/dl": 1, "gm%": 1, "g%": 1, "g/l": 0.1}, low=12, high=17.5, urgent=(7, None),
                        about=L("The protein in red blood cells that carries oxygen. Usual limits are a little lower for women than men.", "लाल रक्त कोशिकाओं का प्रोटीन जो ऑक्सीजन ले जाता है। महिलाओं की सामान्य सीमा पुरुषों से थोड़ी कम होती है।", "ऑक्सिजन वाहून नेणारे लाल रक्तपेशींतील प्रथिन. महिलांची सामान्य मर्यादा पुरुषांपेक्षा थोडी कमी असते.")),
    "wbc": dict(names=r"\bwbc|white blood cells?|total leu[ck]ocyte count|\btlc|leu[ck]ocytes?", label=L("White blood cells", "श्वेत रक्त कोशिकाएँ", "पांढऱ्या रक्तपेशी"), base="/µL", units={"/ul": 1, "/cumm": 1, "cells/ul": 1, "cells/cumm": 1, "/mm3": 1, "10^3/ul": 1000, "x10^3/ul": 1000, "k/ul": 1000, "10^9/l": 1000, "x10^9/l": 1000, "thou/ul": 1000}, low=4000, high=11000, urgent=(1500, 30000),
                about=L("Cells that fight infection.", "संक्रमण से लड़ने वाली कोशिकाएँ।", "संसर्गाशी लढणाऱ्या पेशी.")),
    "platelets": dict(names=r"platelets?", label=L("Platelets", "प्लेटलेट्स", "प्लेटलेट्स"), base="/µL", units={"/ul": 1, "/cumm": 1, "cells/ul": 1, "cells/cumm": 1, "/mm3": 1, "10^3/ul": 1000, "x10^3/ul": 1000, "k/ul": 1000, "10^9/l": 1000, "x10^9/l": 1000, "thou/ul": 1000, "lakh/cumm": 100000, "lakhs/cumm": 100000, "lakh/ul": 100000, "lakhs/ul": 100000, "lac/cumm": 100000, "lakh": 100000, "lakhs": 100000}, low=150000, high=450000, urgent=(50000, 1000000),
                      about=L("Cells that help blood to clot. They can fall during dengue.", "खून को जमने में मदद करने वाली कोशिकाएँ। डेंगू में ये घट सकती हैं।", "रक्त गोठण्यास मदत करणाऱ्या पेशी. डेंग्यूमध्ये त्या कमी होऊ शकतात.")),
    "rbc": dict(names=r"\brbc(?: count)?|red blood cells?", label=L("Red blood cells", "लाल रक्त कोशिकाएँ", "लाल रक्तपेशी"), base="million/µL", units={"million/ul": 1, "million/cumm": 1, "mill/cumm": 1, "mill/ul": 1, "millions/cumm": 1, "10^6/ul": 1, "x10^6/ul": 1, "10^12/l": 1, "x10^12/l": 1}, low=4.0, high=6.0, urgent=(None, None),
                about=L("Cells that carry oxygen around the body.", "शरीर में ऑक्सीजन पहुँचाने वाली कोशिकाएँ।", "शरीरभर ऑक्सिजन पोहोचवणाऱ्या पेशी.")),
    "mcv": dict(names=r"\bmcv|mean corpuscular volume", label=L("MCV", "एमसीवी", "एमसीव्ही"), base="fL", units={"fl": 1}, low=80, high=100, urgent=(None, None),
                about=L("The average size of red blood cells.", "लाल रक्त कोशिकाओं का औसत आकार।", "लाल रक्तपेशींचा सरासरी आकार.")),
    "esr": dict(names=r"\besr|erythrocyte sedimentation rate", label=L("ESR", "ईएसआर", "ईएसआर"), base="mm/hr", units={"mm/hr": 1, "mm/h": 1, "mm/1hr": 1, "mm": 1}, low=None, high=20, urgent=(None, None),
                about=L("A general sign of inflammation. It rises with age.", "सूजन का सामान्य संकेत। उम्र के साथ बढ़ता है।", "दाह असल्याचे सामान्य लक्षण. वयानुसार वाढते.")),
    "crp": dict(names=r"\bcrp|c[- ]reactive protein", label=L("CRP", "सीआरपी", "सीआरपी"), base="mg/L", units={"mg/l": 1, "mg/dl": 10}, low=None, high=10, urgent=(None, 100),
                about=L("Rises when there is inflammation or infection.", "सूजन या संक्रमण में बढ़ता है।", "दाह किंवा संसर्ग असताना वाढते.")),
    "glucose_fasting": dict(names=r"(?:fasting (?:blood |plasma )?(?:glucose|sugar))|(?:(?:blood |plasma )?(?:glucose|sugar)[ ,(-]*fasting\)?)|\bfbs|\bfbg", label=L("Fasting blood sugar", "खाली पेट ब्लड शुगर", "उपाशीपोटी रक्तातील साखर"), base="mg/dL", units={"mg/dl": 1, "mg%": 1, "mmol/l": 18.0}, low=70, high=99, urgent=(54, 300),
                            about=L("Sugar in the blood after not eating overnight.", "रात भर न खाने के बाद खून में शुगर।", "रात्रभर न खाल्ल्यानंतर रक्तातील साखर.")),
    "glucose_after": dict(names=r"post ?prandial[ a-z]*|(?:random (?:blood |plasma )?(?:glucose|sugar))|(?:(?:blood |plasma )?(?:glucose|sugar)[ ,(-]*(?:random|pp)\)?)|\bppbs|\brbs", label=L("Blood sugar (random or after food)", "ब्लड शुगर (रैंडम या खाने के बाद)", "रक्तातील साखर (रँडम किंवा जेवणानंतर)"), base="mg/dL", units={"mg/dl": 1, "mg%": 1, "mmol/l": 18.0}, low=70, high=140, urgent=(54, 300),
                          about=L("Sugar in the blood during the day or after a meal.", "दिन में या भोजन के बाद खून में शुगर।", "दिवसा किंवा जेवणानंतर रक्तातील साखर.")),
    "ldl": dict(names=r"\bldl(?:[- ]?c(?:holesterol)?| cholesterol)?", label=L("LDL cholesterol", "एलडीएल कोलेस्ट्रॉल", "एलडीएल कोलेस्टेरॉल"), base="mg/dL", units={"mg/dl": 1, "mmol/l": 38.67}, low=None, high=100, urgent=(None, None),
                about=L("Often called “bad” cholesterol because it can build up in arteries.", "इसे अक्सर “खराब” कोलेस्ट्रॉल कहते हैं, क्योंकि यह धमनियों में जम सकता है।", "याला अनेकदा “वाईट” कोलेस्टेरॉल म्हणतात, कारण ते धमन्यांत साचू शकते.")),
    "hdl": dict(names=r"\bhdl(?:[- ]?c(?:holesterol)?| cholesterol)?", label=L("HDL cholesterol", "एचडीएल कोलेस्ट्रॉल", "एचडीएल कोलेस्टेरॉल"), base="mg/dL", units={"mg/dl": 1, "mmol/l": 38.67}, low=40, high=None, urgent=(None, None),
                about=L("Often called “good” cholesterol. Higher is usually better.", "इसे अक्सर “अच्छा” कोलेस्ट्रॉल कहते हैं। अधिक होना आमतौर पर बेहतर है।", "याला अनेकदा “चांगले” कोलेस्टेरॉल म्हणतात. जास्त असणे सहसा चांगले.")),
    "cholesterol": dict(names=r"total cholesterol|cholesterol[ ,-]*total|serum cholesterol", label=L("Total cholesterol", "कुल कोलेस्ट्रॉल", "एकूण कोलेस्टेरॉल"), base="mg/dL", units={"mg/dl": 1, "mmol/l": 38.67}, low=None, high=200, urgent=(None, None),
                        about=L("All the cholesterol in your blood added together.", "खून में कुल कोलेस्ट्रॉल।", "रक्तातील एकूण कोलेस्टेरॉल.")),
    "triglycerides": dict(names=r"triglycerides?", label=L("Triglycerides", "ट्राइग्लिसराइड्स", "ट्रायग्लिसराइड्स"), base="mg/dL", units={"mg/dl": 1, "mmol/l": 88.57}, low=None, high=150, urgent=(None, 1000),
                          about=L("A type of fat in the blood that rises after eating.", "खून में एक प्रकार की वसा जो खाने के बाद बढ़ती है।", "रक्तातील चरबीचा एक प्रकार जो जेवणानंतर वाढतो.")),
    "creatinine": dict(names=r"creatinine", label=L("Creatinine", "क्रिएटिनिन", "क्रिएटिनिन"), base="mg/dL", units={"mg/dl": 1, "umol/l": 1 / 88.4}, low=0.5, high=1.3, urgent=(None, 4),
                       about=L("A waste product the kidneys remove. It helps show how well they work.", "अपशिष्ट पदार्थ जिसे किडनी निकालती है। इससे किडनी का काम पता चलता है।", "मूत्रपिंड काढून टाकणारा टाकाऊ पदार्थ. मूत्रपिंड कसे काम करतात ते कळते.")),
    "urea": dict(names=r"(?:blood |serum )?urea\b(?! nitrogen)", label=L("Urea", "यूरिया", "युरिया"), base="mg/dL", units={"mg/dl": 1, "mmol/l": 6.006}, low=15, high=45, urgent=(None, 150),
                 about=L("A waste product from protein, cleared by the kidneys.", "प्रोटीन से बना अपशिष्ट, जिसे किडनी साफ़ करती है।", "प्रथिनांपासून तयार होणारा टाकाऊ पदार्थ, जो मूत्रपिंड काढतात.")),
    "alt": dict(names=r"\bsgpt|\balt\b|alanine (?:amino)?transaminase|alanine aminotransferase", label=L("ALT (SGPT)", "एएलटी (एसजीपीटी)", "एएलटी (एसजीपीटी)"), base="U/L", units={"u/l": 1, "iu/l": 1}, low=None, high=45, urgent=(None, 500),
                about=L("A liver enzyme. It rises when the liver is irritated.", "लिवर का एंज़ाइम। लिवर में तकलीफ़ होने पर बढ़ता है।", "यकृतातील विकर. यकृताला त्रास झाल्यास वाढते.")),
    "ast": dict(names=r"\bsgot|\bast\b|aspartate (?:amino)?transaminase|aspartate aminotransferase", label=L("AST (SGOT)", "एएसटी (एसजीओटी)", "एएसटी (एसजीओटी)"), base="U/L", units={"u/l": 1, "iu/l": 1}, low=None, high=40, urgent=(None, 500),
                about=L("An enzyme found in the liver and muscles.", "लिवर और मांसपेशियों में पाया जाने वाला एंज़ाइम।", "यकृत आणि स्नायूंमधील विकर.")),
    "bilirubin": dict(names=r"total bilirubin|bilirubin[ ,-]*total", label=L("Total bilirubin", "कुल बिलीरुबिन", "एकूण बिलिरुबिन"), base="mg/dL", units={"mg/dl": 1, "umol/l": 1 / 17.1}, low=None, high=1.2, urgent=(None, 5),
                      about=L("A yellow pigment cleared by the liver. High levels cause jaundice.", "पीला पदार्थ जिसे लिवर साफ़ करता है। अधिक होने पर पीलिया होता है।", "यकृत काढून टाकणारे पिवळे रंगद्रव्य. जास्त झाल्यास कावीळ होते.")),
    "tsh": dict(names=r"\btsh|thyroid stimulating hormone", label=L("TSH (thyroid)", "टीएसएच (थायरॉइड)", "टीएसएच (थायरॉइड)"), base="µIU/mL", units={"uiu/ml": 1, "miu/l": 1, "miu/ml": 1000, "uiu/l": 0.001}, low=0.4, high=4.5, urgent=(None, None),
                about=L("The signal that tells the thyroid gland how hard to work.", "वह संकेत जो थायरॉइड ग्रंथि को काम की मात्रा बताता है।", "थायरॉइड ग्रंथीला किती काम करायचे ते सांगणारा संकेत.")),
    "vitamin_d": dict(names=r"vitamin[ -]?d3?(?: total)?", label=L("Vitamin D", "विटामिन डी", "जीवनसत्त्व डी"), base="ng/mL", units={"ng/ml": 1, "nmol/l": 0.4006}, low=20, high=100, urgent=(None, 150),
                      about=L("Helps the body use calcium for strong bones.", "मज़बूत हड्डियों के लिए कैल्शियम के उपयोग में मदद करता है।", "मजबूत हाडांसाठी कॅल्शियम वापरण्यास मदत करते.")),
    "vitamin_b12": dict(names=r"vitamin[ -]?b[ -]?12|cyanocobalamin", label=L("Vitamin B12", "विटामिन बी12", "जीवनसत्त्व बी12"), base="pg/mL", units={"pg/ml": 1, "ng/l": 1, "pmol/l": 1.355}, low=200, high=900, urgent=(None, None),
                        about=L("Needed for healthy nerves and blood.", "स्वस्थ नसों और खून के लिए ज़रूरी।", "निरोगी नसा आणि रक्तासाठी आवश्यक.")),
    "sodium": dict(names=r"sodium", label=L("Sodium", "सोडियम", "सोडियम"), base="mmol/L", units={"mmol/l": 1, "meq/l": 1}, low=135, high=145, urgent=(125, 155),
                   about=L("A salt that controls the water balance in your body.", "लवण जो शरीर में पानी का संतुलन रखता है।", "शरीरातील पाण्याचे संतुलन राखणारा क्षार.")),
    "potassium": dict(names=r"potassium", label=L("Potassium", "पोटैशियम", "पोटॅशियम"), base="mmol/L", units={"mmol/l": 1, "meq/l": 1}, low=3.5, high=5.1, urgent=(3.0, 6.0),
                      about=L("A salt that keeps muscles and the heartbeat steady.", "लवण जो मांसपेशियों और धड़कन को स्थिर रखता है।", "स्नायू आणि हृदयाचे ठोके स्थिर ठेवणारा क्षार.")),
}

STATUS = {
    "within": L("Within the usual range.", "सामान्य सीमा में।", "सामान्य मर्यादेत."),
    "low": L("Below the usual range. This has many possible reasons, so ask your doctor what it means for you.", "सामान्य सीमा से कम। इसके कई कारण हो सकते हैं, डॉक्टर से पूछें कि आपके लिए इसका क्या मतलब है।", "सामान्य मर्यादेपेक्षा कमी. याची अनेक कारणे असू शकतात, तुमच्यासाठी याचा अर्थ काय ते डॉक्टरांना विचारा."),
    "high": L("Above the usual range. This has many possible reasons, so ask your doctor what it means for you.", "सामान्य सीमा से अधिक। इसके कई कारण हो सकते हैं, डॉक्टर से पूछें कि आपके लिए इसका क्या मतलब है।", "सामान्य मर्यादेपेक्षा जास्त. याची अनेक कारणे असू शकतात, तुमच्यासाठी याचा अर्थ काय ते डॉक्टरांना विचारा."),
    "urgent": L("Far outside the usual range. Contact a doctor or hospital today about this result.", "सामान्य सीमा से बहुत बाहर। इस परिणाम के लिए आज ही डॉक्टर या अस्पताल से संपर्क करें।", "सामान्य मर्यादेच्या खूप बाहेर. या निकालाबद्दल आजच डॉक्टर किंवा रुग्णालयाशी संपर्क साधा."),
    "unknown": L("We could not read the unit, so we cannot compare this value. Check the range on your report.", "हम इकाई नहीं पढ़ सके, इसलिए तुलना नहीं कर सकते। अपनी रिपोर्ट पर दी सीमा देखें।", "एकक वाचता आले नाही, म्हणून तुलना करता येत नाही. तुमच्या अहवालावरील मर्यादा पाहा."),
}

NUM = r"\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?"
RANGE = re.compile(rf"({NUM})\s*(?:-|–|—|to)\s*({NUM})")
LIMIT = re.compile(rf"(<=?|>=?|up ?to|less than|more than)\s*({NUM})", re.I)
_ALL_UNITS = sorted({u for t in TESTS.values() for u in t["units"]}, key=len, reverse=True)


def _num(s):
    return float(s.replace(",", ""))


def _clean(text):
    text = text.replace("µ", "u").replace("μ", "u").replace("³", "^3").replace("⁶", "^6").replace("⁹", "^9").replace("×", "x")
    text = re.sub(r"\b(10)\s*\*\s*(\d)", r"\1^\2", text)
    text = re.sub(r"\bcu\.?\s?mm\b", "cumm", text, flags=re.I)
    text = re.sub(r"\bmicrol(?:itre|iter)?\b", "ul", text, flags=re.I)
    return re.sub(r"[ \t]+", " ", text)


def _unit(segment, spec):
    seg = re.sub(r"\s*([/^])\s*", r"\1", segment.lower()).strip()
    seg = re.sub(r"x 10", "x10", seg)
    for u in _ALL_UNITS:
        if re.match(re.escape(u) + r"(?![a-z0-9/^])", seg):
            return u if u in spec["units"] else None
    return None


def explain(text):
    text = _clean(text)[:60000]
    hits, taken = [], []
    for key, spec in TESTS.items():           # specific names come first in TESTS
        for m in re.finditer(rf"(?<![a-z])(?:{spec['names']})(?![a-z0-9])", text, re.I):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append(m.span())
                hits.append((m.start(), m.end(), key))
    hits.sort()

    results, seen = [], set()
    for i, (_, end, key) in enumerate(hits):
        if key in seen:
            continue
        stop = min(hits[i + 1][0] if i + 1 < len(hits) else len(text), end + 140)
        segment = re.sub(r"\s+", " ", text[end:stop])
        # Drop notes in brackets right after the name, such as "(25-OH)" or "(Hb)".
        segment = re.sub(r"^\s*(?:\([^)]*\)|\[[^\]]*\])", "", segment)
        m = re.match(rf"[^\d<>]{{0,45}}?(?<![\d.])({NUM})", segment)
        if not m:
            continue
        spec, value, rest = TESTS[key], _num(m[1]), segment[m.end():]
        rest = re.sub(r"^\s*(?:\*|high\b|low\b|h\b|l\b)\s*", " ", rest, flags=re.I)
        unit = _unit(rest, spec)
        printed = RANGE.search(rest)
        low = high = None
        origin = None
        if printed and _num(printed[1]) < _num(printed[2]):
            low, high, origin = _num(printed[1]), _num(printed[2]), "report"
        else:
            limit = LIMIT.search(rest)
            if limit:
                bound, origin = _num(limit[2]), "report"
                if limit[1].lower() in (">", ">=", "more than"):
                    low = bound
                else:
                    high = bound
        if origin is None and unit:
            f = spec["units"][unit]
            low = spec["low"] / f if spec["low"] is not None else None
            high = spec["high"] / f if spec["high"] is not None else None
            origin = "typical"

        status = "unknown"
        if origin:
            status = "low" if low is not None and value < low else "high" if high is not None and value > high else "within"
        if unit:
            base, (lo, hi) = value * spec["units"][unit], spec["urgent"]
            if (lo is not None and base < lo) or (hi is not None and base > hi):
                status = "urgent"
        seen.add(key)
        results.append({"id": key, "label": spec["label"], "about": spec["about"], "value": value, "unit": unit or "",
                        "low": _round(low), "high": _round(high), "rangeFrom": origin, "status": status, "meaning": STATUS[status]})
    results.sort(key=lambda r: ["urgent", "low", "high", "unknown", "within"].index(r["status"]) if r["status"] == "urgent" else 1)
    return results


def _round(x):
    return None if x is None else float(f"{x:.4g}")
