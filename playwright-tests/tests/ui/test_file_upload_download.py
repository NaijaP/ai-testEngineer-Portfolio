"""File upload and download.

Interview point: never try to drive the OS file picker. Upload by setting the
input's files directly (set_input_files), and capture downloads with the
expect_download() event instead of polling the filesystem.
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from utils.paths import ASSETS_DIR as ASSETS

ASSETS = Path(__file__).parent / "assets"


@pytest.mark.ui
def test_upload_single_file(page: Page):
    page.goto("https://the-internet.herokuapp.com/upload")

    page.locator("#file-upload").set_input_files(ASSETS / "upload_sample.txt")
    page.locator("#file-submit").click()

    expect(page.locator("h3")).to_have_text("File Uploaded!")
    expect(page.locator("#uploaded-files")).to_have_text("upload_sample.txt")


@pytest.mark.ui
def test_upload_in_memory_file(page: Page):
    """No file on disk needed - handy in CI where fixtures are a nuisance."""
    page.goto("https://the-internet.herokuapp.com/upload")

    page.locator("#file-upload").set_input_files({
        "name": "generated.csv",
        "mimeType": "text/csv",
        "buffer": b"id,name\n1,generated-in-the-test\n",
    })
    page.locator("#file-submit").click()

    expect(page.locator("#uploaded-files")).to_have_text("generated.csv")


@pytest.mark.ui
def test_clear_file_input(page: Page):
    page.goto("https://the-internet.herokuapp.com/upload")
    file_input = page.locator("#file-upload")

    file_input.set_input_files(ASSETS / "upload_sample.txt")
    assert file_input.input_value().endswith("upload_sample.txt")

    # Passing an empty list clears the selection.
    file_input.set_input_files([])
    assert file_input.input_value() == ""


@pytest.mark.ui
def test_download_file(page: Page, tmp_path: Path):
    page.goto("https://the-internet.herokuapp.com/download")

    first_link = page.locator("#content a").first
    with page.expect_download() as download_info:
        first_link.click()
    download = download_info.value

    # suggested_filename comes from Content-Disposition / the URL, not from disk
    assert download.suggested_filename

    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    assert saved.exists()
