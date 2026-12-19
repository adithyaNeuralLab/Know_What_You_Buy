"""AI-Powered Food & Cosmetic Label Translator for Regional Indian Languages.

Translates technical chemical, INCI, and E-number/INS names into plain regional
explanations (Hindi, Tamil, Kannada, Bengali, Marathi, Telugu) with everyday
examples, voice-ready scripts, and visual icon cues.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient

REGIONAL_GLOSSARY: Dict[str, Dict[str, Dict[str, str]]] = {
    "ing_sugar": {
        "hi": {"name": "चीनी (सफ़ेद शक्कर)", "example": "चाय या मिठाई में इस्तेमाल होने वाली सामान्य चीनी; अधिक मात्रा ब्लड शुगर बढ़ाती है।"},
        "ta": {"name": "சுத்திகரிக்கப்பட்ட சர்க்கரை", "example": "தினசரி சமையலில் பயன்படுத்தும் சர்க்கரை; அதிக அளவு சர்க்கரை அளவை உயர்த்தும்."},
        "kn": {"name": "ಸಂಸ್ಕರಿಸಿದ ಸಕ್ಕರೆ", "example": "ದೈನಂದಿನ ಚಹಾ/ಸಿಹಿಯಲ್ಲಿ ಬಳಸುವ ಸಕ್ಕರೆ; ಹೆಚ್ಚಾದರೆ ರಕ್ತದಲ್ಲಿನ ಸಕ್ಕರೆ ಹೆಚ್ಚುತ್ತದೆ."},
        "bn": {"name": "পরিশোধিত চিনি", "example": "সাধারণ চিনি; বেশি খেলে রক্তে শর্করার মাত্রা বেড়ে যায়।"},
        "mr": {"name": "साखर (सुक्रोज)", "example": "नेहमीची पांढरी साखर; जास्त प्रमाणात सेवन रक्तातील साखर वाढवते."},
        "te": {"name": "శుద్ధి చేసిన చక్కెర", "example": "సాధారణ చక్కెర; ఎక్కువగా తింటే రక్తంలో చక్కెర స్థాయి పెరుగుతుంది."},
    },
    "ing_sodium_benzoate": {
        "hi": {"name": "सोडियम बेंजोएट (E211 - प्रिजर्वेटिव)", "example": "सॉस और कोल्ड ड्रिंक को लंबे समय तक खराब होने से बचाने वाला रसायन।"},
        "ta": {"name": "சோடியம் பென்சோயேட் (E211 - பாதுகாப்பான்)", "example": "பானங்கள் மற்றும் சாஸ்கள் கெட்டுப்போகாமல் பாதுகாக்கும் பொருள்."},
        "kn": {"name": "ಸೋಡಿಯಂ ಬೆಂಜೋಯೇಟ್ (E211 - ಸಂರಕ್ಷಕ)", "example": "ಪಾನೀಯ ಮತ್ತು ಸಾಸ್ ಹಾಳಾಗದಂತೆ ಕಾಪಾಡುವ ರಾಸಾಯನಿಕ."},
        "bn": {"name": "সোডিয়াম বেনজয়েট (E211 - সংরক্ষক)", "example": "পানীয় ও সস নষ্ট হওয়া থেকে বাঁচানোর প্রিজারভেটিভ।"},
        "mr": {"name": "सोडियम बेंझोएट (E211 - संरक्षक)", "example": "पेये व सॉस टिकवण्यासाठी वापरले जाणारे रसायन."},
        "te": {"name": "సోడియం బెంజోయేట్ (E211 - ప్రిజర్వేటివ్)", "example": "పానీయాలు మరియు సాస్‌లు చెడిపోకుండా నిల్వ చేసే పదార్థం."},
    },
    "ing_maltodextrin": {
        "hi": {"name": "माल्टोडेक्सट्रिन (तेज़ शुगर बढ़ाने वाला स्टार्च)", "example": "मक्का/चावल से बना सफ़ेद पाउडर; 'शुगर-फ्री' होने पर भी डायबिटीज में ब्लड शुगर तेज़ी से बढ़ा सकता है।"},
        "ta": {"name": "மால்டோடெக்ஸ்ட்ரின் (ஸ்டார்ச்)", "example": "சர்க்கரை இல்லையென்றாலும் ரத்த சர்க்கரையை வேகமாக உயர்த்தக்கூடிய மாவுச்சத்து."},
        "kn": {"name": "ಮಾಲ್ಟೊಡೆಕ್ಸ್‌ಟ್ರಿನ್", "example": "ರಕ್ತದ ಸಕ್ಕರೆಯನ್ನು ವೇಗವಾಗಿ ಹೆಚ್ಚಿಸುವ ಸಂಸ್ಕರಿಸಿದ ಪಿಷ್ಟ."},
        "bn": {"name": "মাল্টোডেক্সট্রিন", "example": "প্রক্রিয়াজাত স্টার্চ যা রক্তে শর্করা দ্রুত বাড়াতে পারে।"},
    },
    "ing_palm_oil": {
        "hi": {"name": "पाम ऑयल (ताड़ का तेल)", "example": "बिस्किट व नमकीन में इस्तेमाल होने वाला तेल जिसमें सैचुरेटेड फैट अधिक होता है।"},
        "ta": {"name": "பாமாயில் (பனை எண்ணெய்)", "example": "பிஸ்கட் மற்றும் நொறுக்குத் தீனிகளில் பயன்படும் நிறைவுற்ற கொழுப்பு அதிகமுள்ள எண்ணெய்."},
        "kn": {"name": "ಪಾಮ್ ಆಯಿಲ್ (ತಾಳೆ ಎಣ್ಣೆ)", "example": "ಬಿಸ್ಕತ್ತುಗಳಲ್ಲಿ ಬಳಸುವ ಸ್ಯಾಚುರೇಟೆಡ್ ಕೊಬ್ಬು ಹೆಚ್ಚಿರುವ ಎಣ್ಣೆ."},
        "bn": {"name": "পাম তেল", "example": "বিস্কুট ও স্ন্যাকসে ব্যবহৃত উচ্চ স্যাচুরেটেড ফ্যাটযুক্ত তেল।"},
    },
    "ing_retinol": {
        "hi": {"name": "रेटिनॉल (विटामिन A एक्टिव)", "example": "झुर्रियों और मुंहासों के लिए त्वचा क्रीम में उपयोगी, लेकिन गर्भावस्था में इससे बचना चाहिए।"},
        "ta": {"name": "ரெட்டினால் (வைட்டமின் A)", "example": "சரும பராமரிப்பில் பயன்படும்; கர்ப்ப காலத்தில் தவிர்ப்பது நல்லது."},
        "kn": {"name": "ರೆಟಿನಾಲ್ (ವಿಟಮಿನ್ A)", "example": "ಚರ್ಮದ ಆರೈಕೆಗೆ ಉಪಯುಕ್ತ; ಗರ್ಭಾವಸ್ಥೆಯಲ್ಲಿ ಬಳಸಬಾರದು."},
        "bn": {"name": "রেটিনল (ভিটামিন এ)", "example": "ত্বকের যত্নে কার্যকর, তবে গর্ভাবস্থায় এড়িয়ে চলা উচিত।"},
    },
    "ing_niacinamide": {
        "hi": {"name": "नियासिनमाइड (विटामिन B3)", "example": "त्वचा की नमी और सुरक्षा परत को मज़बूत करने वाला सुरक्षित तत्व।"},
        "ta": {"name": "நியாசினமைடு (வைட்டமின் B3)", "example": "சரும பாதுகாப்பிற்கு மிகவும் ஏற்ற மென்மையான வைட்டமின்."},
        "kn": {"name": "ನಿಯಾಸಿನಮೈಡ್ (ವಿಟಮಿನ್ B3)", "example": "ಚರ್ಮದ ಆರೋಗ್ಯಕ್ಕೆ ಸುರಕ್ಷಿತವಾದ ವಿಟಮಿನ್ ಬಿ3."},
        "bn": {"name": "নিয়াসিনামাইড (ভিটামিন বি৩)", "example": "ত্বকের সুরক্ষা স্তর মজবুত করার নিরাপদ উপাদান।"},
    },
}

VISUAL_CUES = {
    "Sweetener": "🍬",
    "Preservative": "🧪",
    "Emulsifier": "🫧",
    "Colorant": "🎨",
    "Surfactant": "🧼",
    "Humectant": "💧",
    "Active": "✨",
    "Whole Grain": "🌾",
    "Disinfectant": "⚠️",
}


def _pick_visual_icon(function_text: str) -> str:
    for key, icon in VISUAL_CUES.items():
        if key.lower() in function_text.lower():
            return icon
    return "📋"


def translate_label_ingredients(
    parsed_ingredients: List[ParsedIngredient],
    target_language: str = "hi",
) -> Dict[str, Any]:
    """Translate technical ingredients into regional Indian languages with examples & TTS script."""
    lang = target_language.lower().strip()
    translated_items: List[Dict[str, Any]] = []
    voice_parts: List[str] = []

    for item in parsed_ingredients:
        entry = item.entry
        if not entry:
            translated_items.append({
                "technical_name": item.normalized_name,
                "local_name": item.normalized_name,
                "visual_cue": "📋",
                "simple_example": "Standard declared ingredient.",
                "language": lang,
            })
            continue

        reg = REGIONAL_GLOSSARY.get(entry.canonical_id, {}).get(lang)
        local_name = reg["name"] if reg else entry.canonical_name
        example = reg["example"] if reg else entry.plain_language_summary
        icon = _pick_visual_icon(entry.function)

        translated_items.append({
            "canonical_id": entry.canonical_id,
            "technical_name": entry.canonical_name,
            "local_name": local_name,
            "function": entry.function,
            "visual_cue": icon,
            "simple_example": example,
            "language": lang,
        })
        if len(voice_parts) < 5:
            voice_parts.append(f"{local_name}: {example}")

    return {
        "target_language": lang,
        "supported_languages": ["en", "hi", "ta", "kn", "bn", "mr", "te"],
        "translated_count": len(translated_items),
        "items": translated_items,
        "voice_script": " ".join(voice_parts),
    }
