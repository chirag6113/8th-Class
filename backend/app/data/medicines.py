"""General medicine information. Deliberately contains no doses."""
from .symptoms import L

MEDICINES = {
    "paracetamol": {
        "name": L("Paracetamol", "पैरासिटामोल", "पॅरासिटामॉल"),
        "use": L("Commonly used to ease mild pain and bring down a fever.", "हल्के दर्द और बुखार को कम करने के लिए आमतौर पर उपयोग होती है।", "सौम्य वेदना आणि ताप कमी करण्यासाठी सामान्यतः वापरतात."),
        "precautions": L("Many cold and flu products already contain it. Taking two together can harm the liver.", "सर्दी-फ्लू की कई दवाओं में यह पहले से होती है। दो साथ लेने से लिवर को नुकसान हो सकता है।", "सर्दी-फ्लूच्या अनेक औषधांत ते आधीच असते. दोन एकत्र घेतल्यास यकृताला हानी होऊ शकते."),
        "contraindications": L("Liver disease, regular heavy drinking, or a past allergy to it.", "लिवर की बीमारी, नियमित अधिक शराब, या इससे पहले एलर्जी।", "यकृताचा आजार, नियमित जास्त मद्यपान, किंवा याची पूर्वीची ॲलर्जी."),
        "side_effects": L("Rare when used as the label says. A rash or swelling needs medical help.", "लेबल के अनुसार लेने पर दुर्लभ। चकत्ते या सूजन हो तो डॉक्टर से मिलें।", "लेबलप्रमाणे घेतल्यास क्वचित. पुरळ किंवा सूज आल्यास वैद्यकीय मदत घ्या."),
        "caution_for": ["liver", "allergy"], "source": ("NHS", "https://www.nhs.uk/medicines/paracetamol-for-adults/"),
    },
    "ibuprofen": {
        "name": L("Ibuprofen", "आइबुप्रोफेन", "आयबुप्रोफेन"),
        "use": L("An anti-inflammatory painkiller used for muscle pain and headaches.", "मांसपेशियों के दर्द और सिरदर्द के लिए सूजन-रोधी दर्द निवारक।", "स्नायूदुखी आणि डोकेदुखीसाठी दाहविरोधी वेदनाशामक."),
        "precautions": L("It can irritate the stomach. Do not take it with a fever that could be dengue, because it can increase bleeding.", "यह पेट में जलन कर सकती है। डेंगू की संभावना वाले बुखार में न लें, क्योंकि रक्तस्राव बढ़ सकता है।", "पोटाला त्रास होऊ शकतो. डेंग्यूची शक्यता असलेल्या तापात घेऊ नका, कारण रक्तस्राव वाढू शकतो."),
        "contraindications": L("Pregnancy, stomach ulcers, kidney, heart or liver disease, asthma set off by painkillers, or blood thinners.", "गर्भावस्था, पेट का अल्सर, किडनी, हृदय या लिवर की बीमारी, दर्द निवारक से बढ़ने वाला अस्थमा, या खून पतला करने की दवा।", "गरोदरपण, पोटातील अल्सर, मूत्रपिंड, हृदय किंवा यकृताचा आजार, वेदनाशामकाने वाढणारा दमा, किंवा रक्त पातळ करणारी औषधे."),
        "side_effects": L("Stomach pain, acidity or nausea. Black stools or vomiting blood is an emergency.", "पेट दर्द, एसिडिटी या जी मिचलाना। काला मल या खून की उल्टी आपातकाल है।", "पोटदुखी, ॲसिडिटी किंवा मळमळ. काळे शौच किंवा रक्ताची उलटी ही आणीबाणी आहे."),
        "caution_for": ["pregnancy", "kidney", "heart", "liver", "asthma", "bp", "allergy"], "source": ("NHS", "https://www.nhs.uk/medicines/ibuprofen-for-adults/"),
    },
    "cetirizine": {
        "name": L("Cetirizine", "सेटिरिज़िन", "सेटिरिझिन"),
        "use": L("An antihistamine used for sneezing, itching and watery eyes from allergies.", "एलर्जी से छींक, खुजली और आँखों से पानी के लिए एंटीहिस्टामिन।", "ॲलर्जीमुळे शिंका, खाज आणि डोळ्यातून पाणी यासाठी अँटिहिस्टामाइन."),
        "precautions": L("It can make some people sleepy. Do not drive or cycle if it affects you, and avoid alcohol.", "कुछ लोगों को नींद आ सकती है। असर हो तो गाड़ी या साइकिल न चलाएँ और शराब से बचें।", "काहींना झोप येऊ शकते. परिणाम जाणवल्यास वाहन किंवा सायकल चालवू नका आणि मद्य टाळा."),
        "contraindications": L("Kidney problems, or a past allergy to it or to hydroxyzine. Ask a doctor first in pregnancy.", "किडनी की समस्या, या इससे या हाइड्रॉक्सीज़ीन से एलर्जी। गर्भावस्था में पहले डॉक्टर से पूछें।", "मूत्रपिंडाची समस्या, किंवा याची किंवा हायड्रॉक्सीझिनची ॲलर्जी. गरोदरपणात आधी डॉक्टरांना विचारा."),
        "side_effects": L("Sleepiness, dry mouth, headache or feeling sick.", "नींद आना, मुँह सूखना, सिरदर्द या जी मिचलाना।", "झोप येणे, तोंड कोरडे पडणे, डोकेदुखी किंवा मळमळ."),
        "caution_for": ["kidney", "pregnancy", "allergy"], "source": ("NHS", "https://www.nhs.uk/medicines/cetirizine/"),
    },
    "antacid": {
        "name": L("Antacids", "एंटासिड", "अँटासिड"),
        "use": L("Neutralise stomach acid to ease heartburn and indigestion for a few hours.", "पेट के एसिड को शांत कर कुछ घंटों के लिए जलन और अपच में आराम देते हैं।", "पोटातील आम्ल निष्प्रभ करून काही तास जळजळ आणि अपचनात आराम देतात."),
        "precautions": L("They can stop other medicines working properly, so leave a gap. Ask a pharmacist how long.", "ये दूसरी दवाओं का असर कम कर सकते हैं, इसलिए अंतर रखें। कितना, यह फार्मासिस्ट से पूछें।", "ते इतर औषधांचा परिणाम कमी करू शकतात, म्हणून अंतर ठेवा. किती, ते फार्मासिस्टना विचारा."),
        "contraindications": L("Kidney, heart or liver disease, high blood pressure or a low-salt diet, unless a doctor agrees.", "किडनी, हृदय या लिवर की बीमारी, उच्च रक्तचाप या कम नमक वाला आहार, जब तक डॉक्टर सहमत न हों।", "मूत्रपिंड, हृदय किंवा यकृताचा आजार, उच्च रक्तदाब किंवा कमी मिठाचा आहार, डॉक्टरांची संमती नसल्यास."),
        "side_effects": L("Loose motions, constipation, wind or stomach cramps.", "दस्त, कब्ज़, गैस या पेट में मरोड़।", "जुलाब, बद्धकोष्ठता, गॅस किंवा पोटात पेटके."),
        "caution_for": ["kidney", "heart", "liver", "bp", "pregnancy"], "source": ("NHS", "https://www.nhs.uk/medicines/antacids/"),
    },
    "ors_info": {
        "name": L("Oral rehydration solution (ORS)", "ओआरएस घोल", "ओआरएस द्रावण"),
        "use": L("Replaces the water, sugar and salts lost through vomiting and loose motions.", "उल्टी और दस्त से खोए पानी, चीनी और नमक की पूर्ति करता है।", "उलट्या आणि जुलाबांमुळे गमावलेले पाणी, साखर आणि क्षार भरून काढते."),
        "precautions": L("Mix it with exactly the amount of safe water on the packet. Too strong or too weak can be harmful.", "पैकेट पर लिखी मात्रा के सुरक्षित पानी में ही मिलाएँ। बहुत गाढ़ा या पतला घोल हानिकारक हो सकता है।", "पाकिटावर लिहिलेल्या प्रमाणातील सुरक्षित पाण्यातच मिसळा. खूप घट्ट किंवा पातळ द्रावण हानिकारक असू शकते."),
        "contraindications": L("With kidney or heart disease, high blood pressure or diabetes, ask a doctor first.", "किडनी या हृदय रोग, उच्च रक्तचाप या मधुमेह हो तो पहले डॉक्टर से पूछें।", "मूत्रपिंड किंवा हृदयाचा आजार, उच्च रक्तदाब किंवा मधुमेह असल्यास आधी डॉक्टरांना विचारा."),
        "side_effects": L("Drinking it too fast can cause vomiting, so take small sips.", "बहुत तेज़ी से पीने पर उल्टी हो सकती है, इसलिए छोटे घूँट लें।", "खूप पटकन प्यायल्यास उलटी होऊ शकते, म्हणून छोटे घोट घ्या."),
        "caution_for": ["kidney", "heart", "bp", "diabetes"], "source": ("NHS", "https://www.nhs.uk/conditions/dehydration/"),
    },
}
