import pytest

from pdf_editor.models.objects import BBox
from pdf_editor.utils.coordinates import canvas_to_pdf, pdf_to_canvas


def test_pdf_to_canvas_identity_scale():
    bbox = BBox(x=100, y=200, width=50, height=30)
    result = pdf_to_canvas(bbox, page_height=792, scale=1.0)
    assert result.x == pytest.approx(100)
    assert result.y == pytest.approx(200)
    assert result.width == pytest.approx(50)
    assert result.height == pytest.approx(30)


def test_pdf_to_canvas_double_scale():
    bbox = BBox(x=100, y=200, width=50, height=30)
    result = pdf_to_canvas(bbox, page_height=792, scale=2.0)
    assert result.x == pytest.approx(200)
    assert result.y == pytest.approx(400)
    assert result.width == pytest.approx(100)
    assert result.height == pytest.approx(60)


def test_roundtrip():
    original = BBox(x=72, y=100, width=200, height=50)
    page_h = 792
    scale = 2.0
    canvas = pdf_to_canvas(original, page_h, scale)
    back = canvas_to_pdf(canvas, page_h, scale)
    assert back.x == pytest.approx(original.x, abs=0.01)
    assert back.y == pytest.approx(original.y, abs=0.01)
    assert back.width == pytest.approx(original.width, abs=0.01)
    assert back.height == pytest.approx(original.height, abs=0.01)


def test_roundtrip_various_positions():
    page_h = 1000
    for scale in [0.5, 1.0, 1.5, 3.0]:
        for x, y in [(0, 0), (100, 500), (300, 900)]:
            original = BBox(x=x, y=y, width=80, height=40)
            canvas = pdf_to_canvas(original, page_h, scale)
            back = canvas_to_pdf(canvas, page_h, scale)
            assert back.x == pytest.approx(original.x, abs=0.01)
            assert back.y == pytest.approx(original.y, abs=0.01)
