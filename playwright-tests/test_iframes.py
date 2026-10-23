"""iframes and nested framesets.

Interview point: page.locator() never crosses an iframe boundary. You must enter
the frame first with frame_locator() (preferred - it is lazy and auto-waits) or
frame()/child_frames (eager, returns None if the frame is not attached yet).
"""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.ui
def test_type_inside_iframe(page: Page):
    page.goto("https://the-internet.herokuapp.com/iframe")

    # The TinyMCE editor body lives inside #mce_0_ifr.
    editor = page.frame_locator("#mce_0_ifr").locator("body#tinymce")
    editor.click()
    editor.fill("typed from inside the iframe")
    expect(editor).to_have_text("typed from inside the iframe")

    # Content outside the iframe is still addressed from `page`, not the frame locator.
    expect(page.locator("h3")).to_have_text("An iFrame containing the TinyMCE WYSIWYG Editor")


@pytest.mark.ui
def test_nested_framesets(page: Page):
    page.goto("https://the-internet.herokuapp.com/nested_frames")

    # Chained frame_locator() to descend two levels: top frameset -> left frame.
    left = page.frame_locator("frame[name='frame-top']").frame_locator("frame[name='frame-left']")
    expect(left.locator("body")).to_contain_text("LEFT")

    middle = page.frame_locator("frame[name='frame-top']").frame_locator("frame[name='frame-middle']")
    expect(middle.locator("body")).to_contain_text("MIDDLE")

    bottom = page.frame_locator("frame[name='frame-bottom']")
    expect(bottom.locator("body")).to_contain_text("BOTTOM")


@pytest.mark.ui
def test_frame_by_name_eager_api(page: Page):
    page.goto("https://the-internet.herokuapp.com/nested_frames")

    # The eager API: page.frame() resolves immediately, so it can return None.
    # Useful when you need the Frame object itself (e.g. frame.url), not for waiting.
    top = page.frame(name="frame-top")
    assert top is not None
    assert len(top.child_frames) == 3
    assert [f.name for f in top.child_frames] == ["frame-left", "frame-middle", "frame-right"]
