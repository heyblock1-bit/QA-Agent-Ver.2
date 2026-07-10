import os


def _deepl_translate(text):
    import deepl
    translator = deepl.Translator(os.getenv("DEEPL_API_KEY"))
    usage = translator.get_usage()
    if usage.character.count >= usage.character.limit:
        raise Exception("DeepL quota exhausted")
    return translator.translate_text(text, target_lang="EN-US").text


def _google_translate(text):
    from deep_translator import GoogleTranslator
    return GoogleTranslator(source="auto", target="en").translate(text)


def translate_to_english(text):
    if not text or not text.strip():
        return text
    try:
        return _deepl_translate(text)
    except Exception:
        return _google_translate(text)
