"""Emergency warning signs. These are code, not editable content: the admin
panel cannot change or switch them off."""
from .symptoms import L

RED_FLAGS = {
    "chest_pain": {
        "label": L("Chest pain, pressure or tightness", "सीने में दर्द, दबाव या जकड़न", "छातीत दुखणे, दाब किंवा आवळल्यासारखे वाटणे"),
        "phrases": ["chest pain", "chest pains", "pain in my chest", "pain in the chest", "pain in chest", "chest hurts", "chest is hurting", "chest is paining", "chest tightness", "tight chest", "chest pressure", "pressure in my chest", "heart attack", "chest feels tight",
                    "seene me dard", "seene mein dard", "chhati me dard", "सीने में दर्द", "सीने मे दर्द", "छाती में दर्द", "छाती मे दर्द", "सीने में दबाव", "सीने में जकड़न", "दिल का दौरा", "छातीत दुख", "छातीत वेदना", "छातीत दाब", "छाती दुख", "हृदयविकाराचा झटका"],
    },
    "breathing": {
        "label": L("Difficulty breathing", "साँस लेने में कठिनाई", "श्वास घेण्यास त्रास"),
        "phrases": ["difficulty breathing", "difficulty in breathing", "trouble breathing", "hard to breathe", "can't breathe", "cant breathe", "cannot breathe", "can not breathe", "unable to breathe", "not able to breathe", "struggling to breathe", "short of breath", "shortness of breath", "breathless", "breathlessness", "breathing problem", "breathing difficulty", "gasping", "choking", "suffocating",
                    "saans lene me", "saans nahi", "सांस लेने में", "साँस लेने में", "सांस नहीं", "साँस नहीं", "सांस फूल", "साँस फूल", "दम घुट", "श्वास घेण्यास", "श्वास घेता येत नाही", "श्वास घ्यायला", "धाप लाग", "दम लाग", "गुदमर"],
    },
    "seizure": {
        "label": L("Seizure or fit", "दौरा या मिर्गी का झटका", "झटका किंवा आकडी"),
        "phrases": ["seizure", "seizures", "convulsion", "convulsions", "having a fit", "had a fit", "having fits", "had fits", "epileptic", "दौरा पड़", "दौरे पड़", "दौरा आ", "मिर्गी", "झटके आ", "आकडी", "फिट आली", "फीट आली", "झटके येत", "अपस्मार"],
    },
    "unconscious": {
        "label": L("Unconscious, fainted or hard to wake", "बेहोशी या जगाने में कठिनाई", "बेशुद्ध किंवा जागे करणे कठीण"),
        "phrases": ["unconscious", "passed out", "fainted", "fainting", "blacked out", "not waking up", "won't wake up", "hard to wake", "can't wake", "unresponsive", "not responding", "collapsed", "lost consciousness", "loss of consciousness", "बेहोश", "होश नहीं", "होश में नहीं", "बेशुद्ध", "शुद्ध हरप", "शुद्धीवर नाही"],
    },
    "stroke": {
        "label": L("Face drooping, sudden weakness on one side or slurred speech", "चेहरा टेढ़ा होना, एक तरफ़ अचानक कमज़ोरी या लड़खड़ाती बोली", "चेहरा वाकडा होणे, एका बाजूला अचानक कमजोरी किंवा अडखळत बोलणे"),
        "phrases": ["stroke", "face drooping", "face is drooping", "slurred speech", "can't speak", "cannot speak", "unable to speak", "weakness on one side", "one side of my body", "one side is numb", "paralysis", "paralysed", "paralyzed", "sudden confusion", "suddenly confused", "लकवा", "चेहरा टेढ़ा", "बोल नहीं पा", "अर्धांगवायू", "पक्षाघात", "चेहरा वाकडा", "बोलता येत नाही"],
    },
    "bleeding": {
        "label": L("Heavy bleeding, or vomiting or coughing up blood", "बहुत खून बहना, या उल्टी या खाँसी में खून", "जास्त रक्तस्राव, किंवा उलटी किंवा खोकल्यातून रक्त"),
        "phrases": ["vomiting blood", "vomited blood", "throwing up blood", "blood in vomit", "blood in my vomit", "coughing blood", "coughing up blood", "coughed up blood", "heavy bleeding", "bleeding heavily", "won't stop bleeding", "bleeding won't stop", "bleeding a lot", "black stool", "खून की उल्टी", "उल्टी में खून", "खांसी में खून", "खाँसी में खून", "बहुत खून", "खून बंद नहीं", "खून नहीं रुक", "रक्ताची उलटी", "उलटीतून रक्त", "खोकल्यातून रक्त", "खूप रक्त", "रक्त थांबत नाही", "रक्तस्राव थांबत नाही"],
    },
    "stiff_neck": {
        "label": L("Fever with a stiff neck, or a sudden, worst-ever headache", "बुखार के साथ गर्दन में अकड़न, या अचानक बहुत तेज़ सिरदर्द", "तापासोबत मान आखडणे, किंवा अचानक अतितीव्र डोकेदुखी"),
        "phrases": ["worst headache", "worst ever headache", "sudden severe headache", "thunderclap", "गर्दन अकड़", "गर्दन में अकड़न", "अचानक बहुत तेज सिरदर्द", "मान आखड", "अचानक तीव्र डोकेदुखी"],
    },
    "allergic": {
        "label": L("Swelling of the face, lips, tongue or throat", "चेहरे, होंठ, जीभ या गले में सूजन", "चेहरा, ओठ, जीभ किंवा घशाला सूज"),
        "phrases": ["swollen tongue", "swollen lips", "tongue is swelling", "lips are swelling", "throat is closing", "throat swelling", "swelling of face", "face is swelling", "anaphylaxis", "होंठ सूज", "जीभ सूज", "जीभ में सूजन", "गला सूज", "ओठ सुज", "जीभ सुज", "घसा सुज"],
    },
    "poisoning": {
        "label": L("Poisoning, overdose, snake bite or serious injury", "ज़हर, दवा की अधिक मात्रा, साँप का काटना या गंभीर चोट", "विषबाधा, औषधाचा अतिडोस, साप चावणे किंवा गंभीर दुखापत"),
        "phrases": ["poison", "poisoned", "drank poison", "overdose", "overdosed", "too many tablets", "too many pills", "snake bite", "snakebite", "bitten by a snake", "head injury", "electric shock", "जहर", "ज़हर", "सांप ने काट", "साँप ने काट", "ओवरडोज", "विष घेत", "विष प्याय", "साप चाव", "साप चावला", "ओव्हरडोस"],
        "not_phrases": ["food poison"],
    },
    "self_harm": {
        "label": L("Thoughts of harming yourself", "खुद को नुकसान पहुँचाने के विचार", "स्वतःला इजा करण्याचे विचार"),
        "phrases": ["suicide", "suicidal", "kill myself", "end my life", "want to die", "harm myself", "hurt myself", "self harm", "self-harm", "don't want to live", "do not want to live", "आत्महत्या", "मरना चाहता", "मरना चाहती", "जीना नहीं चाह", "खुद को नुकसान", "खुद को मार", "मरायचं", "मरायचे आहे", "जगायचं नाही", "जगायचे नाही", "जीव द्याय"],
    },
}

EMERGENCY_CONTACTS = [
    {"number": "112", "label": L("All emergencies", "सभी आपात स्थितियाँ", "सर्व आपत्कालीन परिस्थिती")},
    {"number": "108", "label": L("Ambulance", "एम्बुलेंस", "रुग्णवाहिका")},
    {"number": "14416", "label": L("Tele-MANAS mental health support", "टेली-मानस मानसिक स्वास्थ्य सहायता", "टेली-मानस मानसिक आरोग्य मदत")},
    {"number": "1098", "label": L("Childline", "चाइल्डलाइन", "चाइल्डलाइन")},
]

SEVERE_TEMP_HIGH = 41.0
SEVERE_TEMP_LOW = 35.0
