from app.chunking import blocks, split_page


def test_code_block_is_not_split_by_blank_lines():
    text = "До\n\n```python\na = 1\n\n# не заголовок\nb = 2\n```\n\nПосле"
    assert len(blocks(text)) == 3


def test_headings_and_anchors():
    title, chunks = split_page("# Тело { #body }\n\nВведение\n\n## Модель { #model }\nТекст\n\n## Итог\n\nКонец")
    assert title == "Тело"
    assert [(c.heading, c.anchor) for c in chunks] == [("Тело", "body"), ("Тело > Модель", "model"), ("Тело > Итог", "")]


def test_text_before_first_heading_gets_page_title():
    _, chunks = split_page("Вступление\n\n# Шаблоны { #templates }\n\nТекст")
    assert chunks[0].heading == "Шаблоны"


def test_includes_are_dropped():
    _, chunks = split_page("# A\n\n{* ../../docs_src/cors/tutorial001.py hl[2,6:11] *}\n\nТекст")
    assert [c.body for c in chunks] == ["Текст"]


def test_long_section_is_split_by_paragraphs():
    _, chunks = split_page("# A\n\n" + "\n\n".join(["слово " * 50] * 10), limit=700)
    assert len(chunks) == 5
    assert all(len(c.body) <= 700 for c in chunks)
