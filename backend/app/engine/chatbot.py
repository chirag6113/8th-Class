"""Healthcare chatbot: scikit-learn retrieval over curated answers.

It finds the closest checked answer and returns it word for word. It never
writes new medical text, so it cannot invent facts.
"""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_union

from ..data.conditions import CONDITIONS
from ..data.symptoms import L
from .assess import DISCLAIMER, emergency_payload
from .text import PhraseMatcher, find_red_flags, normalise

THRESHOLD = 0.5
LANGS = ("en", "hi", "mr")
MEDICINE_REQUEST = re.compile(r"\b(dose|dosage|prescri\w*|antibiotics?|how many (tablets?|pills?)|how much (medicine|paracetamol|ibuprofen|crocin|dolo)|which (medicine|tablet)|\d+ ?mg)\b|खुराक|कितनी गोली|कौन सी दवा|कौनसी दवा|कोणते औषध|किती गोळ्या")

FALLBACK = L("I don't have a checked answer for that. Try asking about fever, colds, loose motions, dehydration, headaches or when to see a doctor. For anything personal or worrying, please speak to a doctor.",
             "इसका जाँचा हुआ उत्तर मेरे पास नहीं है। बुखार, सर्दी, दस्त, पानी की कमी, सिरदर्द या डॉक्टर को कब दिखाएँ, इनके बारे में पूछें। निजी या चिंताजनक बात के लिए डॉक्टर से मिलें।",
             "याचे तपासलेले उत्तर माझ्याकडे नाही. ताप, सर्दी, जुलाब, पाण्याची कमतरता, डोकेदुखी किंवा डॉक्टरांना कधी दाखवावे याबद्दल विचारा. वैयक्तिक किंवा काळजीच्या गोष्टीसाठी डॉक्टरांशी बोला.")
GREETING = L("Hello! Ask me about symptoms, home care, food when you are unwell, or when to see a doctor.",
             "नमस्ते! लक्षणों, घरेलू देखभाल, बीमारी में भोजन, या डॉक्टर को कब दिखाएँ, इनके बारे में पूछें।",
             "नमस्कार! लक्षणे, घरगुती काळजी, आजारपणातील आहार किंवा डॉक्टरांना कधी दाखवावे याबद्दल विचारा.")

# Function words carry no topic. Without this, "who won the match" looks like "who are you".
STOP_WORDS = set("""who what where how is are am was i the a an my me we you your do does did can could should would will to of in on for and or
with have has had it its this that be at much many tell give get got make some any during about if when's i'm please now feeling feel take need one
है हैं हो था का की के को में से पर और या मुझे मेरा मेरी मैं आप आपका क्या कैसे कौन कौनसी कौन सी कितने कितना चाहिए करें करे करना होता होती रहा रही लूं बताओ
आहे आहेत होते चा ची चे ला ना आणि किंवा मला माझा माझी माझे मी तुम्ही काय कसा कशी कसे कोण कोणता कोणते किती करावे करावा करावी सांगा येतो येते""".split())
STOP_WORDS |= {normalise(w) for w in STOP_WORDS}
ABOUT_BOT = re.compile(r"\b(who|what) (are|can) you\b|are you (a |real|human|doctor)|diagnose me|(?<!why )do i have|आप कौन|आप क्या|तुम्ही कोण|तुम्ही काय")


def topic_words(text):
    return " ".join(w for w in re.split(r"[\s?.,!।'\"/]+", normalise(text)) if w and w not in STOP_WORDS)


CONDITION_WORDS = {
    "common_cold": ["common cold"], "flu": ["flu", "influenza", "फ्लू"], "covid19": ["covid", "corona", "coronavirus", "कोविड", "कोरोना"],
    "chest_infection": ["chest infection", "bronchitis", "pneumonia", "निमोनिया", "न्यूमोनिया"], "asthma": ["asthma", "अस्थमा", "दमा"],
    "allergy": ["allergy", "allergies", "dust allergy", "एलर्जी", "ॲलर्जी"], "sinusitis": ["sinusitis", "sinus", "साइनस", "सायनस"],
    "ear_infection": ["ear infection"], "gastroenteritis": ["food poisoning", "stomach bug", "stomach infection", "gastroenteritis", "फूड पॉइजनिंग"],
    "dengue": ["dengue", "डेंगू", "डेंग्यू"], "malaria": ["malaria", "मलेरिया"], "typhoid": ["typhoid", "टाइफाइड", "टायफॉइड"],
    "uti": ["uti", "urine infection", "urinary infection", "urinary tract infection"], "migraine": ["migraine", "माइग्रेन", "मायग्रेन"],
}


class ChatBot:
    def __init__(self, content):
        self.content = content
        self.symptoms = PhraseMatcher({k: v["phrases"] for k, v in content["symptom"].items()})
        self.conditions = PhraseMatcher(CONDITION_WORDS)
        self.rows = [(topic_words(q), key) for key, f in content["faq"].items() for lang in LANGS for q in f["questions"].get(lang, []) if topic_words(q)]
        self.vectoriser = make_union(
            TfidfVectorizer(token_pattern=r"[^\s?.,!।']+", ngram_range=(1, 2), sublinear_tf=True),
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        )
        self.matrix = self.vectoriser.fit_transform([q for q, _ in self.rows]) if self.rows else None

    def _faq(self, text):
        if self.matrix is None:
            return None, 0
        # The union stacks two unit vectors, so halve the product to get 0..1.
        text = topic_words(text)
        if not text:
            return None, 0
        sims = (self.vectoriser.transform([text]) @ self.matrix.T).toarray()[0] / 2
        best = sims.argmax()
        question, key = self.rows[best]
        # "why" or "when" alone is not a shared topic.
        stems = lambda t: {w[:4] for w in t.split()} - {"why", "when", "क्यों", "कब", "का", "कधी"}
        return (key, float(sims[best])) if stems(text) & stems(question) else (None, 0)

    def _faq_reply(self, key):
        f = self.content["faq"][key]
        return {"type": "answer", "text": f["answer"], "source": f.get("source"), "topic": key, "disclaimer": DISCLAIMER}

    def reply(self, message):
        flags = find_red_flags(message)
        if flags:
            return emergency_payload(flags)
        text = normalise(message)
        if MEDICINE_REQUEST.search(text) and "antibiotics" in self.content["faq"]:
            return self._faq_reply("antibiotics")
        if re.fullmatch(r"(hi|hello|hey|namaste|namaskar|नमस्ते|नमस्कार|हेलो|हॅलो)[\s!.]*", text):
            return {"type": "answer", "text": GREETING, "source": None, "topic": "greeting"}

        if ABOUT_BOT.search(text) and "what_are_you" in self.content["faq"]:
            return self._faq_reply("what_are_you")

        key, score = self._faq(text)
        conditions = self.conditions.find(text, fuzzy=False)
        if conditions and len(topic_words(text).split()) <= 1:      # "what is dengue?"
            return self._condition(conditions[0])
        if key and score >= 0.6:
            return self._faq_reply(key)
        if conditions and key != "prevent_dengue" or (conditions and score < THRESHOLD):
            return self._condition(conditions[0])
        if key and score >= THRESHOLD:
            return self._faq_reply(key)
        symptoms = self.symptoms.find(text)
        if symptoms:
            return self._symptoms(symptoms)
        return {"type": "fallback", "text": FALLBACK, "source": None, "topic": None}

    def _advice(self, ids):
        return [self.content["guidance"][i]["text"] for i in ids]

    def _condition(self, key):
        c, text = CONDITIONS[key], self.content["condition"][key]
        return {"type": "answer", "title": text["name"], "text": text["summary"], "list": self._advice(c["home"][:3]),
                "doctor": self._advice(c["doctor"][:2]), "source": c["source"], "topic": key, "disclaimer": DISCLAIMER}

    def _symptoms(self, ids):
        s = self.content["symptom"][ids[0]]
        return {"type": "answer", "title": s["label"], "text": s["causes"], "list": self._advice(["rest", "fluids"]),
                "doctor": self._advice(["not_better_week", "severe_pain"]), "checker": ids, "source": None, "topic": ids[0], "disclaimer": DISCLAIMER}
