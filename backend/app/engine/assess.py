"""Rule-based symptom assessment. Emergency checks always run before anything else."""
from ..data.redflags import EMERGENCY_CONTACTS, RED_FLAGS, SEVERE_TEMP_HIGH, SEVERE_TEMP_LOW
from ..data.symptoms import L
from .text import find_red_flags

DURATIONS = {"today": 0, "1-2": 1, "3-5": 3, "5+": 6}
SEVERITIES = ("mild", "moderate", "severe")
HISTORY = ("diabetes", "heart", "asthma", "bp", "kidney", "liver", "pregnancy", "immunity", "allergy")
LEVELS = {"self": 0, "doctor": 1, "today": 2}

DISCLAIMER = L("This is health information, not a diagnosis. Only a doctor can tell you what is causing your symptoms.",
               "यह स्वास्थ्य जानकारी है, निदान नहीं। लक्षणों का कारण केवल डॉक्टर बता सकते हैं।",
               "ही आरोग्य माहिती आहे, निदान नाही. लक्षणांचे कारण फक्त डॉक्टर सांगू शकतात.")

REASONS = {
    "severe": L("You described your symptoms as severe.", "आपने लक्षणों को गंभीर बताया है।", "तुम्ही लक्षणे तीव्र असल्याचे सांगितले आहे."),
    "high_temp": L("Your temperature is 39.4°C (103°F) or higher.", "आपका तापमान 39.4°C (103°F) या अधिक है।", "तुमचे तापमान 39.4°C (103°F) किंवा जास्त आहे."),
    "long_fever": L("Your fever has lasted three days or more.", "आपका बुखार तीन दिन या अधिक से है।", "तुमचा ताप तीन दिवस किंवा जास्त काळ आहे."),
    "long": L("Your symptoms have lasted more than five days.", "आपके लक्षण पाँच दिन से अधिक से हैं।", "तुमची लक्षणे पाच दिवसांपेक्षा जास्त काळ आहेत."),
    "baby": L("A baby under one year with a fever needs to be seen today. Under three months, go to a hospital now.", "एक साल से छोटे शिशु को बुखार हो तो आज ही दिखाएँ। तीन महीने से छोटा हो तो अभी अस्पताल जाएँ।", "एक वर्षाखालील बाळाला ताप असल्यास आजच दाखवा. तीन महिन्यांखालील असल्यास आत्ताच रुग्णालयात जा."),
    "child": L("Children under five can become unwell quickly.", "पाँच साल से छोटे बच्चों की हालत जल्दी बिगड़ सकती है।", "पाच वर्षांखालील मुलांची प्रकृती लवकर बिघडू शकते."),
    "older": L("Illness can be more serious from the age of 65.", "65 वर्ष की उम्र से बीमारी अधिक गंभीर हो सकती है।", "65 वर्षांपासून आजार अधिक गंभीर होऊ शकतो."),
    "pregnancy": L("You are pregnant, so a doctor should check your symptoms.", "आप गर्भवती हैं, इसलिए डॉक्टर को लक्षण जाँचने चाहिए।", "तुम्ही गरोदर आहात, म्हणून डॉक्टरांनी लक्षणे तपासावीत."),
    "immunity": L("With weakened immunity, a fever needs same-day care.", "कमज़ोर प्रतिरक्षा में बुखार हो तो उसी दिन इलाज चाहिए।", "कमकुवत प्रतिकारशक्ती असताना ताप आल्यास त्याच दिवशी उपचार आवश्यक."),
    "history": L("You have a long-term health condition.", "आपको लंबे समय की स्वास्थ्य समस्या है।", "तुम्हाला दीर्घकालीन आरोग्य समस्या आहे."),
    "condition": L("One or more of the possible causes needs a doctor's check or a test.", "संभावित कारणों में से एक या अधिक के लिए डॉक्टर की जाँच ज़रूरी है।", "संभाव्य कारणांपैकी एक किंवा अधिकसाठी डॉक्टरांची तपासणी आवश्यक आहे."),
    "unclear": L("Your symptoms do not match a clear pattern in our guide.", "आपके लक्षण हमारी मार्गदर्शिका में किसी स्पष्ट पैटर्न से मेल नहीं खाते।", "तुमची लक्षणे आमच्या मार्गदर्शिकेतील स्पष्ट नमुन्याशी जुळत नाहीत."),
}

LEVEL_TEXT = {
    "self": {"title": L("You can likely look after this at home for now", "अभी घर पर देखभाल संभव लगती है", "सध्या घरी काळजी घेता येईल असे दिसते"),
             "steps": [L("Follow the home care advice below.", "नीचे दी गई घरेलू देखभाल अपनाएँ।", "खालील घरगुती काळजीचा सल्ला पाळा."),
                       L("Check how you feel again in 24 hours.", "24 घंटे बाद फिर देखें कि आप कैसा महसूस करते हैं।", "24 तासांनी पुन्हा तुम्हाला कसे वाटते ते तपासा."),
                       L("See a doctor if you get worse or any advice under “When to see a doctor” applies.", "हालत बिगड़े या “डॉक्टर को कब दिखाएँ” की कोई बात लागू हो तो डॉक्टर से मिलें।", "त्रास वाढल्यास किंवा “डॉक्टरांना कधी दाखवावे” मधील काही लागू झाल्यास डॉक्टरांना भेटा.")]},
    "doctor": {"title": L("Book a visit with a doctor", "डॉक्टर से मिलने का समय लें", "डॉक्टरांची भेट ठरवा"),
               "steps": [L("See a doctor in the next day or two.", "अगले एक-दो दिन में डॉक्टर को दिखाएँ।", "पुढील एक-दोन दिवसांत डॉक्टरांना दाखवा."),
                         L("Note when each symptom started and what you have taken.", "लिखें कि हर लक्षण कब शुरू हुआ और आपने क्या लिया।", "प्रत्येक लक्षण कधी सुरू झाले आणि तुम्ही काय घेतले ते लिहा."),
                         L("Use the home care advice below until then.", "तब तक नीचे दी गई घरेलू देखभाल अपनाएँ।", "तोपर्यंत खालील घरगुती काळजीचा सल्ला पाळा.")]},
    "today": {"title": L("See a doctor today", "आज ही डॉक्टर को दिखाएँ", "आजच डॉक्टरांना दाखवा"),
              "steps": [L("Go to a clinic or hospital today. Do not wait to see if it passes.", "आज ही क्लिनिक या अस्पताल जाएँ। ठीक होने का इंतज़ार न करें।", "आजच क्लिनिक किंवा रुग्णालयात जा. बरे होण्याची वाट पाहू नका."),
                        L("Take someone with you, along with your medicines and this summary.", "किसी को साथ ले जाएँ, और अपनी दवाएँ व यह सारांश भी।", "कोणालातरी सोबत घ्या, तसेच तुमची औषधे आणि हा सारांश."),
                        L("Call 112 if any emergency warning sign appears.", "कोई भी आपात संकेत दिखे तो 112 पर कॉल करें।", "कोणतेही आणीबाणीचे लक्षण दिसल्यास 112 वर कॉल करा.")]},
}

EMERGENCY_STEPS = [
    L("Call 112 now, or 108 for an ambulance.", "अभी 112 पर कॉल करें, या एम्बुलेंस के लिए 108।", "आत्ताच 112 वर कॉल करा, किंवा रुग्णवाहिकेसाठी 108."),
    L("Do not drive yourself. Stay with someone.", "खुद गाड़ी न चलाएँ। किसी के साथ रहें।", "स्वतः गाडी चालवू नका. कोणासोबत तरी राहा."),
    L("Unlock the door and keep your phone with you.", "दरवाज़ा खुला रखें और फ़ोन पास रखें।", "दार उघडे ठेवा आणि फोन जवळ ठेवा."),
    L("Do not eat, drink or take new medicine unless the emergency team tells you to.", "आपात टीम के कहे बिना कुछ न खाएँ, न पिएँ, न नई दवा लें।", "आपत्कालीन पथकाने सांगितल्याशिवाय काही खाऊ-पिऊ नका किंवा नवीन औषध घेऊ नका."),
]
SELF_HARM_STEPS = [
    L("You matter, and help is available right now. Call Tele-MANAS on 14416, free, day or night.", "आप महत्वपूर्ण हैं और मदद अभी उपलब्ध है। टेली-मानस 14416 पर दिन या रात मुफ़्त कॉल करें।", "तुम्ही महत्त्वाचे आहात आणि मदत आत्ता उपलब्ध आहे. टेली-मानस 14416 वर दिवस-रात्र मोफत कॉल करा."),
    L("If you may act on these thoughts, call 112 or go to the nearest hospital.", "यदि आप इन विचारों पर अमल कर सकते हैं, तो 112 पर कॉल करें या नज़दीकी अस्पताल जाएँ।", "या विचारांवर कृती कराल असे वाटत असल्यास 112 वर कॉल करा किंवा जवळच्या रुग्णालयात जा."),
    L("Tell someone near you, and stay with them.", "अपने पास किसी को बताएँ और उनके साथ रहें।", "जवळच्या व्यक्तीला सांगा आणि त्यांच्यासोबत राहा."),
]
TEMP_FLAG = L("Body temperature in a dangerous range", "शरीर का तापमान ख़तरनाक स्तर पर", "शरीराचे तापमान धोकादायक पातळीवर")


def emergency_payload(flags):
    return {
        "type": "emergency",
        "flags": [{"id": f, "label": TEMP_FLAG if f == "temperature" else RED_FLAGS[f]["label"]} for f in flags],
        "steps": (SELF_HARM_STEPS if "self_harm" in flags else []) + ([] if flags == ["self_harm"] else EMERGENCY_STEPS),
        "contacts": EMERGENCY_CONTACTS,
        "disclaimer": DISCLAIMER,
    }


def check_emergency(data):
    flags = [f for f in data.get("redFlags", []) if f in RED_FLAGS]
    flags += find_red_flags(data.get("text", ""))
    symptoms, temp = set(data.get("symptoms", [])), data.get("temperatureC")
    if temp is not None and (temp >= SEVERE_TEMP_HIGH or temp < SEVERE_TEMP_LOW):
        flags.append("temperature")
    if "light_sensitivity" in symptoms and "neck_pain" in symptoms and ("fever" in symptoms or (temp or 0) >= 38):
        flags.append("stiff_neck")
    if {"heartburn", "arm_pain"} <= symptoms:
        flags.append("chest_pain")
    return list(dict.fromkeys(flags))


def rule_matches(rule, symptoms, days):
    if "or" in rule:
        return any(rule_matches(r, symptoms, days) for r in rule["or"])
    return (all(s in symptoms for s in rule.get("all", []))
            and all(len(symptoms & set(group)) >= need for group, need in rule.get("any", []))
            and not symptoms & set(rule.get("none", []))
            and days >= rule.get("min_days", 0))


def _pick(conditions, content, field, limit=6):
    """Round-robin across conditions so each possible cause contributes advice."""
    from ..data.guidance import GENERAL
    lists = [c[field] for c in conditions] or [GENERAL[field]]
    ids = [x[i] for i in range(max(map(len, lists), default=0)) for x in lists if i < len(x)]
    return [{"id": i, "text": content["guidance"][i]["text"]} for i in list(dict.fromkeys(ids))[:limit]]


def assess(data, content):
    """data must already be validated. content is the store's dict of editable text."""
    from ..data.conditions import CONDITIONS
    from ..data.medicines import MEDICINES

    flags = check_emergency(data)
    if flags:
        return emergency_payload(flags)

    symptoms = set(data["symptoms"])
    temp, days, age = data.get("temperatureC"), DURATIONS[data["duration"]], data["age"]
    history = set(data.get("history", []))
    if temp is not None and temp >= 38:
        symptoms.add("fever")
    fever = "fever" in symptoms

    matches = []
    for key, c in CONDITIONS.items():
        if rule_matches(c["rule"], symptoms, days):
            matches.append((key, c, [s for s in c["related"] if s in symptoms]))
    matches.sort(key=lambda m: (-len(m[2]), -LEVELS[m[1]["urgency"]]))
    # Never let the display limit hide something that needs same-day care.
    matches = matches[:4] + [m for m in matches[4:] if m[1]["urgency"] == "today"]

    reasons, level = [], "self"

    def raise_to(new, reason):
        nonlocal level
        if LEVELS[new] > LEVELS[level]:
            level = new
        if reason not in reasons:
            reasons.append(reason)

    if data["severity"] == "severe":
        raise_to("today", "severe")
    if temp is not None and temp >= 39.4:
        raise_to("today", "high_temp")
    if fever and days >= 3:
        raise_to("today", "long_fever")
    if fever and age < 1:
        raise_to("today", "baby")
    elif age < 5:
        raise_to("doctor", "child")
    if age >= 65:
        raise_to("doctor", "older")
    if "pregnancy" in history:
        raise_to("today" if fever else "doctor", "pregnancy")
    if "immunity" in history and fever:
        raise_to("today", "immunity")
    if history - {"allergy", "pregnancy"}:
        raise_to("doctor", "history")
    if days >= 6:
        raise_to("doctor", "long")
    top = max((LEVELS[c["urgency"]] for _, c, _ in matches), default=0)
    if top:
        raise_to("today" if top == 2 else "doctor", "condition")
    if not matches:
        raise_to("doctor", "unclear")

    chosen = [c for _, c, _ in matches]
    meds = list(dict.fromkeys(m for c in chosen for m in c["meds"]))
    if fever or "heartburn" in symptoms or "vomiting" in symptoms:
        meds = [m for m in meds if m != "ibuprofen"]    # bleeding risk in dengue, stomach irritation
    medicines = [{"id": m, **content["medicine"][m], "source": MEDICINES[m]["source"],
                  "cautions": [h for h in MEDICINES[m]["caution_for"] if h in history]} for m in meds]

    return {
        "type": "assessment",
        "level": level,
        "title": LEVEL_TEXT[level]["title"],
        "steps": LEVEL_TEXT[level]["steps"],
        "reasons": [REASONS[r] for r in reasons],
        "symptoms": [{"id": s, "label": content["symptom"][s]["label"], "causes": content["symptom"][s]["causes"]}
                     for s in content["symptom"] if s in symptoms],
        "conditions": [{"id": k, "name": content["condition"][k]["name"], "summary": content["condition"][k]["summary"],
                        "note": c.get("note"), "urgency": c["urgency"], "source": c["source"],
                        "reviewedBy": content["condition"][k].get("reviewedBy"),
                        "matched": [content["symptom"][s]["label"] for s in matched]} for k, c, matched in matches],
        "home": _pick(chosen, content, "home"),
        "food": _pick(chosen, content, "food", 5),
        "avoid": _pick(chosen, content, "avoid", 5),
        "doctor": _pick(chosen, content, "doctor", 5),
        "fluidCaution": bool(history & {"kidney", "heart"}),
        "medicines": medicines,
        "underAge": age < 18,
        "disclaimer": DISCLAIMER,
    }


FOLLOW_UP = {
    "better": L("Good to hear. Keep resting and drinking water until you feel fully well.", "जानकर अच्छा लगा। पूरी तरह ठीक होने तक आराम करें और पानी पीते रहें।", "ऐकून बरे वाटले. पूर्ण बरे वाटेपर्यंत विश्रांती घ्या आणि पाणी पीत राहा."),
    "same": L("Continue the home care advice. See a doctor if you are not improving in another day or two.", "घरेलू देखभाल जारी रखें। एक-दो दिन में सुधार न हो तो डॉक्टर को दिखाएँ।", "घरगुती काळजी सुरू ठेवा. आणखी एक-दोन दिवसांत सुधारणा नसल्यास डॉक्टरांना दाखवा."),
    "same_urgent": L("You were advised to see a doctor. Please go today if you have not been yet.", "आपको डॉक्टर को दिखाने की सलाह दी गई थी। अब तक नहीं गए हैं तो आज ही जाएँ।", "तुम्हाला डॉक्टरांना दाखवण्याचा सल्ला दिला होता. अजून गेला नसाल तर आजच जा."),
    "worse": L("Please see a doctor today. Getting worse after a day needs a proper check.", "कृपया आज ही डॉक्टर को दिखाएँ। एक दिन बाद हालत बिगड़ना ठीक से जाँच माँगता है।", "कृपया आजच डॉक्टरांना दाखवा. एका दिवसानंतर त्रास वाढल्यास नीट तपासणी आवश्यक आहे."),
}
