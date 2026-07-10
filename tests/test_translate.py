from unittest.mock import patch
import app.translate as tr


def test_empty_text_returned_unchanged():
    assert tr.translate_to_english("") == ""
    assert tr.translate_to_english("   ") == "   "


def test_falls_back_to_google_when_deepl_raises():
    with patch.object(tr, "_deepl_translate", side_effect=Exception("quota")), \
         patch.object(tr, "_google_translate", return_value="hello") as g:
        assert tr.translate_to_english("안녕") == "hello"
        g.assert_called_once_with("안녕")
