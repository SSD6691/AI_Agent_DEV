"""
tests/language_samples.py

Sample sentences for the language tests (detection and transliteration): one everyday sentence in each
Indian and world language ("I am going to the market today and will come home in the evening" or close to
it), plus harder cases - Punjabi in Shahmukhi, Manipuri in Bengali letters, romanised Hindi, Sanskrit in
IAST, Konkani in Kannada letters, Maithili in Tirhuta, Kashmiri and Sindhi in Devanagari.

The sentences for Bodo, Dogri, Konkani, Kashmiri and Santali were written for these tests and use the
common words the detector looks for; they are test data, not reviewed teaching material.

This file only holds data; it is used by tests/test_language_detect.py and tests/test_transliteration.py.
"""

SAMPLES = {
    "hindi": "मैं आज बाज़ार जा रहा हूँ और शाम को घर लौटूँगा। क्या आप मेरे साथ चलेंगे?",
    "marathi": "मी आज बाजारात जात आहे आणि संध्याकाळी घरी परत येईन. तुम्ही माझ्यासोबत येणार का?",
    "nepali": "म आज बजार जाँदैछु र साँझ घर फर्कन्छु। के तपाईं मसँग आउनुहुन्छ?",
    "sanskrit": "अहं ग्रामं गच्छामि। रामः वनं गच्छति। विद्या विनयं ददाति इति सत्यम् एव।",
    "bodo": "आं दिनै बिजाब फरायो आरो नों गामियाव थांगोन। बे नो गेदेर दं।",
    "dogri": "एह् मेरा घर ऐ ते में अज्ज बजार चलेआ आं। तुस बी मेरे कन्नै चलो।",
    "maithili": "हम आइ बजार जा रहल छी आ साँझ मे घर घुरि आएब। की अहाँ हमरा संग चलब?",
    "konkani": "हांव आयज बाजारांत वता आनी सांजे घरा परत येतलों। तूं म्हजे वांगडा येतलो? हें म्हजें घर आसा।",
    "assamese": "মই আজি বজাৰলৈ গৈ আছোঁ আৰু সন্ধিয়া ঘৰলৈ ঘূৰি আহিম।",
    "bengali": "আমি আজ বাজারে যাচ্ছি এবং সন্ধ্যায় বাড়ি ফিরব। তুমি কি আমার সঙ্গে আসবে?",
    "manipuri": "ꯑꯩꯍꯥꯛ ꯉꯁꯤ ꯀꯩꯊꯦꯜꯗ ꯆꯠꯂꯤ꯫",
    "gujarati": "હું આજે બજારમાં જાઉં છું અને સાંજે ઘરે પાછો આવીશ.",
    "punjabi": "ਮੈਂ ਅੱਜ ਬਾਜ਼ਾਰ ਜਾ ਰਿਹਾ ਹਾਂ ਅਤੇ ਸ਼ਾਮ ਨੂੰ ਘਰ ਵਾਪਸ ਆਵਾਂਗਾ।",
    "urdu": "میں آج بازار جا رہا ہوں اور شام کو گھر واپس آؤں گا۔ کیا آپ میرے ساتھ چلیں گے؟",
    "sindhi": "مان اڄ بازار وڃي رهيو آهيان ۽ شام جو گهر واپس ايندس.",
    "kashmiri": "یہ چھُ میون گَر تہٕ بہٕ چھُس کٲشُر زَبان بوزان۔",
    "odia": "ମୁଁ ଆଜି ବଜାରକୁ ଯାଉଛି ଏବଂ ସନ୍ଧ୍ୟାରେ ଘରକୁ ଫେରିବି।",
    "tamil": "நான் இன்று சந்தைக்குப் போகிறேன், மாலையில் வீட்டுக்குத் திரும்புவேன்.",
    "telugu": "నేను ఈ రోజు బజారుకు వెళ్తున్నాను, సాయంత్రం ఇంటికి తిరిగి వస్తాను.",
    "kannada": "ನಾನು ಇಂದು ಮಾರುಕಟ್ಟೆಗೆ ಹೋಗುತ್ತಿದ್ದೇನೆ ಮತ್ತು ಸಂಜೆ ಮನೆಗೆ ಹಿಂತಿರುಗುತ್ತೇನೆ.",
    "malayalam": "ഞാൻ ഇന്ന് ചന്തയിലേക്ക് പോകുന്നു, വൈകുന്നേരം വീട്ടിലേക്ക് മടങ്ങും.",
    "santali": "ᱤᱧ ᱫᱚ ᱛᱮᱦᱮᱧ ᱦᱟᱴ ᱪᱮᱫ ᱥᱮᱱᱚᱜ ᱠᱟᱱᱟ᱾",
    "english": "I am going to the market today and will come back home in the evening.",
    "french": "Je vais au marché aujourd'hui et je rentrerai à la maison ce soir.",
    "spanish": "Hoy voy al mercado y volveré a casa por la tarde.",
    "german": "Ich gehe heute auf den Markt und komme am Abend nach Hause zurück.",
    "portuguese": "Hoje vou ao mercado e volto para casa à noite.",
    "italian": "Oggi vado al mercato e torno a casa la sera.",
    "russian": "Сегодня я иду на рынок и вечером вернусь домой.",
    "ukrainian": "Сьогодні я йду на ринок і ввечері повернуся додому.",
    "chinese_simplified": "我今天去市场，晚上回家。这是我们的书。",
    "chinese_traditional": "我今天去市場，晚上回家。這是我們的書。",
    "japanese": "今日は市場に行って、夕方に家に帰ります。",
    "korean": "저는 오늘 시장에 가고 저녁에 집에 돌아올 거예요.",
    "thai": "วันนี้ฉันจะไปตลาดและกลับบ้านตอนเย็น",
    "greek": "Σήμερα πηγαίνω στην αγορά και θα γυρίσω σπίτι το βράδυ.",
    "hebrew": "היום אני הולך לשוק ואחזור הביתה בערב.",
    "arabic": "أنا ذاهب إلى السوق اليوم وسأعود إلى المنزل في المساء.",
    "persian": "من امروز به بازار می‌روم و عصر به خانه برمی‌گردم.",
    "pashto": "زه نن بازار ته ځم او ماښام به کور ته راشم.",
    "sinhala": "මම අද වෙළඳපොළට යනවා, සවස ගෙදර එනවා.",
    "burmese": "ကျွန်တော် ဒီနေ့ ဈေးကို သွားမယ်။",
    "tibetan": "ང་དེ་རིང་ཁྲོམ་ལ་འགྲོ་གི་ཡོད་རེད།",
    "dzongkha": "ང་ད་རིས་ ཁྲོམ་ལུ་ འགྱོ་ནི་ཨིན།",
    "turkish": "Bugün çarşıya gidiyorum ve akşam eve döneceğim.",
    "indonesian": "Hari ini saya pergi ke pasar dan nanti sore pulang ke rumah.",
    "vietnamese": "Hôm nay tôi đi chợ và buổi tối sẽ về nhà.",
    "dutch": "Vandaag ga ik naar de markt en kom ik 's avonds terug naar huis.",
    "polish": "Dzisiaj idę na targ i wieczorem wrócę do domu.",
    "swahili": "Leo naenda sokoni na nitarudi nyumbani jioni.",
}

# name -> (expected language, text, expected script)
HARD_CASES = {
    "punjabi in Shahmukhi": ("punjabi", "میں اج بازار جا رہیا ہاں تے شام نوں گھر واپس آواں گا۔", "perso_arabic"),
    "manipuri in Bengali letters": ("manipuri", "ঐহাক্না ঙসি কৈথেললা চৎলি অমসুং নুমিদাংবৈরমদা য়ুমদা হল্লকনি।",
                                    "bengali"),
    "romanised hindi": ("hindi", "aap kaise ho? main theek hoon, bahut accha lag raha hai", "latin"),
    "sanskrit in IAST": ("sanskrit", "dharmakṣetre kurukṣetre samavetā yuyutsavaḥ māmakāḥ pāṇḍavāś caiva", "latin"),
    "konkani in Kannada letters": ("konkani", "ಹಾಂವ್ ಆಯಜ್ ಬಾಜಾರಾಂತ್ ವತಾ ಆನಿ ಸಾಂಜೆ ಘರಾ ಯೆತಲೊಂ, ಹೆಂ ಮ್ಹಜೆ ಘರ್ ಆಸಾ",
                                   "kannada"),
    "maithili in Tirhuta": ("maithili", "\U000114A7\U000114B0\U000114A9\U000114B1 "
                                        "\U000114A7\U000114BB\U000114A3\U000114B1\U000114A9\U000114B2", "tirhuta"),
    "kashmiri in Devanagari": ("kashmiri", "ॳस्य छु ॶ गरस मंज़ ॵस", "devanagari"),
    "sindhi in Devanagari": ("sindhi", "ॼाणी ॿार ॻाल्हि ॾिसु", "devanagari"),
}
# Pairs that are honestly hard to tell apart in one short sentence: the language must be right, but the
# detector may call itself uncertain.
CLOSE_PAIRS = {"indonesian", "malay"}
