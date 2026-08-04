from agent.tools import file_reader, web_search
from pypdf import PdfWriter


def test_read_file_missing_file():
    result = file_reader.read_file("does_not_exist.txt")
    assert result.startswith("Error: file not found")


def test_read_file_unsupported_extension(tmp_path):
    bad_file = tmp_path / "notes.docx"
    bad_file.write_text("hello")

    result = file_reader.read_file(str(bad_file))
    assert "unsupported file type" in result


def test_read_file_txt(tmp_path):
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("hello from a text file", encoding="utf-8")

    assert file_reader.read_file(str(txt_file)) == "hello from a text file"


def test_read_file_pdf(tmp_path):
    pdf_file = tmp_path / "notes.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with open(pdf_file, "wb") as f:
        writer.write(f)

    result = file_reader.read_file(str(pdf_file))
    assert isinstance(result, str)  # blank page extracts to "" without raising


def test_web_search_uses_configured_provider(monkeypatch):
    def fake_duckduckgo(query, max_results):
        return [{"title": "Rust", "snippet": "systems language", "url": "https://rust-lang.org"}]

    monkeypatch.setattr(web_search, "_search_duckduckgo", fake_duckduckgo)
    monkeypatch.setattr(web_search, "SEARCH_PROVIDER", "duckduckgo")

    result = web_search.web_search("rust programming language")

    assert "Rust" in result
    assert "rust-lang.org" in result


def test_web_search_no_results(monkeypatch):
    monkeypatch.setattr(web_search, "_search_duckduckgo", lambda query, max_results: [])
    monkeypatch.setattr(web_search, "SEARCH_PROVIDER", "duckduckgo")

    assert web_search.web_search("something obscure") == "No results found."
